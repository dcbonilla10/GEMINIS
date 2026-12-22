"""Verify storage, lifetime, metric evaluation, and continuity over three intervals."""

import argparse
import csv
from copy import deepcopy
from math import isclose
from pathlib import Path

from Experiments.setupLab import baseSystem
from MPC.control_actions import apply_module_actions
from MPC.mpc_objective import REQUIRED_SERVICE, SERVICE_LEVEL
from TestControlActions import reference


EXPECTED_DEMAND = {
    5: {"A": "low", "B": "medium", "C": "high", "cam": "high"},
    6: {"A": "high", "B": "medium", "C": "low", "cam": "medium"},
    7: {"A": "high", "B": "medium", "C": "low", "cam": "medium"},
}
EXPECTED_PROFILES = {
    "low": ("sleep", "sleep", 1.0),
    "medium": ("idle_mid", "idle", 0.5),
    "high": ("active_low", "active", 0.33),
}
SECONDS_PER_YEAR = 365 * 24 * 3600


def groups(system):
    result = {f"{module_id}/{group_id}": group
              for module_id, module in system.modules.items()
              for group_id, group in module.moduleDevices.items()}
    result.update({f"shared/{name}": group for name, group in system.sharedDevices.items()})
    return result


def snapshot(system):
    return (system.usedStorage,
            {name: group.remainingLifetime for name, group in groups(system).items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("Experiments/Plots"))
    parser.add_argument("--retained-fraction", type=float, default=0.05,
                        help="Reference retention fraction; must match the simulation policy.")
    args = parser.parse_args()
    if not 0 <= args.retained_fraction <= 1:
        parser.error("--retained-fraction must lie within [0, 1]")

    system = deepcopy(baseSystem)
    expected_system = deepcopy(baseSystem)
    checks, summaries = [], []
    previous_final = None

    def check(hour, name, expected, observed):
        passed = (isclose(expected, observed, rel_tol=1e-9, abs_tol=1e-12)
                  if isinstance(expected, float) else expected == observed)
        checks.append({"hour": hour, "check": name, "expected": expected,
                       "observed": observed, "passed": passed})

    # The initial laboratory instance is assigned simulation time 5 h.
    # No unrecorded five-hour warm-up is performed.
    for hour, demands in EXPECTED_DEMAND.items():
        if previous_final is not None:
            check(hour, "initial state equals previous final state",
                  previous_final, snapshot(system))

        actions = {}
        for module_id, demand in demands.items():
            observed_demand = system.modules[module_id].getDemand(hour)
            check(hour, f"{module_id}: demand", demand, observed_demand)
            required = REQUIRED_SERVICE[observed_demand]
            admissible = [name for name, service in SERVICE_LEVEL.items() if service >= required]
            actions[module_id] = min(admissible, key=SERVICE_LEVEL.get)
            profile, state, coefficient = EXPECTED_PROFILES[demand]
            check(hour, f"{module_id}: action", profile, actions[module_id])

            # Configure the reference without calling control application methods.
            from math import ceil, floor
            for group in expected_system.modules[module_id].moduleDevices.values():
                group.operationalState = state
                device = group.deviceType
                if device.category == "dev":
                    sr = device.SRmin + coefficient * (device.SRmax - device.SRmin)
                    lower = ceil(max(device.TRmin, sr) / sr)
                    upper = floor(device.TRmax / sr)
                    group.currentSR = sr
                    group.currentTR = sr * round(lower + coefficient * (upper - lower))

        apply_module_actions(system, actions)
        expected_groups = groups(expected_system)
        for name, group in groups(system).items():
            target = expected_groups[name]
            check(hour, f"{name}: applied configuration",
                  (target.operationalState, target.currentSR, target.currentTR),
                  (group.operationalState, group.currentSR, group.currentTR))

        storage_before = expected_system.usedStorage
        generated = sum(
            group.quantity * group.deviceType.data * 3600 / group.currentSR
            for group in expected_groups.values()
            if group.deviceType.category == "dev" and group.operationalState != "off"
        )
        expected_system.usedStorage += generated * args.retained_fraction
        for group in expected_groups.values():
            device = group.deviceType
            activity = {"active": 1.0, "idle": 0.5, "sleep": 0.1}[group.operationalState]
            if device.category == "dev":
                activity = (
                    expected_system.wOS * activity
                    + expected_system.wSR * (device.SRmax - group.currentSR) / (device.SRmax - device.SRmin)
                    + expected_system.wTR * (device.TRmax - group.currentTR) / (device.TRmax - device.TRmin)
                )
            factor = 1 + (device.lifespanMax / device.lifespanMin - 1) * activity ** device.degradationCoef
            group.remainingLifetime = max(0, group.remainingLifetime - factor * 3600 / SECONDS_PER_YEAR)

        expected_raw, expected_scores, expected_gsi, _ = reference(expected_system, 3600)
        observed_scores, observed_gsi = system.step(3600)
        observed_raw = system.calculateRawState(3600)
        check(hour, "occupied storage", expected_system.usedStorage, system.usedStorage)
        for name, group in groups(system).items():
            check(hour, f"{name}: remaining lifetime",
                  expected_groups[name].remainingLifetime, group.remainingLifetime)
        for metric, value in expected_raw.items():
            check(hour, f"raw {metric}", value, observed_raw[metric])
        for metric, value in expected_scores.items():
            check(hour, f"returned normalized {metric}", value, observed_scores[metric])
        check(hour, "returned GSI", expected_gsi, observed_gsi)
        previous_final = snapshot(system)

        summaries.append({
            "start_hour": hour, "end_hour": hour + 1, "storage_before_bytes": storage_before,
            "expected_storage_bytes": expected_system.usedStorage,
            "observed_storage_bytes": system.usedStorage,
            "expected_camera_lifetime_years": expected_groups["cam/cam"].remainingLifetime,
            "observed_camera_lifetime_years": system.modules["cam"].moduleDevices["cam"].remainingLifetime,
            "expected_gsi": expected_gsi, "observed_gsi": observed_gsi,
        })

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for filename, records in (("Lab_Integration_Checks.csv", checks),
                              ("Lab_Integration_Summary.csv", summaries)):
        with (args.output_dir / filename).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    for row in checks:
        print(f"{'PASS' if row['passed'] else 'FAIL'} | {row['hour']} | {row['check']} | "
              f"{row['expected']} | {row['observed']}")
    print(f"\n{sum(row['passed'] for row in checks)}/{len(checks)} checks passed.")
    for row in summaries:
        print(row)
    return int(not all(row["passed"] for row in checks))


if __name__ == "__main__":
    raise SystemExit(main())
