from MPC.system_utils import direct_icu_ratios, safe_state_and_gsi


def capacity_penalty(system, penaltyWeight=100):
    icus = direct_icu_ratios(system)

    penalty = 0

    for metric, value in icus.items():
        if value > 1:
            violation = value - 1
            penalty += penaltyWeight * (violation ** 2)

    return penalty

SERVICE_LEVEL = {"active_high": 1.0, "active_mid": 0.9, "active_low": 0.8,

    "idle_high": 0.65, "idle_mid": 0.5, "idle_low": 0.35,

    "sleep": 0.1, }

REQUIRED_SERVICE = {"high": 0.8, "medium": 0.5, "low": 0.1, }


def qos_penalty(system, moduleActions, hour, deltaTime, penaltyWeight=50):
    if set(moduleActions.keys()) != set(system.modules.keys()):
        raise ValueError("moduleActions must contain exactly one action "
                         "for every module in the system")

    totalPenalty = 0

    stepHours = deltaTime / 3600

    for moduleId, actionName in moduleActions.items():

        if actionName not in SERVICE_LEVEL:
            raise ValueError(f"Unknown action for service level: {actionName}")

        module = system.getModule(moduleId)

        deliveredService = SERVICE_LEVEL[actionName]

        # Evaluate every hour contained in the control interval
        for offset in range(int(stepHours)):

            evaluatedHour = hour + offset

            demand = module.getDemand(evaluatedHour)

            if demand not in REQUIRED_SERVICE:
                raise ValueError(f"Unknown demand level: {demand}")

            requiredService = REQUIRED_SERVICE[demand]

            violation = max(0, requiredService - deliveredService)

            totalPenalty += (penaltyWeight * (violation ** 2))

    return totalPenalty


def stage_cost(system, deltaTime, moduleActions, hour, capacityPenaltyWeight=100, qosPenaltyWeight=50,
        infeasibleCost=1e9, gsiOverride=None):
    # ------------------------------------------------------
    # Use normal System prediction unless the controller
    # provides a corrected GSI
    # ------------------------------------------------------

    if gsiOverride is None:

        result = safe_state_and_gsi(system, deltaTime)

        if not result["valid"]:
            return {"cost": infeasibleCost, "gsi": None, "valid": False, "error": result["error"],
                "capacityPenalty": None, "qosPenalty": None}

        gsi = result["gsi"]

    else:

        gsi = gsiOverride

    # ------------------------------------------------------
    # Capacity penalty
    # ------------------------------------------------------

    capPenalty = capacity_penalty(system, penaltyWeight=capacityPenaltyWeight)

    # ------------------------------------------------------
    # QoS penalty
    # ------------------------------------------------------

    qPenalty = qos_penalty(system=system, moduleActions=moduleActions, hour=hour, deltaTime=deltaTime,
        penaltyWeight=qosPenaltyWeight)

    # ------------------------------------------------------
    # Stage cost
    # ------------------------------------------------------

    cost = ((1 - gsi) + capPenalty + qPenalty)

    return {"cost": cost, "gsi": gsi, "valid": True, "error": None, "capacityPenalty": capPenalty,
        "qosPenalty": qPenalty}
