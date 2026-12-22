from copy import deepcopy
from math import isclose

from Experiments.setupLab import baseSystem, deltaTime
from VerifyMetricsAndGSI import reference

POSITIONS = {"active": 0.0, "idle": 0.5, "sleep": 1.0}


def groups_by_id(system):
    groups = {(module_id, group_id): group for module_id, module in system.modules.items() for group_id, group in
        module.moduleDevices.items()}
    groups.update({("shared", group_id): group for group_id, group in system.sharedDevices.items()})
    return groups


def main():
    outcomes = []

    def check(scenario, item, expected, observed):
        if isinstance(expected, str):
            passed = expected == observed
        else:
            passed = isclose(expected, observed, rel_tol=1e-9, abs_tol=1e-12)
        outcomes.append(passed)
        print(f"{'PASS' if passed else 'FAIL'} | {scenario} | {item} | "
              f"{expected} | {observed}")

    print("Status | Scenario | Check | Expected | Observed")
    for state, position in POSITIONS.items():
        system = deepcopy(baseSystem)
        expected_system = deepcopy(baseSystem)
        expected_groups = groups_by_id(expected_system)
        actual_groups = groups_by_id(system)

        # Set the reference directly from the device-type bounds.
        for group in expected_groups.values():
            group.operationalState = state
            device = group.deviceType
            if device.category == "dev":
                group.currentSR = device.SRmin + position * (device.SRmax - device.SRmin)
                group.currentTR = device.TRmin + position * (device.TRmax - device.TRmin)

        system.allDevicesOperationalState(state)
        for (module_id, group_id), expected in expected_groups.items():
            actual = actual_groups[module_id, group_id]
            label = f"{module_id}/{group_id}"
            check(state, f"{label}: state", expected.operationalState, actual.operationalState)
            check(state, f"{label}: SR (s)", expected.currentSR, actual.currentSR)
            check(state, f"{label}: TR (s)", expected.currentTR, actual.currentTR)

        # NEC and CE depend on the applied configuration for the interval.
        expected_raw, _, _, _ = reference(expected_system, deltaTime)
        system.step(deltaTime)
        observed_raw = system.calculateRawState(deltaTime)
        for metric in ("NEC", "CE"):
            check(state, f"{metric} (Wh)", expected_raw[metric], observed_raw[metric])

    print(f"\n{sum(outcomes)}/{len(outcomes)} checks passed.")
    return int(not all(outcomes))


if __name__ == "__main__":
    raise SystemExit(main())
