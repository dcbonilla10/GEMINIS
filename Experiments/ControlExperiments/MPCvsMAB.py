import time
import statistics

import matplotlib.pyplot as plt

from MPC.Disturbances import generate_energy_disturbances_by_device_type

from Experiments.setupLab import baseSystem as system

from MPC.system_utils import clone_system

from mab_simulation import train_mab

from MPC.control_actions import apply_module_actions

from MPC.mpc_controller import choose_best_action_horizon_1

from MPC.prediction_error import calculate_metric_errors, update_error_estimate

from MAB.mab_actions import get_valid_arm_keys, key_to_arm

# ==========================================================
# Configuration
# ==========================================================

DELTA_TIME = 3600

EVALUATION_HOURS = 851

EVALUATION_SEED = 42

# ==========================================================
# MAB training configuration
# ==========================================================

TRAINING_EPISODES = 500

TRAINING_HOURS_PER_EPISODE = 24

MAB_EPSILON = 0.10

MAB_ALPHA = 0.10

TRAINING_SEED = 1000

# ==========================================================
# MPC configuration
# ==========================================================

ERROR_ALPHA = 0.30

CAPACITY_PENALTY_WEIGHT = 100

QOS_PENALTY_WEIGHT = 50

# ==========================================================
# Device types affected by disturbance
# ==========================================================

DEVICE_TYPE_NAMES = ["SensorA", "SensorB", "SensorC", "camera", "ApA", "ApB", "ServA", "ServB"]

# ==========================================================
# Metrics corrected by the adaptive MPC prediction model
# ==========================================================

CORRECTABLE_METRICS = {"WCI", "NEC", "PUE", "GHG", "EW"}


# ==========================================================
# Utility:
# Calculate MPC prediction error
# ==========================================================

def calculate_current_errors(nominalPredictedRaw, observedRaw):
    predictedMetrics = {metric: nominalPredictedRaw[metric] for metric in CORRECTABLE_METRICS}

    observedMetrics = {metric: observedRaw[metric] for metric in CORRECTABLE_METRICS}

    return calculate_metric_errors(predictedMetrics=predictedMetrics, observedMetrics=observedMetrics)


# ==========================================================
# Evaluate MPC H1
#
# Local copy of the original evaluation function. The only
# substantive addition is that raw and normalized metrics are
# stored at every step for the reviewer analysis.
# ==========================================================

def evaluate_mpc_h1(system, disturbances, deltaTime, totalHours, errorAlpha=0.30, capacityPenaltyWeight=100,
        qosPenaltyWeight=50):
    history = []

    stepHours = (deltaTime / 3600)

    totalSteps = int(totalHours / stepHours)

    errorEstimate = {}

    startTime = (time.perf_counter())

    for step in range(totalSteps):
        hour = (step * stepHours)

        decision = (
            choose_best_action_horizon_1(system=system, deltaTime=deltaTime, hour=hour, errorEstimate=errorEstimate,
                capacityPenaltyWeight=capacityPenaltyWeight, qosPenaltyWeight=qosPenaltyWeight))

        moduleActions = (decision["bestModuleActions"])

        bestResult = (decision["bestResult"])

        nominalPredictedGSI = (bestResult["nominalGSI"])

        correctedPredictedGSI = (bestResult["correctedGSI"])

        nominalPredictedRaw = (bestResult["rawPrediction"])

        apply_module_actions(system=system, moduleActions=moduleActions)

        energyMultipliers = (disturbances[step])

        (state, actualGSI) = (
            system.stepWithEnergyDisturbance(deltaTime=deltaTime, energyMultipliers=energyMultipliers))

        observedRaw = (system.calculateRawState(deltaTime=deltaTime, energyMultipliers=energyMultipliers))

        currentErrors = (calculate_current_errors(nominalPredictedRaw=nominalPredictedRaw, observedRaw=observedRaw))

        errorEstimate = (
            update_error_estimate(previousEstimate=errorEstimate, currentErrors=currentErrors, alpha=errorAlpha))

        history.append({"step": step,

            "hour": hour,

            "actions": moduleActions.copy(),

            "nominalPredictedGSI": nominalPredictedGSI,

            "correctedPredictedGSI": correctedPredictedGSI,

            "actualGSI": actualGSI,

            # ------------------------------------------
            # Added for reviewer analysis
            # ------------------------------------------
            "rawState": observedRaw.copy(),

            "normalizedState": state.copy(),

            "icuStor": system.ICUSto(),

            "usedStorage": system.usedStorage,

            "capacityPenalty": bestResult["capacityPenalty"],

            "qosPenalty": bestResult["qosPenalty"],

            "errorEstimate": errorEstimate.copy(),

            "energyMultipliers": energyMultipliers.copy()})

        print(hour)

    elapsedTime = (time.perf_counter() - startTime)

    return (history, elapsedTime)


# ==========================================================
# Evaluate trained MAB
#
# Local copy of the original evaluation function. The only
# substantive addition is that raw and normalized metrics are
# stored at every step for the reviewer analysis.
# ==========================================================

def evaluate_trained_mab(system, bandit, disturbances, deltaTime, totalHours):
    history = []

    stepHours = (deltaTime / 3600)

    totalSteps = int(totalHours / stepHours)

    startTime = (time.perf_counter())

    for step in range(totalSteps):

        hour = (step * stepHours)

        validArmKeys = (get_valid_arm_keys(system=system, hour=hour, deltaTime=deltaTime))

        if not validArmKeys:
            raise ValueError(f"No valid MAB arms "
                             f"at hour {hour}")

        (selectedArmKey, estimatedReward) = (bandit.get_best_arm(validArmKeys))

        selectedArm = (key_to_arm(selectedArmKey))

        apply_module_actions(system=system, moduleActions=selectedArm)

        energyMultipliers = (disturbances[step])

        (state, actualGSI) = (
            system.stepWithEnergyDisturbance(deltaTime=deltaTime, energyMultipliers=energyMultipliers))

        observedRaw = (system.calculateRawState(deltaTime=deltaTime, energyMultipliers=energyMultipliers))

        history.append({"step": step,

            "hour": hour,

            "actions": selectedArm.copy(),

            "estimatedReward": estimatedReward,

            "actualGSI": actualGSI,

            # ------------------------------------------
            # Added for reviewer analysis
            # ------------------------------------------
            "rawState": observedRaw.copy(),

            "normalizedState": state.copy(),

            "icuStor": system.ICUSto(),

            "usedStorage": system.usedStorage,

            "energyMultipliers": energyMultipliers.copy()})

    elapsedTime = (time.perf_counter() - startTime)

    return (history, elapsedTime)


# ==========================================================
# Plot 1:
# GSI through time
# ==========================================================

def plot_gsi_over_time(historyMPC, historyMAB):
    hours = [row["hour"] for row in historyMPC]

    gsiMPC = [row["actualGSI"] for row in historyMPC]

    gsiMAB = [row["actualGSI"] for row in historyMAB]

    plt.figure(figsize=(7, 3))

    plt.plot(hours, gsiMPC, label="MPC H1", linewidth=1.4)

    plt.plot(hours, gsiMAB, label="MAB", linewidth=1.4)

    plt.xlabel("Simulation Time (hours)")

    plt.ylabel("GSI")

    # plt.title(
    #     "GSI Evolution: MPC H1 vs MAB"
    # )

    plt.grid(True, alpha=0.30)

    plt.legend()

    plt.tight_layout()

    plt.savefig("MPC_MAB_GSI_851h.png", dpi=300, bbox_inches="tight")

    plt.show()


# ==========================================================
# Plot 2:
# GSI boxplot
# ==========================================================

def plot_gsi_boxplot(historyMPC, historyMAB):
    gsiMPC = [row["actualGSI"] for row in historyMPC]

    gsiMAB = [row["actualGSI"] for row in historyMAB]

    data = [gsiMPC, gsiMAB]

    plt.figure(figsize=(7, 3))

    box = plt.boxplot(data, tick_labels=["MPC H1", "MAB"],

        # ----------------------------------------------
        # Whiskers represent true minimum and maximum
        # ----------------------------------------------

        whis=(0, 100),

        # ----------------------------------------------
        # Show mean explicitly
        # ----------------------------------------------

        showmeans=True,

        meanprops={"marker": "o", "markerfacecolor": "white", "markeredgecolor": "black", "markersize": 7})

    plt.ylabel("GSI")

    # plt.title(
    #     "GSI Distribution: MPC H1 vs MAB"
    # )

    plt.grid(True, axis="y", alpha=0.30)

    # ======================================================
    # Add mean values as text
    # ======================================================

    meanMPC = (statistics.mean(gsiMPC))

    meanMAB = (statistics.mean(gsiMAB))

    plt.text(1.08, meanMPC, f"Mean = {meanMPC:.4f}", verticalalignment="center")

    plt.text(2.08, meanMAB, f"Mean = {meanMAB:.4f}", verticalalignment="center")

    plt.tight_layout()

    plt.savefig("MPC_MAB_GSI_Boxplot_851h.png", dpi=300, bbox_inches="tight")

    plt.show()


# ==========================================================
# Numerical summary
# ==========================================================

def print_gsi_summary(historyMPC, historyMAB, timeMPC, timeMAB):
    gsiMPC = [row["actualGSI"] for row in historyMPC]

    gsiMAB = [row["actualGSI"] for row in historyMAB]

    minMPC = min(gsiMPC)

    meanMPC = (statistics.mean(gsiMPC))

    maxMPC = max(gsiMPC)

    minMAB = min(gsiMAB)

    meanMAB = (statistics.mean(gsiMAB))

    maxMAB = max(gsiMAB)

    medianMPC = statistics.median(gsiMPC)
    medianMAB = statistics.median(gsiMAB)

    print()
    print("==========================================================")

    print("851-HOUR GSI COMPARISON")

    print("==========================================================")

    print()

    print(f"{'Controller':<15}"
          f"{'Minimum':>15}"
          f"{'Mean':>15}"
          f"{'Maximum':>15}")

    print("-" * 60)

    print(f"{'MPC H1':<15}"
          f"{minMPC:>15.6f}"
          f"{meanMPC:>15.6f}"
          f"{maxMPC:>15.6f}"
          f"{medianMPC:.6f}"

    )

    print(f"{'MAB':<15}"
          f"{minMAB:>15.6f}"
          f"{meanMAB:>15.6f}"
          f"{maxMAB:>15.6f}"
          f"{medianMAB:.6f}")

    print()

    print("----------------------------------------------------------")

    meanDifference = (meanMPC - meanMAB)

    print(f"Mean GSI difference "
          f"(MPC - MAB): "
          f"{meanDifference:+.6f}")

    if meanMAB != 0:
        relativeDifference = (meanDifference / meanMAB) * 100

        print(f"Relative difference: "
              f"{relativeDifference:+.4f}%")

    print()

    print(f"MPC execution time: "
          f"{timeMPC:.2f} s")

    print(f"MAB execution time: "
          f"{timeMAB:.4f} s")

    print()

    print(f"MPC final ICUStor: "
          f"{historyMPC[-1]['icuStor']:.6f}")

    print(f"MAB final ICUStor: "
          f"{historyMAB[-1]['icuStor']:.6f}")


# ==========================================================
# Reviewer analysis:
# Raw sustainability and resource metric breakdown
# ==========================================================

def print_metric_breakdown(historyMPC, historyMAB):
    metrics = ["WCI", "NEC", "PUE", "GHG", "EW", "ICU_cpu", "ICU_mem", "ICU_stor", "ICU_net"]

    print()
    print("==========================================================================")
    print("851-HOUR RAW SUSTAINABILITY AND RESOURCE METRIC BREAKDOWN")
    print("==========================================================================")
    print()

    print(f"{'Metric':<12}"
          f"{'MPC Mean':>15}"
          f"{'MAB Mean':>15}"
          f"{'MPC-MAB':>15}"
          f"{'Rel. Diff.':>15}")

    print("-" * 72)

    for metric in metrics:

        valuesMPC = [row["rawState"][metric] for row in historyMPC]

        valuesMAB = [row["rawState"][metric] for row in historyMAB]

        meanMPC = (statistics.mean(valuesMPC))

        meanMAB = (statistics.mean(valuesMAB))

        difference = (meanMPC - meanMAB)

        if meanMAB != 0:

            relativeDifference = (difference / meanMAB) * 100

            relativeText = (f"{relativeDifference:+.3f}%")

        else:

            relativeText = "N/A"

        print(f"{metric:<12}"
              f"{meanMPC:>15.6f}"
              f"{meanMAB:>15.6f}"
              f"{difference:>+15.6f}"
              f"{relativeText:>15}")


# ==========================================================
# Reviewer analysis:
# Normalized GSI component breakdown
# ==========================================================

def print_normalized_metric_breakdown(historyMPC, historyMAB):
    metrics = ["WCI", "NEC", "PUE", "GHG", "EW", "EDE", "ICU_cpu", "ICU_mem", "ICU_stor", "ICU_net"]

    print()
    print("===============================================================")
    print("851-HOUR NORMALIZED GSI COMPONENT BREAKDOWN")
    print("===============================================================")
    print()

    print(f"{'Metric':<12}"
          f"{'MPC Mean':>15}"
          f"{'MAB Mean':>15}"
          f"{'MPC-MAB':>15}")

    print("-" * 57)

    for metric in metrics:
        valuesMPC = [row["normalizedState"][metric] for row in historyMPC]

        valuesMAB = [row["normalizedState"][metric] for row in historyMAB]

        meanMPC = (statistics.mean(valuesMPC))

        meanMAB = (statistics.mean(valuesMAB))

        difference = (meanMPC - meanMAB)

        print(f"{metric:<12}"
              f"{meanMPC:>15.6f}"
              f"{meanMAB:>15.6f}"
              f"{difference:>+15.6f}")


# ==========================================================
# Reviewer analysis:
# Environmental totals over the complete 851-hour run
# ==========================================================

def print_environmental_totals(historyMPC, historyMAB):
    metrics = ["WCI", "NEC", "GHG"]

    print()
    print("==========================================================")
    print("851-HOUR ENVIRONMENTAL TOTALS")
    print("==========================================================")

    for metric in metrics:

        totalMPC = sum(row["rawState"][metric] for row in historyMPC)

        totalMAB = sum(row["rawState"][metric] for row in historyMAB)

        difference = (totalMPC - totalMAB)

        print()
        print(f"Total {metric} MPC: "
              f"{totalMPC:.6f}")

        print(f"Total {metric} MAB: "
              f"{totalMAB:.6f}")

        print(f"{metric} difference "
              f"(MPC - MAB): "
              f"{difference:+.6f}")

        if totalMAB != 0:
            relativeDifference = (difference / totalMAB) * 100

            print(f"{metric} relative difference: "
                  f"{relativeDifference:+.3f}%")


# ==========================================================
# Reviewer analysis:
# Capacity diagnostics
#
# This is useful for reviewer comment 2 and costs essentially
# nothing to obtain from the same 851-hour execution.
# ==========================================================

def print_capacity_diagnostics(historyMPC, historyMAB):
    metrics = ["ICU_cpu", "ICU_mem", "ICU_stor", "ICU_net"]

    print()
    print("========================================================================")
    print("CAPACITY DIAGNOSTICS")
    print("========================================================================")
    print()

    print(f"{'Metric':<12}"
          f"{'MPC Max':>15}"
          f"{'MAB Max':>15}"
          f"{'MPC Viol.':>15}"
          f"{'MAB Viol.':>15}")

    print("-" * 72)

    for metric in metrics:
        valuesMPC = [row["rawState"][metric] for row in historyMPC]

        valuesMAB = [row["rawState"][metric] for row in historyMAB]

        violationsMPC = sum(1 for value in valuesMPC if value > 1)

        violationsMAB = sum(1 for value in valuesMAB if value > 1)

        print(f"{metric:<12}"
              f"{max(valuesMPC):>15.6f}"
              f"{max(valuesMAB):>15.6f}"
              f"{violationsMPC:>15}"
              f"{violationsMAB:>15}")


# ==========================================================
# Main
# ==========================================================

def main():
    print()
    print("##########################################################")

    print("851-HOUR MPC H1 vs MAB EXPERIMENT")

    print("##########################################################")

    # ======================================================
    # 1. Train MAB
    # ======================================================

    print()
    print("==========================================================")

    print("TRAINING MAB")

    print("==========================================================")

    (bandit, trainingHistory, trainingTime) = (train_mab(deltaTime=DELTA_TIME,

        episodes=TRAINING_EPISODES,

        hoursPerEpisode=TRAINING_HOURS_PER_EPISODE,

        epsilon=MAB_EPSILON,

        alpha=MAB_ALPHA,

        baseSeed=TRAINING_SEED))

    print()

    print(f"MAB training completed.")

    print(f"Training interactions: "
          f"{len(trainingHistory)}")

    print(f"Training time: "
          f"{trainingTime:.2f} s")

    # ======================================================
    # 2. Generate ONE common 851-hour disturbance sequence
    # ======================================================

    totalSteps = int(EVALUATION_HOURS / (DELTA_TIME / 3600))

    print()

    print("==========================================================")

    print("GENERATING COMMON DISTURBANCES")

    print("==========================================================")

    print(f"Evaluation hours: "
          f"{EVALUATION_HOURS}")

    print(f"Evaluation steps: "
          f"{totalSteps}")

    evaluationDisturbances = (generate_energy_disturbances_by_device_type(deviceTypeNames=DEVICE_TYPE_NAMES,

        totalSteps=totalSteps,

        maxVariation=0.10,

        persistence=0.80,

        seed=EVALUATION_SEED))

    # ======================================================
    # 3. Create identical evaluation systems
    # ======================================================

    baseSystem = (clone_system(system))

    systemMPC = (clone_system(baseSystem))

    systemMAB = (clone_system(baseSystem))

    print()

    print(f"Initial storage: "
          f"{baseSystem.usedStorage:.2f}")

    print(f"Initial ICUStor: "
          f"{baseSystem.ICUSto():.6f}")

    # ======================================================
    # 4. Evaluate MPC H1
    # ======================================================

    print()
    print("==========================================================")

    print("RUNNING MPC H1 - 851 HOURS")

    print("==========================================================")

    (historyMPC, timeMPC) = (evaluate_mpc_h1(system=systemMPC,

        disturbances=evaluationDisturbances,

        deltaTime=DELTA_TIME,

        totalHours=EVALUATION_HOURS,

        errorAlpha=ERROR_ALPHA,

        capacityPenaltyWeight=CAPACITY_PENALTY_WEIGHT,

        qosPenaltyWeight=QOS_PENALTY_WEIGHT))

    print(f"MPC completed in "
          f"{timeMPC:.2f} s")

    # ======================================================
    # 5. Evaluate frozen MAB
    # ======================================================

    print()
    print("==========================================================")

    print("RUNNING TRAINED MAB - 851 HOURS")

    print("==========================================================")

    (historyMAB, timeMAB) = (evaluate_trained_mab(system=systemMAB,

        bandit=bandit,

        disturbances=evaluationDisturbances,

        deltaTime=DELTA_TIME,

        totalHours=EVALUATION_HOURS))

    print(f"MAB completed in "
          f"{timeMAB:.4f} s")

    # ======================================================
    # 6. Numerical summary
    # ======================================================

    print_gsi_summary(historyMPC=historyMPC,

        historyMAB=historyMAB,

        timeMPC=timeMPC,

        timeMAB=timeMAB)

    # ======================================================
    # 7. Reviewer analysis: raw metric breakdown
    # ======================================================

    print_metric_breakdown(historyMPC=historyMPC,

        historyMAB=historyMAB)

    # ======================================================
    # 8. Reviewer analysis: normalized GSI components
    # ======================================================

    print_normalized_metric_breakdown(historyMPC=historyMPC,

        historyMAB=historyMAB)

    # ======================================================
    # 9. Reviewer analysis: environmental totals
    # ======================================================

    print_environmental_totals(historyMPC=historyMPC,

        historyMAB=historyMAB)

    # ======================================================
    # 10. Capacity diagnostics
    # ======================================================

    print_capacity_diagnostics(historyMPC=historyMPC,

        historyMAB=historyMAB)

    # ======================================================
    # 11. Plot GSI over time
    # ======================================================

    plot_gsi_over_time(historyMPC=historyMPC,

        historyMAB=historyMAB)

    # ======================================================
    # 12. GSI boxplot
    # ======================================================

    plot_gsi_boxplot(historyMPC=historyMPC,

        historyMAB=historyMAB)


if __name__ == "__main__":
    main()
