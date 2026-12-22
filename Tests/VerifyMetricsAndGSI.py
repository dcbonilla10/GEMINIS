from copy import deepcopy
from math import exp, isclose

from Experiments.setupLab import baseSystem, deltaTime


def reference(system, duration):
    """Compute the reference from scenario inputs, using no GEMINIS metric methods."""
    shared = list(system.sharedDevices.values())
    local = [group for module in system.modules.values() for group in module.moduleDevices.values()]
    groups = local + shared
    end_devices = [group for group in groups if group.deviceType.category == "dev"]
    access_points = [group for group in shared if group.deviceType.category == "net"]
    servers = [group for group in shared if group.deviceType.category == "sys"]
    hours = duration / 3600
    state_activity = {"active": 1.0, "idle": 0.5, "sleep": 0.1, "off": 0.0}

    def energy(group):
        device = group.deviceType
        if group.operationalState == "off":
            return 0.0
        activity = state_activity[group.operationalState]
        if device.category == "dev":
            sampling = (device.SRmax - group.currentSR) / (device.SRmax - device.SRmin)
            transmission = (device.TRmax - group.currentTR) / (device.TRmax - device.TRmin)
            activity = system.wOS * activity + system.wSR * sampling + system.wTR * transmission
        power = device.energyMin + activity * (device.energyMax - device.energyMin)
        return group.quantity * power * hours

    def energy_bound(selected, attribute):
        return sum(g.quantity * getattr(g.deviceType, attribute) for g in selected) * hours

    def utilization(capacity, coefficient):
        devices = access_points + servers
        provided = sum(g.quantity * getattr(g.deviceType, capacity) for g in devices)
        used = sum(
            g.quantity * getattr(g.deviceType, coefficient) * traffic for g in devices if g.operationalState != "off")
        return used / provided

    traffic = sum(g.quantity * g.deviceType.data / g.currentSR for g in end_devices if g.operationalState != "off")
    network_groups = end_devices + access_points
    nec = sum(map(energy, network_groups))
    ce = sum(map(energy, servers))
    fabrication = sum(g.quantity * g.deviceType.waterFab / (8760 * g.remainingLifetime) for g in groups)
    ew = sum(g.quantity * g.deviceType.weight / g.remainingLifetime for g in groups)
    mass = sum(g.quantity * g.deviceType.weight for g in groups)
    storage = sum(g.quantity * g.deviceType.provCapStor for g in servers)
    emission = system.emissionFactor / 1000
    cooling = system.coolingWaterFactor / hours

    raw = {"NEC": nec, "CE": ce, "PUE": 1 + nec / ce, "GHG": (nec + ce) * emission, "WCI": fabrication + cooling * ce,
        "EW": ew, "EDE": sum(g.quantity * g.deviceType.weight * g.deviceType.recyclability for g in groups) / mass,
        "ICU_stor": system.usedStorage / storage, "ICU_cpu": utilization("provCapCpu", "kCpu"),
        "ICU_mem": utilization("provCapMem", "kMem"),
        "ICU_net": max(8 * traffic * g.trafficShare / g.deviceType.provCapNet for g in access_points), }

    nec_min, nec_max = (energy_bound(network_groups, attr) for attr in ("energyMin", "energyMax"))
    ce_min, ce_max = (energy_bound(servers, attr) for attr in ("energyMin", "energyMax"))
    bounds = {"NEC": (nec_min, nec_max), "GHG": ((nec_min + ce_min) * emission, (nec_max + ce_max) * emission),
        "WCI": (fabrication + cooling * ce_min, fabrication + cooling * ce_max), "PUE": (1, 1 + nec_max / ce_min),
        "EW": tuple(sum(g.quantity * g.deviceType.weight / getattr(g.deviceType, attr) for g in groups) for attr in
                    ("lifespanMax", "lifespanMin")), }
    normalized = {name: (upper - raw[name]) / (upper - lower) for name, (lower, upper) in bounds.items()}
    normalized["EDE"] = raw["EDE"]
    for name in ("ICU_cpu", "ICU_mem", "ICU_stor", "ICU_net"):
        normalized[name] = exp(-0.5 * ((raw[name] - system.mu) / system.sigma) ** 2)
    gsi = sum(system.weights[name] * value for name, value in normalized.items())
    return raw, normalized, gsi, bounds["GHG"]


def main():
    system = deepcopy(baseSystem)
    expected_raw, expected_scores, expected_gsi, ghg_bounds = reference(system, deltaTime)
    observed_raw = system.calculateRawState(deltaTime)
    observed_scores = system.calculateNormalizedState(deltaTime)
    observed_gsi = system.calculateGSI(observed_scores)
    scores_from_raw = system.normalizeRawState(observed_raw, deltaTime)

    checks = [("Raw", expected_raw, observed_raw),
        ("GHG bounds", dict(zip(("min", "max"), ghg_bounds)), {"min": system.GHGmin, "max": system.GHGmax}),
        ("Normalized", expected_scores, observed_scores), ("Normalized from raw", expected_scores, scores_from_raw),
        ("Aggregate", {"GSI": expected_gsi}, {"GSI": observed_gsi}), ]
    failures = total = 0
    print("Status | Stage | Metric | Expected | Observed")
    for stage, expected, observed in checks:
        for name, target in expected.items():
            value = observed[name]
            passed = isclose(value, target, rel_tol=1e-9, abs_tol=1e-12)
            failures += not passed
            total += 1
            print(f"{'PASS' if passed else 'FAIL'} | {stage} | {name} | "
                  f"{target:.12g} | {value:.12g}")

    print(f"\n{total - failures}/{total} checks passed.")
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
