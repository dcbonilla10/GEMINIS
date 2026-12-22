from copy import deepcopy

from Experiments.setupLab import baseSystem

# Group ID: (device type, quantity, sampling interval, transmission interval).
EXPECTED_GROUPS = {"A": {"A": ("SensorA", 60, 10, 60), "B": ("SensorB", 30, 5, 35), "C": ("SensorC", 10, 10, 10)},
    "B": {"A": ("SensorA", 20, 1, 60), "B": ("SensorB", 50, 5, 35), "C": ("SensorC", 30, 1, 10)},
    "C": {"A": ("SensorA", 10, 1, 60), "B": ("SensorB", 20, 5, 35), "C": ("SensorC", 70, 1, 10)},
    "cam": {"cam": ("camera", 10, 0.1, 1)},
    "shared": {"sharedApA": ("ApA", 1, 0, 0), "sharedApB": ("ApB", 1, 0, 0), "sharedServA": ("ServA", 3, 0, 0),
               "sharedServB": ("ServB", 1, 0, 0)}, }

EXPECTED_DEMAND = {"A": ("low",) * 6 + ("high",) * 11 + ("medium",) * 5 + ("low",) * 2,
    "B": ("medium",) * 10 + ("high",) * 5 + ("medium",) * 5 + ("low",) * 4,
    "C": ("high",) * 6 + ("low",) * 12 + ("medium",) * 4 + ("high",) * 2,
    "cam": ("high",) * 6 + ("medium",) * 12 + ("high",) * 6, }


def main():
    system = deepcopy(baseSystem)
    outcomes = []

    def check(item, expected, observed):
        passed = expected == observed
        outcomes.append(passed)
        print(f"{'PASS' if passed else 'FAIL'} | {item} | {expected!r} | {observed!r}")

    print("Status | Check | Expected | Observed")
    check("Module IDs", sorted(EXPECTED_DEMAND), sorted(system.modules))
    check("Initial occupied storage (bytes)", 0, system.usedStorage)

    for module_id, expected_groups in EXPECTED_GROUPS.items():
        if module_id == "shared":
            groups = system.sharedDevices
        else:
            module = system.modules.get(module_id)
            if module is None:
                continue
            groups = module.moduleDevices
            check(f"{module_id}: network mode", "shared", module.networkMode)
            for hour, demand in enumerate(EXPECTED_DEMAND[module_id]):
                check(f"{module_id}: demand at hour {hour}", demand, module.getDemand(hour))
            check(f"{module_id}: demand at hour 24", EXPECTED_DEMAND[module_id][0], module.getDemand(24))

        check(f"{module_id}: group IDs", sorted(expected_groups), sorted(groups))
        check(f"{module_id}: total devices", sum(spec[1] for spec in expected_groups.values()),
              sum(group.quantity for group in groups.values()))
        for group_id, expected in expected_groups.items():
            group = groups.get(group_id)
            if group is None:
                continue
            observed = (group.deviceType.deviceName, group.quantity, group.currentSR, group.currentTR,
                        group.operationalState)
            check(f"{module_id}/{group_id}: type, quantity, SR, TR, state", (*expected, "active"), observed)

    failures = outcomes.count(False)
    print(f"\n{len(outcomes) - failures}/{len(outcomes)} checks passed.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
