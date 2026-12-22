
import argparse
import csv
from copy import deepcopy
from math import ceil, floor, isclose
from pathlib import Path

import matplotlib.pyplot as plt

from Experiments.setupLab import baseSystem
from MPC.control_actions import CONTROL_ACTIONS, apply_module_actions
from MPC.mpc_objective import REQUIRED_SERVICE, SERVICE_LEVEL


EXPECTED_DEMAND = {
    "A": ("low",) * 6 + ("high",) * 11 + ("medium",) * 5 + ("low",) * 2,
    "B": ("medium",) * 10 + ("high",) * 5 + ("medium",) * 5 + ("low",) * 4,
    "C": ("high",) * 6 + ("low",) * 12 + ("medium",) * 4 + ("high",) * 2,
    "cam": ("high",) * 6 + ("medium",) * 12 + ("high",) * 6,
}
EXPECTED_PROFILE = {
    "low": ("sleep", 0.10, "sleep", 1.0, 1.0),
    "medium": ("idle_mid", 0.50, "idle", 0.5, 0.5),
    "high": ("active_low", 0.80, "active", 0.33, 0.33),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("Experiments/Plots"))
    args = parser.parse_args()
    system = deepcopy(baseSystem)
    rows, checks = [], []

    def check(hour, item, expected, observed):
        if isinstance(expected, float):
            passed = isclose(expected, observed, rel_tol=1e-9, abs_tol=1e-12)
        else:
            passed = expected == observed
        checks.append({
            "hour": hour, "check": item, "expected": expected,
            "observed": observed, "passed": passed,
        })

    check(0, "module IDs", sorted(EXPECTED_DEMAND), sorted(system.modules))
    for hour in range(24):
        actions = {}
        for module_id, module in system.modules.items():
            demand = module.getDemand(hour)
            check(hour, f"{module_id}: hourly demand", EXPECTED_DEMAND[module_id][hour], demand)
            required = REQUIRED_SERVICE[demand]
            admissible = [name for name in CONTROL_ACTIONS if SERVICE_LEVEL[name] >= required]
            actions[module_id] = min(admissible, key=SERVICE_LEVEL.get)

        apply_module_actions(system, actions)
        for module_id, module in system.modules.items():
            demand = module.getDemand(hour)
            profile, required_reference, state, alpha_sr, alpha_tr = EXPECTED_PROFILE[
                EXPECTED_DEMAND[module_id][hour]
            ]
            selected = actions[module_id]
            required = REQUIRED_SERVICE[demand]
            delivered = SERVICE_LEVEL[selected]
            check(hour, f"{module_id}: minimum-service profile", profile, selected)
            check(hour, f"{module_id}: required service", required_reference, required)
            check(hour, f"{module_id}: delivered service", required_reference, delivered)
            check(hour, f"{module_id}: QoS compliance", True, delivered >= required)
            for group_id, group in module.moduleDevices.items():
                check(hour, f"{module_id}/{group_id}: state", state, group.operationalState)
                if group.deviceType.category == "dev":
                    device = group.deviceType
                    sr = device.SRmin + alpha_sr * (device.SRmax - device.SRmin)
                    lower = ceil(max(device.TRmin, sr) / sr)
                    upper = floor(device.TRmax / sr)
                    tr = sr * round(lower + alpha_tr * (upper - lower))
                    check(hour, f"{module_id}/{group_id}: SR", sr, group.currentSR)
                    check(hour, f"{module_id}/{group_id}: TR", tr, group.currentTR)
            rows.append({
                "hour": hour, "module": module_id, "demand": demand,
                "profile": selected, "required_service": required,
                "delivered_service": delivered,
            })

        system.step(3600)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, records in (("Lab_Demand_Control", rows), ("Lab_Demand_Control_Checks", checks)):
        with (args.output_dir / f"{name}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)

    fig, axes = plt.subplots(4, 1, sharex=True, figsize=(7, 7), layout="constrained")
    for axis, module_id in zip(axes, EXPECTED_DEMAND):
        module_rows = [row for row in rows if row["module"] == module_id]
        axis.stairs([row["required_service"] for row in module_rows], range(25),
                    baseline=None, color="#245982", linewidth=2.4, label="Required service")
        axis.stairs([row["delivered_service"] for row in module_rows], range(25),
                    baseline=None, color="#d97621", linewidth=1.6, linestyle="--",
                    label="Assigned service")
        axis.set_title(f"Module {module_id}", fontsize=12)
        axis.set_yticks([0.1, 0.5, 0.8])
        axis.set_ylim(0, 1)
        axis.set_ylabel("Service level", fontsize=11)
        axis.grid(alpha=0.2)
    axes[0].legend(fontsize=10, loc="upper right")
    axes[-1].set_xlabel("Time (h)", fontsize=11)
    axes[-1].set_xticks(range(0, 25, 3))
    axes[-1].set_xlim(0, 24)
    for extension in ("png", "pdf"):
        fig.savefig(args.output_dir / f"Lab_Demand_Control.{extension}", dpi=300)
    plt.close(fig)

    for result in checks:
        status = "PASS" if result["passed"] else "FAIL"
        print(f"{status} | {result['hour']} | {result['check']} | "
              f"{result['expected']} | {result['observed']}")
    print(f"\n{sum(row['passed'] for row in checks)}/{len(checks)} checks passed.")
    print(f"Outputs: {args.output_dir.resolve()}")
    return int(not all(row["passed"] for row in checks))


if __name__ == "__main__":
    raise SystemExit(main())
