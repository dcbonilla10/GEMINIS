import statistics
import time

import matplotlib.pyplot as plt

from Experiments.setupLab import baseSystem
from MPC.Disturbances import generate_energy_disturbances_by_device_type
from MPC.control_actions import apply_module_actions
from MPC.mpc_controller import choose_best_action_horizon_1, choose_best_action_horizon_N_beam
from MPC.prediction_error import calculate_metric_errors, update_error_estimate
from MPC.system_utils import clone_system

# ==========================================================
# Metrics corrected by the adaptive prediction model
# ==========================================================

CORRECTABLE_METRICS = {"WCI", "NEC", "PUE", "GHG", "EW"}


# ==========================================================
# Utility: calculate metric prediction errors
# ==========================================================

def calculate_current_errors(nominalPredictedRaw, observedRaw):
    predictedMetrics = {metric: nominalPredictedRaw[metric]

                        for metric in CORRECTABLE_METRICS}

    observedMetrics = {metric: observedRaw[metric]

                       for metric in CORRECTABLE_METRICS}

    return calculate_metric_errors(predictedMetrics=predictedMetrics, observedMetrics=observedMetrics)


# ==========================================================
# Utility: print disturbances
# ==========================================================

def print_disturbances(energyMultipliers):
    disturbanceText = ", ".join(f"{name}:{multiplier:.3f}" for name, multiplier in energyMultipliers.items())

    print()
    print("Energy disturbances:")
    print(f"  {disturbanceText}")


# ==========================================================
# Utility: print prediction errors
# ==========================================================

def print_prediction_errors(currentErrors, errorEstimate, errorAlpha):
    print()
    print("Current metric errors:")

    for metric, error in (currentErrors.items()):
        print(f"  {metric:<8} "
              f"{error * 100:+.3f}%")

    print()
    print(f"Filtered error estimate "
          f"(alpha={errorAlpha:.2f}):")

    for metric, error in (errorEstimate.items()):
        print(f"  {metric:<8} "
              f"{error * 100:+.3f}%")


# ==========================================================
# Horizon 1 adaptive simulation
# ==========================================================

def run_horizon_1(system, deltaTime, totalHours, disturbances, errorAlpha=0.30, capacityPenaltyWeight=100,
                  qosPenaltyWeight=50):
    history = []

    stepHours = (deltaTime / 3600)

    totalSteps = int(totalHours / stepHours)

    # ------------------------------------------------------
    # Initial state
    # ------------------------------------------------------

    initialUsedStorage = (system.usedStorage)

    initialICUStor = (system.ICUSto())

    # ------------------------------------------------------
    # Initially there is no estimated model error
    # ------------------------------------------------------

    errorEstimate = {}

    startTime = (time.perf_counter())

    # ======================================================
    # Receding Horizon loop
    # ======================================================

    for step in range(totalSteps):
        hour = (step * stepHours)

        # ==================================================
        # 1. MPC optimization
        # ==================================================

        decision = (
            choose_best_action_horizon_1(system=system, deltaTime=deltaTime, hour=hour, errorEstimate=errorEstimate,
                                         capacityPenaltyWeight=capacityPenaltyWeight,
                                         qosPenaltyWeight=qosPenaltyWeight))

        moduleActions = (decision["bestModuleActions"])

        bestResult = (decision["bestResult"])

        # --------------------------------------------------
        # Predictions for selected action
        # --------------------------------------------------

        nominalPredictedGSI = (bestResult["nominalGSI"])

        correctedPredictedGSI = (bestResult["correctedGSI"])

        nominalPredictedRaw = (bestResult["rawPrediction"])

        correctedPredictedRaw = (bestResult["correctedRawPrediction"])

        # Store the estimate actually used for this decision
        errorEstimateUsed = (errorEstimate.copy())

        # ==================================================
        # 2. Apply selected action to REAL system
        # ==================================================

        apply_module_actions(system=system, moduleActions=moduleActions)

        # ==================================================
        # 3. Execute REAL disturbed plant
        # ==================================================

        energyMultipliers = (disturbances[step])

        state, actualGSI = (system.stepWithEnergyDisturbance(deltaTime=deltaTime, energyMultipliers=energyMultipliers))

        # ==================================================
        # 4. Observability
        # ==================================================

        observedRaw = (system.calculateRawState(deltaTime=deltaTime, energyMultipliers=energyMultipliers))

        # ==================================================
        # 5. Compare nominal prediction with observation
        # ==================================================

        currentErrors = (calculate_current_errors(nominalPredictedRaw=nominalPredictedRaw, observedRaw=observedRaw))

        # ==================================================
        # 6. Update model-error estimate
        #
        # Used only from NEXT control step onward.
        # ==================================================

        errorEstimate = (
            update_error_estimate(previousEstimate=errorEstimate, currentErrors=currentErrors, alpha=errorAlpha))

        # ==================================================
        # 7. Current persistent system state
        # ==================================================

        usedStorage = (system.usedStorage)

        icuStor = (system.ICUSto())

        # ==================================================
        # 8. GSI prediction errors
        # ==================================================

        nominalGSIError = (actualGSI - nominalPredictedGSI)

        correctedGSIError = (actualGSI - correctedPredictedGSI)

        # ==================================================
        # 9. Save history
        # ==================================================

        history.append({

            "hour": hour,

            "moduleActions": moduleActions.copy(),

            # GSI
            "nominalPredictedGSI": nominalPredictedGSI,

            "predictedGSI": correctedPredictedGSI,

            "actualGSI": actualGSI,

            # Compatibility
            "gsi": actualGSI,

            "nominalGSIError": nominalGSIError,

            "correctedGSIError": correctedGSIError,

            # Raw metrics
            "nominalPredictedRaw": nominalPredictedRaw.copy(),

            "correctedPredictedRaw": correctedPredictedRaw.copy(),

            "observedRaw": observedRaw.copy(),

            # Error adaptation
            "currentErrors": currentErrors.copy(),

            "errorEstimateUsed": errorEstimateUsed.copy(),

            "errorEstimate": errorEstimate.copy(),

            # External disturbance
            "energyMultipliers": energyMultipliers.copy(),

            # Persistent state
            "usedStorage": usedStorage,

            "icuStor": icuStor,

            # Objective
            "cost": bestResult["cost"],

            "capacityPenalty": bestResult["capacityPenalty"],

            "qosPenalty": bestResult["qosPenalty"],

            "evaluatedCandidates": decision["evaluatedCombinations"]})

        # ==================================================
        # 10. Print
        # ==================================================

        print()
        print("----------------------------------------------------------")

        print(f"[H1] Hour {hour:.1f}")

        print("----------------------------------------------------------")

        print(f"Actions: "
              f"{moduleActions}")

        print()

        print(f"Nominal predicted GSI:   "
              f"{nominalPredictedGSI:.6f}")

        print(f"Corrected predicted GSI: "
              f"{correctedPredictedGSI:.6f}")

        print(f"Actual observed GSI:     "
              f"{actualGSI:.6f}")

        print(f"Nominal GSI error:       "
              f"{nominalGSIError:+.6f}")

        print(f"Corrected GSI error:     "
              f"{correctedGSIError:+.6f}")

        print()

        print(f"ICUStor:                 "
              f"{icuStor:.6f}")

        print(f"Storage:                 "
              f"{usedStorage:.2f}")

        print(f"Candidates:              "
              f"{decision['evaluatedCombinations']}")

        print_disturbances(energyMultipliers)

        print_prediction_errors(currentErrors=currentErrors, errorEstimate=errorEstimate, errorAlpha=errorAlpha)

    elapsedTime = (time.perf_counter() - startTime)

    metadata = {

        "initialUsedStorage": initialUsedStorage,

        "initialICUStor": initialICUStor,

        "errorAlpha": errorAlpha}

    return (history, elapsedTime, metadata)


# ==========================================================
# Horizon N Beam Search adaptive simulation
# ==========================================================

def run_horizon_N_beam(system, deltaTime, totalHours, disturbances, horizon=4, beamWidth=20, errorAlpha=0.30,
                       capacityPenaltyWeight=100, qosPenaltyWeight=50, discountFactor=1.0):
    history = []

    stepHours = (deltaTime / 3600)

    totalSteps = int(totalHours / stepHours)

    # ------------------------------------------------------
    # Initial state
    # ------------------------------------------------------

    initialUsedStorage = (system.usedStorage)

    initialICUStor = (system.ICUSto())

    # ------------------------------------------------------
    # Independent error estimator for HN
    # ------------------------------------------------------

    errorEstimate = {}

    startTime = (time.perf_counter())

    # ======================================================
    # Receding Horizon loop
    # ======================================================

    for step in range(totalSteps):

        hour = (step * stepHours)

        # ==================================================
        # 1. Beam Search optimization
        #
        # errorEstimate is fixed during the entire
        # prediction horizon.
        # ==================================================

        decision = (
            choose_best_action_horizon_N_beam(system=system, deltaTime=deltaTime, startHour=hour, horizon=horizon,
                                              beamWidth=beamWidth, errorEstimate=errorEstimate,
                                              capacityPenaltyWeight=capacityPenaltyWeight,
                                              qosPenaltyWeight=qosPenaltyWeight, discountFactor=discountFactor))

        # ==================================================
        # 2. Receding Horizon:
        # Apply ONLY first action
        # ==================================================

        moduleActions = (decision["bestModuleActions"])

        firstStepDetails = (decision["bestDetails"][0])

        # --------------------------------------------------
        # Prediction associated with applied first action
        # --------------------------------------------------

        nominalPredictedGSI = (firstStepDetails["nominalGSI"])

        correctedPredictedGSI = (firstStepDetails["correctedGSI"])

        nominalPredictedRaw = (firstStepDetails["rawPrediction"])

        correctedPredictedRaw = (firstStepDetails["correctedRawPrediction"])

        errorEstimateUsed = (errorEstimate.copy())

        # ==================================================
        # 3. Apply action to REAL system
        # ==================================================

        apply_module_actions(system=system, moduleActions=moduleActions)

        # ==================================================
        # 4. Execute REAL disturbed system
        # ==================================================

        energyMultipliers = (disturbances[step])

        state, actualGSI = (system.stepWithEnergyDisturbance(deltaTime=deltaTime, energyMultipliers=energyMultipliers))

        # ==================================================
        # 5. Observability
        # ==================================================

        observedRaw = (system.calculateRawState(deltaTime=deltaTime, energyMultipliers=energyMultipliers))

        # ==================================================
        # 6. Compare NOMINAL model against observation
        # ==================================================

        currentErrors = (calculate_current_errors(nominalPredictedRaw=nominalPredictedRaw, observedRaw=observedRaw))

        # ==================================================
        # 7. Update estimator for NEXT RH iteration
        # ==================================================

        errorEstimate = (
            update_error_estimate(previousEstimate=errorEstimate, currentErrors=currentErrors, alpha=errorAlpha))

        # ==================================================
        # 8. Persistent state
        # ==================================================

        usedStorage = (system.usedStorage)

        icuStor = (system.ICUSto())

        # ==================================================
        # 9. GSI prediction errors
        # ==================================================

        nominalGSIError = (actualGSI - nominalPredictedGSI)

        correctedGSIError = (actualGSI - correctedPredictedGSI)

        # ==================================================
        # 10. Save history
        # ==================================================

        history.append({

            "hour": hour,

            "moduleActions": moduleActions.copy(),

            # GSI
            "nominalPredictedGSI": nominalPredictedGSI,

            "predictedGSI": correctedPredictedGSI,

            "actualGSI": actualGSI,

            # Compatibility
            "gsi": actualGSI,

            "nominalGSIError": nominalGSIError,

            "correctedGSIError": correctedGSIError,

            # Raw metrics
            "nominalPredictedRaw": nominalPredictedRaw.copy(),

            "correctedPredictedRaw": correctedPredictedRaw.copy(),

            "observedRaw": observedRaw.copy(),

            # Adaptive model
            "currentErrors": currentErrors.copy(),

            "errorEstimateUsed": errorEstimateUsed.copy(),

            "errorEstimate": errorEstimate.copy(),

            # Plant disturbance
            "energyMultipliers": energyMultipliers.copy(),

            # Storage
            "usedStorage": usedStorage,

            "icuStor": icuStor,

            # MPC objective
            "stageCost": firstStepDetails["stageCost"],

            "predictedCumulativeCost": decision["bestCost"],

            "capacityPenalty": firstStepDetails["capacityPenalty"],

            "qosPenalty": firstStepDetails["qosPenalty"],

            "evaluatedCandidates": decision["evaluatedCandidates"],

            "predictedSequence": decision["bestSequence"]})

        # ==================================================
        # 11. Print
        # ==================================================

        print()
        print("----------------------------------------------------------")

        print(f"[H{horizon}] Hour {hour:.1f}")

        print("----------------------------------------------------------")

        print(f"Actions: "
              f"{moduleActions}")

        print()

        print(f"Nominal predicted GSI:   "
              f"{nominalPredictedGSI:.6f}")

        print(f"Corrected predicted GSI: "
              f"{correctedPredictedGSI:.6f}")

        print(f"Actual observed GSI:     "
              f"{actualGSI:.6f}")

        print(f"Nominal GSI error:       "
              f"{nominalGSIError:+.6f}")

        print(f"Corrected GSI error:     "
              f"{correctedGSIError:+.6f}")

        print()

        print(f"ICUStor:                 "
              f"{icuStor:.6f}")

        print(f"Storage:                 "
              f"{usedStorage:.2f}")

        print(f"Candidates:              "
              f"{decision['evaluatedCandidates']}")

        print_disturbances(energyMultipliers)

        print_prediction_errors(currentErrors=currentErrors, errorEstimate=errorEstimate, errorAlpha=errorAlpha)

        # ==================================================
        # Show full prediction from first RH iteration
        # ==================================================

        if step == 0:

            print()
            print("==============================================")

            print(f"H{horizon} ADAPTIVE PREDICTION "
                  f"FROM HOUR 0")

            print("==============================================")

            for detail in (decision["bestDetails"]):
                print(f"Hour "
                      f"{detail['hour']:.1f} | "
                      f"Actions = "
                      f"{detail['moduleActions']} | "
                      f"Nominal GSI = "
                      f"{detail['nominalGSI']:.6f} | "
                      f"Corrected GSI = "
                      f"{detail['correctedGSI']:.6f} | "
                      f"Capacity penalty = "
                      f"{detail['capacityPenalty']:.6f} | "
                      f"Cumulative cost = "
                      f"{detail['cumulativeCost']:.6f}")

    elapsedTime = (time.perf_counter() - startTime)

    metadata = {

        "initialUsedStorage": initialUsedStorage,

        "initialICUStor": initialICUStor,

        "errorAlpha": errorAlpha}

    return (history, elapsedTime, metadata)


# ==========================================================
# Numerical summary
# ==========================================================

def summarize_history(history, elapsedTime, metadata, name):
    actualGSIValues = [row["actualGSI"] for row in history]

    nominalPredictedGSIValues = [row["nominalPredictedGSI"] for row in history]

    correctedPredictedGSIValues = [row["predictedGSI"] for row in history]

    nominalErrors = [row["actualGSI"] - row["nominalPredictedGSI"]

                     for row in history]

    correctedErrors = [row["actualGSI"] - row["predictedGSI"]

                       for row in history]

    nominalAbsoluteErrors = [abs(error) for error in nominalErrors]

    correctedAbsoluteErrors = [abs(error) for error in correctedErrors]

    nominalSquaredErrors = [error ** 2 for error in nominalErrors]

    correctedSquaredErrors = [error ** 2 for error in correctedErrors]

    icuStorValues = [row["icuStor"] for row in history]

    storageValues = [row["usedStorage"] for row in history]

    totalCandidates = sum(row["evaluatedCandidates"] for row in history)

    qosViolations = sum(1 for row in history if row["qosPenalty"] > 0)

    capacityViolations = sum(1 for row in history if row["capacityPenalty"] > 0)

    return {

        "name": name,

        # ----------------------------------------------
        # Actual GSI
        # ----------------------------------------------

        "meanActualGSI": statistics.mean(actualGSIValues),

        "medianActualGSI": statistics.median(actualGSIValues),

        "minActualGSI": min(actualGSIValues),

        "maxActualGSI": max(actualGSIValues),

        "stdActualGSI": (statistics.stdev(actualGSIValues) if len(actualGSIValues) > 1 else 0),

        # ----------------------------------------------
        # Prediction means
        # ----------------------------------------------

        "meanNominalPredictedGSI": statistics.mean(nominalPredictedGSIValues),

        "meanCorrectedPredictedGSI": statistics.mean(correctedPredictedGSIValues),

        # ----------------------------------------------
        # Prediction quality
        # ----------------------------------------------

        "nominalMAE": statistics.mean(nominalAbsoluteErrors),

        "correctedMAE": statistics.mean(correctedAbsoluteErrors),

        "nominalRMSE": (statistics.mean(nominalSquaredErrors) ** 0.5),

        "correctedRMSE": (statistics.mean(correctedSquaredErrors) ** 0.5),

        "nominalBias": statistics.mean(nominalErrors),

        "correctedBias": statistics.mean(correctedErrors),

        # ----------------------------------------------
        # Storage
        # ----------------------------------------------

        "initialUsedStorage": metadata["initialUsedStorage"],

        "finalUsedStorage": storageValues[-1],

        "maxUsedStorage": max(storageValues),

        "initialICUStor": metadata["initialICUStor"],

        "finalICUStor": icuStorValues[-1],

        "maxICUStor": max(metadata["initialICUStor"], max(icuStorValues)),

        # ----------------------------------------------
        # Computation
        # ----------------------------------------------

        "totalCandidates": totalCandidates,

        "elapsedTime": elapsedTime,

        # ----------------------------------------------
        # Violations
        # ----------------------------------------------

        "qosViolations": qosViolations,

        "capacityViolations": capacityViolations,

        "errorAlpha": metadata["errorAlpha"]}


# ==========================================================
# Print numerical summary
# ==========================================================

def print_summary(summary):
    print()
    print("==========================================================")

    print(summary["name"])

    print("==========================================================")

    print()
    print("---------------- ACTUAL GSI ----------------")

    print(f"Mean actual GSI:          "
          f"{summary['meanActualGSI']:.6f}")

    print(f"Median actual GSI:        "
          f"{summary['medianActualGSI']:.6f}")

    print(f"Minimum actual GSI:       "
          f"{summary['minActualGSI']:.6f}")

    print(f"Maximum actual GSI:       "
          f"{summary['maxActualGSI']:.6f}")

    print(f"GSI standard deviation:  "
          f"{summary['stdActualGSI']:.6f}")

    print()
    print("------------- PREDICTION QUALITY -------------")

    print(f"Mean nominal predicted:   "
          f"{summary['meanNominalPredictedGSI']:.6f}")

    print(f"Mean corrected predicted: "
          f"{summary['meanCorrectedPredictedGSI']:.6f}")

    print()

    print(f"Nominal MAE:              "
          f"{summary['nominalMAE']:.9f}")

    print(f"Corrected MAE:            "
          f"{summary['correctedMAE']:.9f}")

    print()

    print(f"Nominal RMSE:             "
          f"{summary['nominalRMSE']:.9f}")

    print(f"Corrected RMSE:           "
          f"{summary['correctedRMSE']:.9f}")

    print()

    print(f"Nominal bias:             "
          f"{summary['nominalBias']:+.9f}")

    print(f"Corrected bias:           "
          f"{summary['correctedBias']:+.9f}")

    if summary["nominalMAE"] > 0:

        maeImprovement = ((summary["nominalMAE"] - summary["correctedMAE"]) / summary["nominalMAE"]) * 100

    else:

        maeImprovement = 0

    print()

    print(f"MAE improvement:          "
          f"{maeImprovement:+.3f}%")

    print()
    print("---------------- STORAGE ----------------")

    print(f"Initial ICUStor:          "
          f"{summary['initialICUStor']:.6f}")

    print(f"Final ICUStor:            "
          f"{summary['finalICUStor']:.6f}")

    print(f"Maximum ICUStor:          "
          f"{summary['maxICUStor']:.6f}")

    print(f"Initial used storage:     "
          f"{summary['initialUsedStorage']:.2f}")

    print(f"Final used storage:       "
          f"{summary['finalUsedStorage']:.2f}")

    print()
    print("-------------- COMPUTATION --------------")

    print(f"Total candidates:         "
          f"{summary['totalCandidates']}")

    print(f"Execution time:           "
          f"{summary['elapsedTime']:.2f} s")

    print(f"Execution time:           "
          f"{summary['elapsedTime'] / 60:.2f} min")

    print(f"QoS violations:           "
          f"{summary['qosViolations']}")

    print(f"Capacity violations:      "
          f"{summary['capacityViolations']}")

    print(f"Error filter alpha:       "
          f"{summary['errorAlpha']:.2f}")


# ==========================================================
# H1 vs H4 comparison
# ==========================================================

def print_comparison(summaryH1, summaryH4):
    meanH1 = (summaryH1["meanActualGSI"])

    meanH4 = (summaryH4["meanActualGSI"])

    absoluteImprovement = (meanH4 - meanH1)

    if meanH1 != 0:

        relativeImprovement = (absoluteImprovement / meanH1) * 100

    else:

        relativeImprovement = 0

    timeRatio = (summaryH4["elapsedTime"] / summaryH1["elapsedTime"] if summaryH1["elapsedTime"] > 0 else 0)

    candidateRatio = (
        summaryH4["totalCandidates"] / summaryH1["totalCandidates"] if summaryH1["totalCandidates"] > 0 else 0)

    print()
    print("==========================================================")

    print("H1 vs H4 COMPARISON")

    print("==========================================================")

    print(f"H1 mean actual GSI:      "
          f"{meanH1:.6f}")

    print(f"H4 mean actual GSI:      "
          f"{meanH4:.6f}")

    print(f"Absolute improvement:    "
          f"{absoluteImprovement:.9f}")

    print(f"Relative improvement:    "
          f"{relativeImprovement:.6f}%")

    print()
    print("------------- PREDICTION QUALITY -------------")

    print(f"H1 corrected MAE:        "
          f"{summaryH1['correctedMAE']:.9f}")

    print(f"H4 corrected MAE:        "
          f"{summaryH4['correctedMAE']:.9f}")

    print(f"H1 corrected RMSE:       "
          f"{summaryH1['correctedRMSE']:.9f}")

    print(f"H4 corrected RMSE:       "
          f"{summaryH4['correctedRMSE']:.9f}")

    print()
    print("-------------- COMPUTATION --------------")

    print(f"Execution time ratio:    "
          f"{timeRatio:.2f}x")

    print(f"Candidate ratio:         "
          f"{candidateRatio:.2f}x")


# ==========================================================
# Compare actions
# ==========================================================

def compare_actions(historyH1, historyH4):
    differentSteps = 0
    differentModules = 0

    print()
    print("==========================================================")

    print("ACTION COMPARISON H1 vs H4")

    print("==========================================================")

    for rowH1, rowH4 in zip(historyH1, historyH4):

        actionsH1 = (rowH1["moduleActions"])

        actionsH4 = (rowH4["moduleActions"])

        if actionsH1 != actionsH4:

            differentSteps += 1

            print()
            print(f"Hour "
                  f"{rowH1['hour']:.1f}")

            print(f"H1: {actionsH1}")

            print(f"H4: {actionsH4}")

            for moduleId in (actionsH1.keys()):

                if (actionsH1[moduleId] != actionsH4[moduleId]):
                    differentModules += 1

                    print(f"  Module "
                          f"{moduleId}: "
                          f"{actionsH1[moduleId]} "
                          f"!= "
                          f"{actionsH4[moduleId]}")

    print()
    print("------------------------------------------")

    print(f"Different control steps: "
          f"{differentSteps} / "
          f"{len(historyH1)}")

    print(f"Different module decisions: "
          f"{differentModules}")


# ==========================================================
# GSI plot
# ==========================================================

def plot_actual_gsi(historyH1, historyH4):
    hours = [row["hour"] for row in historyH1]

    gsiH1 = [row["actualGSI"] for row in historyH1]

    gsiH4 = [row["actualGSI"] for row in historyH4]

    plt.figure(figsize=(14, 6))

    plt.plot(hours, gsiH1, label="Horizon 1", linewidth=1.5)

    plt.plot(hours, gsiH4, label="Horizon 4 - Beam Search", linewidth=1.5)

    plt.xlabel("Simulation hour")

    plt.ylabel("Observed GSI")

    plt.title("Actual GSI: H1 vs H4")

    plt.legend()
    plt.grid(True, alpha=0.3)

    plt.tight_layout()

    plt.savefig("HorizonCal/Adaptive_GSI_H1_vs_H4.png", dpi=300)

    plt.show()


# ==========================================================
# Prediction plot
# ==========================================================

def plot_predictions(history, name):
    hours = [row["hour"] for row in history]

    nominal = [row["nominalPredictedGSI"] for row in history]

    corrected = [row["predictedGSI"] for row in history]

    actual = [row["actualGSI"] for row in history]

    plt.figure(figsize=(14, 6))

    plt.plot(hours, nominal, label="Nominal prediction", linewidth=1.5)

    plt.plot(hours, corrected, label="Corrected prediction", linewidth=1.5)

    plt.plot(hours, actual, label="Observed GSI", linewidth=1.5)

    plt.xlabel("Simulation hour")

    plt.ylabel("GSI")

    plt.title(f"{name}: Nominal vs Corrected vs Observed")

    plt.legend()
    plt.grid(True, alpha=0.3)

    plt.tight_layout()

    plt.savefig("HorizonCal/NominalvsCorrectedvsObserved.png", dpi=300)

    plt.show()


# ==========================================================
# Main experiment
# ==========================================================

# def main():
#
#     # ======================================================
#     # Experiment configuration
#     # ======================================================
#
#     deltaTime = 3600
#
#     # Keep short while validating Beam Search adaptation
#     totalHours = 3
#
#     horizon = 4
#     beamWidths = [
#         1,
#         2,
#         5,
#         10,
#         20
#     ]
#
#     errorAlpha = 0.30
#
#     capacityPenaltyWeight = 100
#     qosPenaltyWeight = 50
#
#     discountFactor = 1.0
#
#     # ======================================================
#     # Simulation length
#     # ======================================================
#
#     stepHours = (
#         deltaTime / 3600
#     )
#
#     totalSteps = int(
#         totalHours
#         / stepHours
#     )
#
#     # ======================================================
#     # Device types
#     # ======================================================
#
#     deviceTypeNames = [
#         "SensorA",
#         "SensorB",
#         "SensorC",
#         "camera",
#         "ApA",
#         "ApB",
#         "ServA",
#         "ServB"
#     ]
#
#     # ======================================================
#     # Generate ONE common disturbance sequence
#     #
#     # Both H1 and H4 experience exactly the same
#     # simulated physical environment.
#     # ======================================================
#
#     disturbances = (
#         generate_energy_disturbances_by_device_type(
#             deviceTypeNames=deviceTypeNames,
#             totalSteps=totalSteps,
#             maxVariation=0.05,
#             persistence=0.80,
#             seed=42
#         )
#     )
#
#     # ======================================================
#     # Create identical initial systems
#     # ======================================================
#
#     baseSystem = createSystem(
#         deltaTime
#     )
#
#     systemH1 = clone_system(
#         baseSystem
#     )
#
#     systemH4 = clone_system(
#         baseSystem
#     )
#
#     # ======================================================
#     # Initial state
#     # ======================================================
#
#     print()
#     print(
#         "=========================================================="
#     )
#
#     print(
#         "INITIAL SYSTEM STATE"
#     )
#
#     print(
#         "=========================================================="
#     )
#
#     print(
#         f"Initial used storage: "
#         f"{baseSystem.usedStorage:.2f}"
#     )
#
#     print(
#         f"Initial ICUStor: "
#         f"{baseSystem.ICUSto():.6f}"
#     )
#
#     # ======================================================
#     # H1
#     # ======================================================
#
#     print()
#     print(
#         "##########################################################"
#     )
#
#     print(
#         "RUNNING ADAPTIVE HORIZON 1"
#     )
#
#     print(
#         "##########################################################"
#     )
#
#     (
#         historyH1,
#         timeH1,
#         metadataH1
#     ) = run_horizon_1(
#         system=systemH1,
#         deltaTime=deltaTime,
#         totalHours=totalHours,
#         disturbances=disturbances,
#         errorAlpha=errorAlpha,
#         capacityPenaltyWeight=
#             capacityPenaltyWeight,
#         qosPenaltyWeight=
#             qosPenaltyWeight
#     )
#
#     # ======================================================
#     # H4 Beam Search
#     # ======================================================
#
#     print()
#     print(
#         "##########################################################"
#     )
#
#     print(
#         "RUNNING ADAPTIVE HORIZON 4 - BEAM SEARCH"
#     )
#
#     print(
#         "##########################################################"
#     )
#
#     (
#         historyH4,
#         timeH4,
#         metadataH4
#     ) = run_horizon_N_beam(
#         system=systemH4,
#         deltaTime=deltaTime,
#         totalHours=totalHours,
#         disturbances=disturbances,
#         horizon=horizon,
#         beamWidth=beamWidth,
#         errorAlpha=errorAlpha,
#         capacityPenaltyWeight=
#             capacityPenaltyWeight,
#         qosPenaltyWeight=
#             qosPenaltyWeight,
#         discountFactor=
#             discountFactor
#     )
#
#     # ======================================================
#     # Summaries
#     # ======================================================
#
#     summaryH1 = (
#         summarize_history(
#             history=historyH1,
#             elapsedTime=timeH1,
#             metadata=metadataH1,
#             name=
#                 "HORIZON 1 - ADAPTIVE"
#         )
#     )
#
#     summaryH4 = (
#         summarize_history(
#             history=historyH4,
#             elapsedTime=timeH4,
#             metadata=metadataH4,
#             name=
#                 "HORIZON 4 - ADAPTIVE BEAM SEARCH"
#         )
#     )
#
#     print_summary(
#         summaryH1
#     )
#
#     print_summary(
#         summaryH4
#     )
#
#     print_comparison(
#         summaryH1,
#         summaryH4
#     )
#
#     compare_actions(
#         historyH1,
#         historyH4
#     )
#
#     # ======================================================
#     # Plots
#     # ======================================================
#
#     plot_actual_gsi(
#         historyH1,
#         historyH4
#     )
#
#     plot_predictions(
#         historyH1,
#         "Horizon 1"
#     )
#
#     plot_predictions(
#         historyH4,
#         "Horizon 4 - Beam Search"
#     )
#
#
# if __name__ == "__main__":
#     main()

def main():
    deltaTime = 3600
    totalHours = 3

    horizon = 4

    errorAlpha = 0.30
    capacityPenaltyWeight = 100
    qosPenaltyWeight = 50
    discountFactor = 1.0

    beamWidths = [1, 2, 5, 10, 20, 40]

    stepHours = (deltaTime / 3600)

    totalSteps = int(totalHours / stepHours)

    deviceTypeNames = ["SensorA", "SensorB", "SensorC", "camera", "ApA", "ApB", "ServA", "ServB"]

    disturbances = (generate_energy_disturbances_by_device_type(deviceTypeNames=deviceTypeNames, totalSteps=totalSteps,
                                                                maxVariation=0.10, persistence=0.80, seed=42))

    base_system = clone_system(baseSystem)

    print()
    print("==========================================================")
    print("BEAM WIDTH CALIBRATION")
    print("==========================================================")

    results = []

    for beamWidth in beamWidths:
        system = clone_system(base_system)

        print()
        print(f"Running beamWidth = {beamWidth}")

        history, elapsedTime, metadata = (
            run_horizon_N_beam(system=system, deltaTime=deltaTime, totalHours=totalHours, disturbances=disturbances,
                               horizon=horizon, beamWidth=beamWidth, errorAlpha=errorAlpha,
                               capacityPenaltyWeight=capacityPenaltyWeight, qosPenaltyWeight=qosPenaltyWeight,
                               discountFactor=discountFactor))

        summary = (summarize_history(history=history, elapsedTime=elapsedTime, metadata=metadata,
                                     name=f"Beam Width {beamWidth}"))

        actions = [row["moduleActions"] for row in history]

        results.append({"beamWidth": beamWidth,

                        "meanActualGSI": summary["meanActualGSI"],

                        "correctedMAE": summary["correctedMAE"],

                        "totalCandidates": summary["totalCandidates"],

                        "elapsedTime": summary["elapsedTime"],

                        "actions": actions})

    print()
    print("==========================================================")
    print("CALIBRATION RESULTS")
    print("==========================================================")

    print(f"{'B':<6}"
          f"{'Mean GSI':<14}"
          f"{'MAE':<14}"
          f"{'Candidates':<14}"
          f"{'Time(s)':<12}")

    print("-" * 60)

    for result in results:
        print(f"{result['beamWidth']:<6}"
              f"{result['meanActualGSI']:<14.6f}"
              f"{result['correctedMAE']:<14.6f}"
              f"{result['totalCandidates']:<14}"
              f"{result['elapsedTime']:<12.2f}")

    print()
    print("ACTION SEQUENCES")

    for result in results:

        print()
        print(f"Beam Width = "
              f"{result['beamWidth']}")

        for step, actions in enumerate(result["actions"]):
            print(f"  Hour {step}: "
                  f"{actions}")


if __name__ == "__main__":
    main()
