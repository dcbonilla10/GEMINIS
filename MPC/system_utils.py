import copy


def clone_system(system):
    return copy.deepcopy(system)


def safe_ratio(used_capacity, provided_capacity):
    if provided_capacity <= 0:
        if used_capacity <= 0:
            return 0
        return float("inf")

    return used_capacity / provided_capacity


def direct_icu_ratios(system):
    UCnet = system.TotalTraffic() * 8
    PCnet = system.NetPC()

    UCmem = system.MemUC()
    PCmem = system.MemPC()

    UCcpu = system.CpuUC()
    PCcpu = system.CpuPC()

    UCstor = system.usedStorage
    PCstor = system.StoPC()

    return {"ICU_net": safe_ratio(UCnet, PCnet), "ICU_mem": safe_ratio(UCmem, PCmem),
        "ICU_cpu": safe_ratio(UCcpu, PCcpu), "ICU_stor": safe_ratio(UCstor, PCstor), }


def safe_state_and_gsi(system, deltaTime):
    try:
        state = system.calculateNormalizedState(deltaTime)
        gsi = system.calculateGSI(state)

        return {"valid": True, "state": state, "gsi": gsi, "error": None}

    except Exception as e:
        return {"valid": False, "state": None, "gsi": None, "error": str(e)}
