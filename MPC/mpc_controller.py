from MPC.control_actions import CONTROL_ACTIONS, apply_module_actions, apply_action_to_system
from MPC.system_utils import clone_system
from MPC.mpc_objective import stage_cost, SERVICE_LEVEL, REQUIRED_SERVICE
from MPC.prediction_error import apply_error_correction
import itertools


def get_valid_actions_for_module(module, hour, deltaTime):
    stepHours = deltaTime / 3600

    if stepHours <= 0:
        raise ValueError("deltaTime must be greater than zero")

    requiredServices = []

    for offset in range(int(stepHours)):

        evaluatedHour = hour + offset

        demand = module.getDemand(evaluatedHour)

        if demand not in REQUIRED_SERVICE:
            raise ValueError(f"Unknown demand level: {demand}")

        requiredServices.append(REQUIRED_SERVICE[demand])

    # The selected action must satisfy the highest
    # QoS demand appearing inside the control interval.
    requiredService = max(requiredServices)

    validActions = []

    for actionName in CONTROL_ACTIONS.keys():

        if actionName not in SERVICE_LEVEL:
            raise ValueError(f"Action {actionName} "
                             f"has no defined service level")

        deliveredService = SERVICE_LEVEL[actionName]

        if deliveredService >= requiredService:
            validActions.append(actionName)
    return validActions


def get_valid_actions_by_module(system, hour, deltaTime):
    validActionsByModule = {}

    for moduleId, module in system.modules.items():
        validActionsByModule[moduleId] = (get_valid_actions_for_module(module=module, hour=hour, deltaTime=deltaTime))

    return validActionsByModule


def generate_valid_module_action_combinations(system, hour, deltaTime):
    #   print("getting valid actions by module")
    validActionsByModule = (get_valid_actions_by_module(system=system, hour=hour, deltaTime=deltaTime))

    moduleIds = list(system.modules.keys())

    actionLists = [validActionsByModule[moduleId] for moduleId in moduleIds]

    for actionCombination in itertools.product(*actionLists):
        yield dict(zip(moduleIds, actionCombination))


#  print("valid actions completed")


def evaluate_module_actions(system, moduleActions, deltaTime, hour, errorEstimate=None, capacityPenaltyWeight=100,
        qosPenaltyWeight=50):
    #  print("evaluating actions")

    simulatedSystem = clone_system(system)

    # ------------------------------------------------------
    # Apply candidate control actions
    # ------------------------------------------------------

    apply_module_actions(system=simulatedSystem, moduleActions=moduleActions)

    # ------------------------------------------------------
    # Advance nominal prediction
    # ------------------------------------------------------

    nominalState, nominalGSI = (simulatedSystem.step(deltaTime))

    # ------------------------------------------------------
    # Raw nominal prediction
    # ------------------------------------------------------

    rawPrediction = (simulatedSystem.calculateRawState(deltaTime))

    # ------------------------------------------------------
    # No error estimate = nominal MPC
    # ------------------------------------------------------

    if errorEstimate is None:
        errorEstimate = {}

    # ------------------------------------------------------
    # Correct only metrics for which model error
    # correction makes sense
    # ------------------------------------------------------

    correctedRawPrediction = (apply_error_correction(predictedMetrics=rawPrediction, errorEstimate=errorEstimate,
        correctableMetrics={"WCI", "NEC", "PUE", "GHG", "EW"}))

    # ------------------------------------------------------
    # Normalize corrected physical metrics
    # ------------------------------------------------------

    correctedState = (simulatedSystem.normalizeRawState(rawState=correctedRawPrediction, deltaTime=deltaTime))

    # ------------------------------------------------------
    # Calculate corrected predicted GSI
    # ------------------------------------------------------

    correctedGSI = (simulatedSystem.calculateGSI(correctedState))

    # ------------------------------------------------------
    # Evaluate cost using corrected prediction
    # ------------------------------------------------------

    result = stage_cost(system=simulatedSystem, deltaTime=deltaTime, moduleActions=moduleActions, hour=hour,
        capacityPenaltyWeight=capacityPenaltyWeight, qosPenaltyWeight=qosPenaltyWeight, gsiOverride=correctedGSI)

    # ------------------------------------------------------
    # Store prediction information
    # ------------------------------------------------------

    result["nominalGSI"] = (nominalGSI)

    result["correctedGSI"] = (correctedGSI)

    result["rawPrediction"] = (rawPrediction)

    result["correctedRawPrediction"] = (correctedRawPrediction)

    result["correctedState"] = (correctedState)
    #   print("action evaluated")
    return result


def choose_best_action_horizon_1(system, deltaTime, hour, errorEstimate=None, capacityPenaltyWeight=100,
        qosPenaltyWeight=50):
    bestModuleActions = None
    bestResult = None
    allResults = {}

    evaluatedCombinations = 0

    #  print("generating valid module action combinations")
    printed = False
    for moduleActions in generate_valid_module_action_combinations(system=system, hour=hour, deltaTime=deltaTime):
        # if not printed:
        #     print(f"len(moduleActions): {len(moduleActions)}")
        #     printed = True
        try:

            result = evaluate_module_actions(system=system, moduleActions=moduleActions, deltaTime=deltaTime, hour=hour,
                errorEstimate=errorEstimate, capacityPenaltyWeight=capacityPenaltyWeight,
                qosPenaltyWeight=qosPenaltyWeight)

        except Exception as e:

            result = {"cost": 1e9, "gsi": None, "valid": False, "error": str(e), "capacityPenalty": None,
                "qosPenalty": None}

        combinationKey = tuple(moduleActions[moduleId] for moduleId in system.modules.keys())

        allResults[combinationKey] = result

        evaluatedCombinations += 1
        #  print(f"evaluated combinations: {evaluatedCombinations}")

        if (bestResult is None or result["cost"] < bestResult["cost"]):
            bestModuleActions = moduleActions.copy()
            bestResult = result

    if bestModuleActions is None:
        raise ValueError(f"No valid module action combination found at hour {hour}")

    return {"bestModuleActions": bestModuleActions, "bestResult": bestResult, "allResults": allResults,
        "evaluatedCombinations": evaluatedCombinations}


def evaluate_action_sequence(system, actionSequence, deltaTime, startHour, capacityPenaltyWeight=100,
        qosPenaltyWeight=50, discountFactor=1.0, infeasibleCost=1e9):
    simulatedSystem = clone_system(system)

    totalCost = 0
    sequenceDetails = []
    stepHours = deltaTime / 3600

    for stepIndex, actionName in enumerate(actionSequence):
        hour = startHour + stepIndex * stepHours

        try:
            apply_action_to_system(simulatedSystem, actionName)

            simulatedSystem.step(deltaTime)

            result = stage_cost(system=simulatedSystem, deltaTime=deltaTime, actionName=actionName, hour=hour,
                capacityPenaltyWeight=capacityPenaltyWeight, qosPenaltyWeight=qosPenaltyWeight,
                infeasibleCost=infeasibleCost)

        except Exception as e:
            return {"cost": infeasibleCost, "valid": False, "error": str(e), "details": sequenceDetails}

        if not result["valid"]:
            return {"cost": infeasibleCost, "valid": False, "error": result["error"], "details": sequenceDetails}

        discountedCost = (discountFactor ** stepIndex) * result["cost"]
        totalCost += discountedCost

        sequenceDetails.append({"step": stepIndex, "hour": hour, "action": actionName, "cost": result["cost"],
            "discountedCost": discountedCost, "gsi": result["gsi"], "capacityPenalty": result["capacityPenalty"],
            "qosPenalty": result["qosPenalty"], })

    return {"cost": totalCost, "valid": True, "error": None, "details": sequenceDetails}


def choose_best_action_horizon_N(system, deltaTime, startHour, horizon, capacityPenaltyWeight=100, qosPenaltyWeight=50,
        discountFactor=1.0):
    if horizon <= 0:
        raise ValueError("Horizon must be greater than zero")

    actionNames = list(CONTROL_ACTIONS.keys())

    bestSequence = None
    bestResult = None
    evaluatedSequences = 0

    for actionSequence in itertools.product(actionNames, repeat=horizon):

        result = evaluate_action_sequence(system=system, actionSequence=actionSequence, deltaTime=deltaTime,
            startHour=startHour, capacityPenaltyWeight=capacityPenaltyWeight, qosPenaltyWeight=qosPenaltyWeight,
            discountFactor=discountFactor)

        evaluatedSequences += 1

        if bestResult is None or result["cost"] < bestResult["cost"]:
            bestSequence = actionSequence
            bestResult = result

    return {"bestAction": bestSequence[0], "bestSequence": bestSequence, "bestResult": bestResult,
        "evaluatedSequences": evaluatedSequences}


def choose_best_action_horizon_N_beam(system, deltaTime, startHour, horizon, beamWidth=20, errorEstimate=None,
        capacityPenaltyWeight=100, qosPenaltyWeight=50, discountFactor=1.0, infeasibleCost=1e9):
    if horizon <= 0:
        raise ValueError("Horizon must be greater than zero")

    if beamWidth <= 0:
        raise ValueError("Beam width must be greater than zero")

    stepHours = (deltaTime / 3600)

    # ======================================================
    # If no previous model error exists, prediction is
    # completely nominal.
    # ======================================================

    if errorEstimate is None:
        errorEstimate = {}

    # ======================================================
    # Metrics corrected using the adaptive model-error
    # estimate.
    # ======================================================

    correctableMetrics = {"WCI", "NEC", "PUE", "GHG", "EW"}

    # ======================================================
    # Initial beam
    # ======================================================

    beam = [{"system": clone_system(system),

        "sequence": [],

        "cost": 0,

        "details": []}]

    totalEvaluatedCandidates = 0

    # ======================================================
    # Expand Beam Search through prediction horizon
    # ======================================================

    for stepIndex in range(horizon):

        hour = (startHour + stepIndex * stepHours)

        expandedCandidates = []

        # ==================================================
        # Expand every surviving partial trajectory
        # ==================================================

        for candidate in beam:

            candidateSystem = (candidate["system"])

            # ----------------------------------------------
            # Generate only actions satisfying QoS
            # ----------------------------------------------

            validCombinations = (
                generate_valid_module_action_combinations(system=candidateSystem, hour=hour, deltaTime=deltaTime))

            # ==================================================
            # Test every valid combination
            # ==================================================

            for moduleActions in (validCombinations):

                totalEvaluatedCandidates += 1

                try:

                    # ==========================================
                    # 1. Clone this branch
                    # ==========================================

                    simulatedSystem = (clone_system(candidateSystem))

                    # ==========================================
                    # 2. Apply candidate actions
                    # ==========================================

                    apply_module_actions(system=simulatedSystem, moduleActions=moduleActions)

                    # ==========================================
                    # 3. Advance NOMINAL model one step
                    #
                    # No external disturbances are used in
                    # the prediction model.
                    # ==========================================

                    (nominalState, nominalGSI) = simulatedSystem.step(deltaTime)

                    # ==========================================
                    # 4. Obtain nominal RAW prediction
                    # ==========================================

                    rawPrediction = (simulatedSystem.calculateRawState(deltaTime))

                    # ==========================================
                    # 5. Correct raw prediction using the
                    # model-error estimate available at the
                    # beginning of this RH iteration.
                    #
                    # IMPORTANT:
                    # The SAME errorEstimate is used for all
                    # future steps of this Beam Search.
                    # ==========================================

                    correctedRawPrediction = (apply_error_correction(predictedMetrics=rawPrediction,

                        errorEstimate=errorEstimate,

                        correctableMetrics=correctableMetrics))

                    # ==========================================
                    # 6. Normalize corrected prediction
                    # ==========================================

                    correctedState = (simulatedSystem.normalizeRawState(rawState=correctedRawPrediction,

                        deltaTime=deltaTime))

                    # ==========================================
                    # 7. Calculate corrected predicted GSI
                    # ==========================================

                    correctedGSI = (simulatedSystem.calculateGSI(correctedState))

                    # ==========================================
                    # 8. Stage cost
                    #
                    # Cost uses corrected GSI, while capacity
                    # and QoS continue to come from the
                    # predicted System.
                    # ==========================================

                    result = stage_cost(system=simulatedSystem,

                        deltaTime=deltaTime,

                        moduleActions=moduleActions,

                        hour=hour,

                        capacityPenaltyWeight=capacityPenaltyWeight,

                        qosPenaltyWeight=qosPenaltyWeight,

                        infeasibleCost=infeasibleCost,

                        gsiOverride=correctedGSI)

                    if not result["valid"]:
                        continue

                    # ==========================================
                    # 9. Discounted stage cost
                    # ==========================================

                    discountedCost = (discountFactor ** stepIndex) * result["cost"]

                    cumulativeCost = (candidate["cost"] + discountedCost)

                    # ==========================================
                    # 10. Build new predicted sequence
                    # ==========================================

                    newSequence = (candidate["sequence"] + [moduleActions.copy()])

                    # ==========================================
                    # 11. Save detailed prediction information
                    # ==========================================

                    newDetails = (candidate["details"] + [{"step": stepIndex,

                        "hour": hour,

                        "moduleActions": moduleActions.copy(),

                        # --------------------------
                        # GSI predictions
                        # --------------------------

                        "nominalGSI": nominalGSI,

                        "correctedGSI": correctedGSI,

                        # Keep this for compatibility
                        # with previous code.
                        "gsi": correctedGSI,

                        # --------------------------
                        # Raw metrics
                        # --------------------------

                        "rawPrediction": rawPrediction.copy(),

                        "correctedRawPrediction": correctedRawPrediction.copy(),

                        "correctedState": correctedState.copy(),

                        # --------------------------
                        # Costs
                        # --------------------------

                        "stageCost": result["cost"],

                        "discountedCost": discountedCost,

                        "cumulativeCost": cumulativeCost,

                        "capacityPenalty": result["capacityPenalty"],

                        "qosPenalty": result["qosPenalty"]}])

                    # ==========================================
                    # 12. Add expanded branch
                    # ==========================================

                    expandedCandidates.append({"system": simulatedSystem,

                        "sequence": newSequence,

                        "cost": cumulativeCost,

                        "details": newDetails})

                except Exception:
                    # Invalid branches are discarded.
                    continue

        # ==================================================
        # No feasible trajectories
        # ==================================================

        if len(expandedCandidates) == 0:
            raise ValueError(f"No feasible candidate found at "
                             f"prediction step {stepIndex}")

        # ==================================================
        # Beam pruning
        # ==================================================

        expandedCandidates.sort(key=lambda candidate: candidate["cost"])

        beam = (expandedCandidates[:beamWidth])

    # ======================================================
    # Select best complete predicted trajectory
    # ======================================================

    bestCandidate = min(beam, key=lambda candidate: candidate["cost"])

    bestSequence = (bestCandidate["sequence"])

    # ======================================================
    # Return result
    # ======================================================

    return {"bestModuleActions": bestSequence[0],

        "bestSequence": bestSequence,

        "bestCost": bestCandidate["cost"],

        "bestDetails": bestCandidate["details"],

        "evaluatedCandidates": totalEvaluatedCandidates,

        "beamWidth": beamWidth,

        "horizon": horizon,

        "errorEstimateUsed": errorEstimate.copy()}


def get_lowest_service_action(validActions):
    return min(validActions, key=lambda actionName: SERVICE_LEVEL[actionName])


def get_highest_service_action(validActions):
    return max(validActions, key=lambda actionName: SERVICE_LEVEL[actionName])


def get_fast_capacity_ratios(system):
    cpuPC = system.CpuPC()
    memPC = system.MemPC()

    cpuICU = system.CpuUC() / cpuPC if cpuPC > 0 else float("inf")
    memICU = system.MemUC() / memPC if memPC > 0 else float("inf")

    try:
        netICU = system.ICUNet()
    except Exception:
        netICU = float("inf")

    return {"cpu": cpuICU, "mem": memICU, "net": netICU}


def get_module_impact_order(system, validActionsByModule):
    baselineActions = {moduleId: get_lowest_service_action(validActions) for moduleId, validActions in
        validActionsByModule.items()}

    baselineSystem = clone_system(system)
    apply_module_actions(system=baselineSystem, moduleActions=baselineActions)
    baselineICU = get_fast_capacity_ratios(baselineSystem)

    moduleImpacts = {}

    for moduleId, validActions in validActionsByModule.items():
        testActions = baselineActions.copy()
        testActions[moduleId] = get_highest_service_action(validActions)

        testSystem = clone_system(system)
        apply_module_actions(system=testSystem, moduleActions=testActions)

        testICU = get_fast_capacity_ratios(testSystem)

        cpuImpact = max(0, testICU["cpu"] - baselineICU["cpu"])
        memImpact = max(0, testICU["mem"] - baselineICU["mem"])
        netImpact = max(0, testICU["net"] - baselineICU["net"])

        moduleImpacts[moduleId] = cpuImpact + memImpact + netImpact

    orderedModules = sorted(moduleImpacts.keys(), key=lambda moduleId: moduleImpacts[moduleId], reverse=True)

    return orderedModules, moduleImpacts, baselineActions


def choose_best_action_horizon_1_spatial_beam(system, deltaTime, hour, errorEstimate=None, beamWidth=50,
        capacityPenaltyWeight=100, qosPenaltyWeight=50):
    if beamWidth <= 0:
        raise ValueError("beamWidth must be greater than zero")

    validActionsByModule = get_valid_actions_by_module(system=system, hour=hour, deltaTime=deltaTime)

    moduleOrder, moduleImpacts, baselineActions = get_module_impact_order(system=system,
        validActionsByModule=validActionsByModule)

    beam = [{"partialActions": {}, "cost": None, "result": None}]

    evaluatedCandidates = 0
    prunedCandidates = 0

    for moduleId in moduleOrder:

        expandedCandidates = []

        for candidate in beam:

            for actionName in validActionsByModule[moduleId]:

                partialActions = candidate["partialActions"].copy()
                partialActions[moduleId] = actionName

                # Complete unassigned modules using their
                # lowest QoS-valid service action.
                proxyActions = baselineActions.copy()
                proxyActions.update(partialActions)

                # ------------------------------------------
                # Fast capacity check
                # ------------------------------------------

                capacitySystem = clone_system(system)
                apply_module_actions(system=capacitySystem, moduleActions=proxyActions)

                capacityRatios = get_fast_capacity_ratios(capacitySystem)

                if (capacityRatios["cpu"] > 1 or capacityRatios["mem"] > 1 or capacityRatios["net"] > 1):
                    prunedCandidates += 1
                    continue

                # ------------------------------------------
                # Full H1 evaluation of proxy completion
                # ------------------------------------------

                try:

                    result = evaluate_module_actions(system=system, moduleActions=proxyActions, deltaTime=deltaTime,
                        hour=hour, errorEstimate=errorEstimate, capacityPenaltyWeight=capacityPenaltyWeight,
                        qosPenaltyWeight=qosPenaltyWeight)

                    evaluatedCandidates += 1

                except Exception:

                    prunedCandidates += 1
                    continue

                if not result["valid"]:
                    prunedCandidates += 1
                    continue

                expandedCandidates.append({"partialActions": partialActions, "cost": result["cost"], "result": result})

        if not expandedCandidates:
            raise ValueError(f"No feasible candidate found while assigning module {moduleId}")

        expandedCandidates.sort(key=lambda candidate: candidate["cost"])

        beam = expandedCandidates[:beamWidth]

    bestCandidate = min(beam, key=lambda candidate: candidate["cost"])

    return {"bestModuleActions": bestCandidate["partialActions"], "bestResult": bestCandidate["result"],
        "evaluatedCombinations": evaluatedCandidates, "prunedCombinations": prunedCandidates, "beamWidth": beamWidth,
        "moduleOrder": moduleOrder, "moduleImpacts": moduleImpacts, "finalBeamSize": len(beam)}
