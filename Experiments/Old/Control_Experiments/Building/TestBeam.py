# import time
#
# from Experiments.setupBuilding import system
# from MPC.mpc_controller import choose_best_action_horizon_1_spatial_beam
# from MPC.system_utils import clone_system, direct_icu_ratios
#
#
# # ==========================================================
# # Test configuration
# # ==========================================================
#
# DELTA_TIME = 3600
# HOUR = 0
# BEAM_WIDTH = 50
#
#
# # ==========================================================
# # Work on a copy
# # ==========================================================
#
# testSystem = clone_system(system)
#
#
# # ==========================================================
# # Initial state
# # ==========================================================
#
# initialICU = direct_icu_ratios(testSystem)
#
# print()
# print("==========================================================")
# print("BUILDING - H1 SPATIAL BEAM TEST")
# print("==========================================================")
#
# print()
# print("Configuration")
# print("----------------------------------------------------------")
# print(f"Hour:        {HOUR}")
# print(f"Delta time:  {DELTA_TIME} s")
# print(f"Beam width:  {BEAM_WIDTH}")
#
# print()
# print("Initial capacity state")
# print("----------------------------------------------------------")
# print(f"CPU:  {initialICU['ICU_cpu']:.6f} ({initialICU['ICU_cpu'] * 100:.2f}%)")
# print(f"MEM:  {initialICU['ICU_mem']:.6f} ({initialICU['ICU_mem'] * 100:.2f}%)")
# print(f"NET:  {initialICU['ICU_net']:.6f} ({initialICU['ICU_net'] * 100:.2f}%)")
# print(f"STOR: {initialICU['ICU_stor']:.6f} ({initialICU['ICU_stor'] * 100:.2f}%)")
#
#
# # ==========================================================
# # Run H1 Spatial Beam
# # ==========================================================
#
# print()
# print("Running H1 Spatial Beam...")
# print()
#
# startTime = time.perf_counter()
#
# result = choose_best_action_horizon_1_spatial_beam(
#     system=testSystem,
#     deltaTime=DELTA_TIME,
#     hour=HOUR,
#     errorEstimate=None,
#     beamWidth=BEAM_WIDTH
# )
#
# elapsedTime = time.perf_counter() - startTime
#
#
# # ==========================================================
# # Results
# # ==========================================================
#
# print()
# print("==========================================================")
# print("SEARCH RESULTS")
# print("==========================================================")
#
# print()
# print("Module decision order")
# print("----------------------------------------------------------")
#
# for position, moduleId in enumerate(result["moduleOrder"], start=1):
#     impact = result["moduleImpacts"][moduleId]
#     print(f"{position:2d}. {moduleId:<10} impact = {impact:.8f}")
#
#
# print()
# print("Selected actions")
# print("----------------------------------------------------------")
#
# for moduleId, actionName in result["bestModuleActions"].items():
#     print(f"{moduleId:<10}: {actionName}")
#
#
# print()
# print("Search statistics")
# print("----------------------------------------------------------")
# print(f"Beam width:             {result['beamWidth']}")
# print(f"Evaluated candidates:   {result['evaluatedCombinations']}")
# print(f"Pruned candidates:      {result['prunedCombinations']}")
# print(f"Final beam size:        {result['finalBeamSize']}")
# print(f"Execution time:         {elapsedTime:.4f} s")
#
#
# # ==========================================================
# # Best result
# # ==========================================================
#
# bestResult = result["bestResult"]
#
# print()
# print("Best predicted result")
# print("----------------------------------------------------------")
# print(f"Cost:                   {bestResult['cost']:.6f}")
# print(f"GSI:                    {bestResult['gsi']}")
# print(f"Nominal GSI:            {bestResult.get('nominalGSI')}")
# print(f"Corrected GSI:          {bestResult.get('correctedGSI')}")
# print(f"Capacity penalty:       {bestResult['capacityPenalty']}")
# print(f"QoS penalty:            {bestResult['qosPenalty']}")
# print(f"Valid:                   {bestResult['valid']}")
#
#
# # ==========================================================
# # Predicted capacity for selected action
# # ==========================================================
#
# predictedRaw = bestResult.get("rawPrediction")
#
# if predictedRaw is not None:
#
#     print()
#     print("Predicted raw ICU")
#     print("----------------------------------------------------------")
#
#     for metric in ["ICU_cpu", "ICU_mem", "ICU_net", "ICU_stor"]:
#         if metric in predictedRaw:
#             value = predictedRaw[metric]
#             print(f"{metric:<10}: {value:.6f} ({value * 100:.2f}%)")
#
#
# print()
# print("==========================================================")
# print("TEST COMPLETED")
# print("==========================================================")

# import time
#
# from Experiments.setupBuilding import system
# from MPC.mpc_controller import choose_best_action_horizon_1_spatial_beam
# from MPC.system_utils import clone_system
#
#
# # ==========================================================
# # Test configuration
# # ==========================================================
#
# DELTA_TIME = 3600
#
# TEST_HOURS = [
#     0,
#     8,
#     19
# ]
#
# BEAM_WIDTHS = [
#     10,
#     20,
#     30,
#     50
# ]
#
#
# # ==========================================================
# # Run tests
# # ==========================================================
#
# results = []
#
# for hour in TEST_HOURS:
#
#     print()
#     print("==========================================================")
#     print(f"HOUR {hour}")
#     print("==========================================================")
#
#     for beamWidth in BEAM_WIDTHS:
#
#         testSystem = clone_system(system)
#
#         print()
#         print("----------------------------------------------------------")
#         print(f"Beam width = {beamWidth}")
#         print("----------------------------------------------------------")
#
#         startTime = time.perf_counter()
#
#         result = choose_best_action_horizon_1_spatial_beam(
#             system=testSystem,
#             deltaTime=DELTA_TIME,
#             hour=hour,
#             errorEstimate=None,
#             beamWidth=beamWidth
#         )
#
#         elapsedTime = time.perf_counter() - startTime
#
#         bestActions = result["bestModuleActions"]
#         bestResult = result["bestResult"]
#
#         testResult = {
#             "hour": hour,
#             "beamWidth": beamWidth,
#             "cost": bestResult["cost"],
#             "gsi": bestResult["gsi"],
#             "evaluated": result["evaluatedCombinations"],
#             "pruned": result["prunedCombinations"],
#             "time": elapsedTime,
#             "actions": bestActions.copy()
#         }
#
#         results.append(testResult)
#
#         print(f"Cost:                 {bestResult['cost']:.6f}")
#         print(f"GSI:                  {bestResult['gsi']:.6f}")
#         print(f"Evaluated candidates: {result['evaluatedCombinations']}")
#         print(f"Pruned candidates:    {result['prunedCombinations']}")
#         print(f"Execution time:       {elapsedTime:.4f} s")
#
#         print()
#         print("Selected actions:")
#
#         for moduleId, actionName in bestActions.items():
#             print(f"  {moduleId:<10}: {actionName}")
#
#
# # ==========================================================
# # Summary
# # ==========================================================
#
# print()
# print()
# print("==========================================================")
# print("SUMMARY")
# print("==========================================================")
#
# print(
#     f"{'Hour':<6}"
#     f"{'Beam':<8}"
#     f"{'Cost':<12}"
#     f"{'GSI':<12}"
#     f"{'Evaluated':<12}"
#     f"{'Pruned':<10}"
#     f"{'Time (s)':<10}"
# )
#
# print("-" * 70)
#
# for result in results:
#
#     print(
#         f"{result['hour']:<6}"
#         f"{result['beamWidth']:<8}"
#         f"{result['cost']:<12.6f}"
#         f"{result['gsi']:<12.6f}"
#         f"{result['evaluated']:<12}"
#         f"{result['pruned']:<10}"
#         f"{result['time']:<10.4f}"
#     )
#
#
# # ==========================================================
# # Compare actions against beamWidth = 50
# # ==========================================================
#
# print()
# print("==========================================================")
# print("ACTION COMPARISON AGAINST BEAM WIDTH 50")
# print("==========================================================")
#
# for hour in TEST_HOURS:
#
#     hourResults = [
#         result
#         for result in results
#         if result["hour"] == hour
#     ]
#
#     reference = next(
#         result
#         for result in hourResults
#         if result["beamWidth"] == 50
#     )
#
#     print()
#     print(f"HOUR {hour}")
#     print("----------------------------------------------------------")
#
#     for result in hourResults:
#
#         sameActions = (
#             result["actions"]
#             == reference["actions"]
#         )
#
#         costDifference = (
#             result["cost"]
#             - reference["cost"]
#         )
#
#         print(
#             f"Beam {result['beamWidth']:<3} | "
#             f"Same actions: {str(sameActions):<5} | "
#             f"Cost difference: {costDifference:.8f}"
#         )
#
#
# print()
# print("==========================================================")
# print("TEST COMPLETED")
# print("==========================================================")

import time
import statistics

from Experiments.setupBuilding import system
from MPC.Disturbances import generate_energy_disturbances_by_device_type

from MPC.mpc_controller import choose_best_action_horizon_1_spatial_beam
from MPC.control_actions import apply_module_actions
from MPC.system_utils import clone_system, direct_icu_ratios



# ==========================================================
# Experiment configuration
# ==========================================================

DELTA_TIME = 3600
TOTAL_HOURS = 24
BEAM_WIDTH = 10

CAPACITY_PENALTY_WEIGHT = 100
QOS_PENALTY_WEIGHT = 50

ERROR_ALPHA = 0.30

CORRECTABLE_METRICS = {
    "WCI",
    "NEC",
    "PUE",
    "GHG",
    "EW"
}
DEVICE_TYPE_NAMES = [
    "SensorA",
    "SensorB",
    "SensorC",
    "camera",
    "ApA",
    "ApB",
    "ServA",
    "ServB"
]

# ==========================================================
# Prediction error helpers
# ==========================================================

def calculate_metric_errors(actualRaw, predictedRaw):

    errors = {}

    for metric in CORRECTABLE_METRICS:

        if metric not in actualRaw or metric not in predictedRaw:
            continue

        predictedValue = predictedRaw[metric]
        actualValue = actualRaw[metric]

        if predictedValue == 0:
            errors[metric] = 0
        else:
            errors[metric] = (
                actualValue - predictedValue
            ) / predictedValue

    return errors


def update_error_estimate(errorEstimate, currentErrors, alpha):

    updatedEstimate = errorEstimate.copy()

    for metric, currentError in currentErrors.items():

        previousError = updatedEstimate.get(metric, 0)

        updatedEstimate[metric] = (
            alpha * currentError
            + (1 - alpha) * previousError
        )

    return updatedEstimate


# ==========================================================
# Run 24-hour simulation
# ==========================================================

def run_simulation():

    testSystem = clone_system(system)

    stepHours = DELTA_TIME / 3600
    totalSteps = int(TOTAL_HOURS / stepHours)

    disturbances = generate_energy_disturbances_by_device_type(
        deviceTypeNames=DEVICE_TYPE_NAMES,
        totalSteps=totalSteps,
        maxVariation=0.10,
        seed=42
    )

    errorEstimate = {}

    history = []

    initialUsedStorage = testSystem.usedStorage
    initialICUStor = testSystem.ICUSto()

    print()
    print("==========================================================")
    print("BUILDING - H1 SPATIAL BEAM MPC")
    print("==========================================================")
    print(f"Simulation hours:       {TOTAL_HOURS}")
    print(f"Delta time:             {DELTA_TIME} s")
    print(f"Beam width:             {BEAM_WIDTH}")
    print(f"Error alpha:            {ERROR_ALPHA}")
    print(f"Initial storage:        {initialUsedStorage:.2f}")
    print(f"Initial ICU storage:    {initialICUStor:.6f}")
    print("==========================================================")

    simulationStart = time.perf_counter()

    for step in range(totalSteps):

        hour = step * stepHours

        print()
        print("----------------------------------------------------------")
        print(f"HOUR {hour:.1f}")
        print("----------------------------------------------------------")

        # ==================================================
        # 1. MPC decision
        # ==================================================

        decisionStart = time.perf_counter()

        decision = choose_best_action_horizon_1_spatial_beam(
            system=testSystem,
            deltaTime=DELTA_TIME,
            hour=hour,
            errorEstimate=errorEstimate,
            beamWidth=BEAM_WIDTH,
            capacityPenaltyWeight=CAPACITY_PENALTY_WEIGHT,
            qosPenaltyWeight=QOS_PENALTY_WEIGHT
        )

        decisionTime = time.perf_counter() - decisionStart

        moduleActions = decision["bestModuleActions"]
        bestResult = decision["bestResult"]

        nominalGSI = bestResult["nominalGSI"]
        correctedGSI = bestResult["correctedGSI"]
        nominalRawPrediction = bestResult["rawPrediction"]

        # ==================================================
        # 2. Apply selected action to REAL system
        # ==================================================

        apply_module_actions(
            system=testSystem,
            moduleActions=moduleActions
        )

        # ==================================================
        # 3. Apply real disturbance and advance system
        # ==================================================

        energyMultipliers = disturbances[step]

        actualState, actualGSI = testSystem.stepWithEnergyDisturbance(
            deltaTime=DELTA_TIME,
            energyMultipliers=energyMultipliers
        )

        actualRaw = testSystem.calculateRawState(
            deltaTime=DELTA_TIME,
            energyMultipliers=energyMultipliers
        )

        # ==================================================
        # 4. Update adaptive prediction error
        # ==================================================

        currentErrors = calculate_metric_errors(
            actualRaw=actualRaw,
            predictedRaw=nominalRawPrediction
        )

        errorEstimate = update_error_estimate(
            errorEstimate=errorEstimate,
            currentErrors=currentErrors,
            alpha=ERROR_ALPHA
        )

        # ==================================================
        # 5. Capacity state after real step
        # ==================================================

        icus = direct_icu_ratios(testSystem)

        usedStorage = testSystem.usedStorage
        icuStor = icus["ICU_stor"]

        # ==================================================
        # 6. Prediction errors
        # ==================================================

        nominalGSIError = actualGSI - nominalGSI
        correctedGSIError = actualGSI - correctedGSI

        # ==================================================
        # 7. Save history
        # ==================================================

        history.append({
            "hour": hour,

            "actualGSI": actualGSI,
            "nominalGSI": nominalGSI,
            "correctedGSI": correctedGSI,

            "nominalGSIError": nominalGSIError,
            "correctedGSIError": correctedGSIError,

            "moduleActions": moduleActions.copy(),

            "ICU_cpu": icus["ICU_cpu"],
            "ICU_mem": icus["ICU_mem"],
            "ICU_net": icus["ICU_net"],
            "ICU_stor": icus["ICU_stor"],

            "usedStorage": usedStorage,

            "capacityPenalty": bestResult["capacityPenalty"],
            "qosPenalty": bestResult["qosPenalty"],

            "evaluatedCandidates": decision["evaluatedCombinations"],
            "prunedCandidates": decision["prunedCombinations"],

            "decisionTime": decisionTime,

            "currentErrors": currentErrors.copy(),
            "errorEstimate": errorEstimate.copy(),

            "energyMultipliers": energyMultipliers
        })

        # ==================================================
        # 8. Print step result
        # ==================================================

        print(f"Actions: {moduleActions}")

        print()
        print(f"Nominal predicted GSI:   {nominalGSI:.6f}")
        print(f"Corrected predicted GSI: {correctedGSI:.6f}")
        print(f"Actual observed GSI:     {actualGSI:.6f}")

        print(f"Nominal GSI error:       {nominalGSIError:+.6f}")
        print(f"Corrected GSI error:     {correctedGSIError:+.6f}")

        print()
        print(f"ICU CPU:                 {icus['ICU_cpu']:.6f}")
        print(f"ICU MEM:                 {icus['ICU_mem']:.6f}")
        print(f"ICU NET:                 {icus['ICU_net']:.6f}")
        print(f"ICU STOR:                {icus['ICU_stor']:.6f}")

        print()
        print(f"Candidates evaluated:    {decision['evaluatedCombinations']}")
        print(f"Candidates pruned:       {decision['prunedCombinations']}")
        print(f"Decision time:           {decisionTime:.4f} s")

        print()
        print("Current metric errors:")

        for metric, value in currentErrors.items():
            print(f"  {metric:<8} {value * 100:+.3f}%")

        print()
        print(f"Filtered error estimate (alpha={ERROR_ALPHA:.2f}):")

        for metric, value in errorEstimate.items():
            print(f"  {metric:<8} {value * 100:+.3f}%")

    totalExecutionTime = time.perf_counter() - simulationStart

    return (
        history,
        totalExecutionTime,
        initialUsedStorage,
        initialICUStor
    )


# ==========================================================
# Summary
# ==========================================================

def print_summary(
    history,
    totalExecutionTime,
    initialUsedStorage,
    initialICUStor
):

    actualGSIs = [
        row["actualGSI"]
        for row in history
    ]

    nominalErrors = [
        abs(row["nominalGSIError"])
        for row in history
    ]

    correctedErrors = [
        abs(row["correctedGSIError"])
        for row in history
    ]

    decisionTimes = [
        row["decisionTime"]
        for row in history
    ]

    cpuValues = [
        row["ICU_cpu"]
        for row in history
    ]

    memValues = [
        row["ICU_mem"]
        for row in history
    ]

    netValues = [
        row["ICU_net"]
        for row in history
    ]

    storValues = [
        row["ICU_stor"]
        for row in history
    ]

    totalEvaluated = sum(
        row["evaluatedCandidates"]
        for row in history
    )

    totalPruned = sum(
        row["prunedCandidates"]
        for row in history
    )

    qosViolations = sum(
        1
        for row in history
        if row["qosPenalty"] > 0
    )

    capacityViolations = sum(
        1
        for row in history
        if (
            row["ICU_cpu"] > 1
            or row["ICU_mem"] > 1
            or row["ICU_net"] > 1
            or row["ICU_stor"] > 1
        )
    )

    nominalMAE = statistics.mean(
        nominalErrors
    )

    correctedMAE = statistics.mean(
        correctedErrors
    )

    if nominalMAE > 0:
        predictionImprovement = (
            (nominalMAE - correctedMAE)
            / nominalMAE
        ) * 100
    else:
        predictionImprovement = 0

    print()
    print()
    print("==========================================================")
    print("BUILDING - 24H SPATIAL BEAM MPC SUMMARY")
    print("==========================================================")

    print()
    print("---------------- GSI ----------------")
    print(f"Mean GSI:               {statistics.mean(actualGSIs):.6f}")
    print(f"Median GSI:             {statistics.median(actualGSIs):.6f}")
    print(f"Minimum GSI:            {min(actualGSIs):.6f}")
    print(f"Maximum GSI:            {max(actualGSIs):.6f}")
    print(f"GSI standard deviation: {statistics.pstdev(actualGSIs):.6f}")

    print()
    print("----------- PREDICTION QUALITY -----------")
    print(f"Nominal MAE:            {nominalMAE:.8f}")
    print(f"Corrected MAE:          {correctedMAE:.8f}")
    print(f"MAE improvement:        {predictionImprovement:+.2f}%")

    print()
    print("---------------- CAPACITY ----------------")
    print(f"Mean CPU ICU:           {statistics.mean(cpuValues):.6f}")
    print(f"Max CPU ICU:            {max(cpuValues):.6f}")

    print(f"Mean MEM ICU:           {statistics.mean(memValues):.6f}")
    print(f"Max MEM ICU:            {max(memValues):.6f}")

    print(f"Mean NET ICU:           {statistics.mean(netValues):.6f}")
    print(f"Max NET ICU:            {max(netValues):.6f}")

    print(f"Mean STOR ICU:          {statistics.mean(storValues):.6f}")
    print(f"Max STOR ICU:           {max(storValues):.6f}")

    print()
    print("---------------- STORAGE ----------------")
    print(f"Initial ICUStor:        {initialICUStor:.6f}")
    print(f"Final ICUStor:          {history[-1]['ICU_stor']:.6f}")

    print(f"Initial used storage:   {initialUsedStorage:.2f}")
    print(f"Final used storage:     {history[-1]['usedStorage']:.2f}")

    print()
    print("-------------- SEARCH ----------------")
    print(f"Beam width:             {BEAM_WIDTH}")
    print(f"Total evaluated:        {totalEvaluated}")
    print(f"Total pruned:           {totalPruned}")

    print()
    print("------------ COMPUTATION ------------")
    print(f"Mean decision time:     {statistics.mean(decisionTimes):.4f} s")
    print(f"Max decision time:      {max(decisionTimes):.4f} s")
    print(f"Total execution time:   {totalExecutionTime:.2f} s")
    print(f"Total execution time:   {totalExecutionTime / 60:.2f} min")

    print()
    print("------------ CONSTRAINTS ------------")
    print(f"QoS violations:         {qosViolations}")
    print(f"Capacity violations:    {capacityViolations}")

    print()
    print("==========================================================")


# ==========================================================
# Main
# ==========================================================

if __name__ == "__main__":

    history, elapsedTime, initialStorage, initialICUStor = (
        run_simulation()
    )

    print_summary(
        history=history,
        totalExecutionTime=elapsedTime,
        initialUsedStorage=initialStorage,
        initialICUStor=initialICUStor
    )