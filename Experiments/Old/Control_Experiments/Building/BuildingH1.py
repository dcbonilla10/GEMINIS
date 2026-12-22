import time
import statistics
import matplotlib.pyplot as plt

from Experiments.setupBuilding import system
from MPC.Disturbances import generate_energy_disturbances_by_device_type

from MPC.mpc_controller import choose_best_action_horizon_1_spatial_beam
from MPC.control_actions import apply_module_actions
from MPC.system_utils import clone_system


# ==========================================================
# Experiment configuration
# ==========================================================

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

DELTA_TIME = 3600
TOTAL_HOURS = 851

BEAM_WIDTH = 10

CAPACITY_PENALTY_WEIGHT = 100
QOS_PENALTY_WEIGHT = 50

ERROR_ALPHA = 0.30

DISTURBANCE_VARIATION = 0.10
DISTURBANCE_SEED = 42

CORRECTABLE_METRICS = {
    "WCI",
    "NEC",
    "PUE",
    "GHG",
    "EW"
}

NORMALIZED_METRICS = [
    "WCI",
    "NEC",
    "PUE",
    "GHG",
    "EW",
    "EDE",
    "ICU_cpu",
    "ICU_mem",
    "ICU_stor",
    "ICU_net"
]


# ==========================================================
# Prediction error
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
# Capacity ratios
# ==========================================================

def get_capacity_ratios(system):

    cpuPC = system.CpuPC()
    memPC = system.MemPC()
    storPC = system.StoPC()

    cpuICU = system.CpuUC() / cpuPC if cpuPC > 0 else 0
    memICU = system.MemUC() / memPC if memPC > 0 else 0
    storICU = system.usedStorage / storPC if storPC > 0 else 0

    try:
        netICU = system.ICUNet()
    except Exception:
        netICU = float("inf")

    return {
        "ICU_cpu": cpuICU,
        "ICU_mem": memICU,
        "ICU_stor": storICU,
        "ICU_net": netICU
    }


# ==========================================================
# Simulation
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
    print("BUILDING - 851 HOUR SPATIAL BEAM MPC")
    print("==========================================================")
    print(f"Simulation hours:       {TOTAL_HOURS}")
    print(f"Delta time:             {DELTA_TIME} s")
    print(f"Beam width:             {BEAM_WIDTH}")
    print(f"Error alpha:            {ERROR_ALPHA}")
    print(f"Disturbance seed:       {DISTURBANCE_SEED}")
    print(f"Initial storage:        {initialUsedStorage:.2f}")
    print(f"Initial ICU storage:    {initialICUStor:.6f}")
    print("==========================================================")

    simulationStart = time.perf_counter()

    for step in range(totalSteps):

        hour = step * stepHours
        print(f"{step} / {totalSteps}")
        # ==================================================
        # 1. MPC optimization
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
        # 2. Apply selected actions
        # ==================================================

        apply_module_actions(
            system=testSystem,
            moduleActions=moduleActions
        )

        # ==================================================
        # 3. Advance real system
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
        # 4. Update prediction error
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
        # 5. Capacity
        # ==================================================

        capacityRatios = get_capacity_ratios(testSystem)

        # ==================================================
        # 6. Save history
        # ==================================================

        history.append({
            "hour": hour,

            "actualGSI": actualGSI,
            "nominalGSI": nominalGSI,
            "correctedGSI": correctedGSI,

            "nominalError": actualGSI - nominalGSI,
            "correctedError": actualGSI - correctedGSI,

            "normalizedState": actualState.copy(),

            "moduleActions": moduleActions.copy(),

            "ICU_cpu": capacityRatios["ICU_cpu"],
            "ICU_mem": capacityRatios["ICU_mem"],
            "ICU_stor": capacityRatios["ICU_stor"],
            "ICU_net": capacityRatios["ICU_net"],

            "usedStorage": testSystem.usedStorage,

            "cost": bestResult["cost"],
            "capacityPenalty": bestResult["capacityPenalty"],
            "qosPenalty": bestResult["qosPenalty"],

            "evaluatedCandidates": decision["evaluatedCombinations"],
            "prunedCandidates": decision["prunedCombinations"],

            "decisionTime": decisionTime
        })

        # ==================================================
        # Progress
        # ==================================================

        if step % 10 == 0 or step == totalSteps - 1:

            print(
                f"Hour {hour:6.0f} | "
                f"GSI={actualGSI:.6f} | "
                f"CPU={capacityRatios['ICU_cpu']:.3f} | "
                f"MEM={capacityRatios['ICU_mem']:.3f} | "
                f"NET={capacityRatios['ICU_net']:.3f} | "
                f"STOR={capacityRatios['ICU_stor']:.3f} | "
                f"Candidates={decision['evaluatedCombinations']} | "
                f"Time={decisionTime:.2f}s"
            )

    elapsedTime = time.perf_counter() - simulationStart

    return (
        history,
        elapsedTime,
        initialUsedStorage,
        initialICUStor
    )


# ==========================================================
# Summary
# ==========================================================

def print_summary(
    history,
    elapsedTime,
    initialUsedStorage,
    initialICUStor
):

    actualGSIs = [
        row["actualGSI"]
        for row in history
    ]

    nominalErrors = [
        abs(row["nominalError"])
        for row in history
    ]

    correctedErrors = [
        abs(row["correctedError"])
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
    print("BUILDING - 851 HOUR SPATIAL BEAM MPC SUMMARY")
    print("==========================================================")

    print()
    print("---------------- GSI ----------------")
    print(f"Mean GSI:               {statistics.mean(actualGSIs):.6f}")
    print(f"Median GSI:             {statistics.median(actualGSIs):.6f}")
    print(f"Minimum GSI:            {min(actualGSIs):.6f}")
    print(f"Maximum GSI:            {max(actualGSIs):.6f}")
    print(f"GSI std:                {statistics.pstdev(actualGSIs):.6f}")

    print()
    print("--------- PREDICTION QUALITY ---------")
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
    print(f"Initial storage:        {initialUsedStorage:.2f}")
    print(f"Final storage:          {history[-1]['usedStorage']:.2f}")

    print()
    print("---------------- SEARCH ----------------")
    print(f"Beam width:             {BEAM_WIDTH}")
    print(f"Total evaluated:        {totalEvaluated}")
    print(f"Total pruned:           {totalPruned}")
    print(f"Mean candidates/hour:   {totalEvaluated / len(history):.2f}")

    print()
    print("-------------- COMPUTATION --------------")
    print(f"Mean decision time:     {statistics.mean(decisionTimes):.4f} s")
    print(f"Max decision time:      {max(decisionTimes):.4f} s")
    print(f"Total execution time:   {elapsedTime:.2f} s")
    print(f"Total execution time:   {elapsedTime / 60:.2f} min")

    print()
    print("-------------- CONSTRAINTS --------------")
    print(f"QoS violations:         {qosViolations}")
    print(f"Capacity violations:    {capacityViolations}")

    print()
    print("==========================================================")


# ==========================================================
# Plot 1 - GSI Boxplot
# ==========================================================

def plot_gsi_boxplot(history):

    gsiValues = [
        row["actualGSI"]
        for row in history
    ]

    plt.figure(figsize=(7, 6))

    plt.boxplot(
        gsiValues,
        tick_labels=["Spatial Beam MPC"],
        showmeans=True
    )

    plt.ylabel("GSI")
    plt.title("Building - GSI Distribution")
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        "Building_851h_GSI_Boxplot.png",
        dpi=300,
        bbox_inches="tight"
    )


# ==========================================================
# Plot 2 - Actual GSI over time
# ==========================================================

def plot_gsi_time_series(history):

    hours = [
        row["hour"]
        for row in history
    ]

    gsiValues = [
        row["actualGSI"]
        for row in history
    ]

    plt.figure(figsize=(14, 6))

    plt.plot(
        hours,
        gsiValues,
        linewidth=1.2,
        label="Actual GSI"
    )

    plt.xlabel("Simulation hour")
    plt.ylabel("GSI")
    plt.title("Building - GSI Evolution over Time")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        "Building_851h_GSI_TimeSeries.png",
        dpi=300,
        bbox_inches="tight"
    )


# ==========================================================
# Plot 3 - Normalized metrics over time
# ==========================================================

def plot_normalized_metrics(history):

    hours = [
        row["hour"]
        for row in history
    ]

    plt.figure(figsize=(16, 9))

    for metric in NORMALIZED_METRICS:

        values = [
            row["normalizedState"][metric]
            for row in history
        ]

        plt.plot(
            hours,
            values,
            linewidth=1.1,
            label=metric
        )

    plt.xlabel("Simulation hour")
    plt.ylabel("Normalized value")
    plt.title("Building - Evolution of Normalized GEMINIS Metrics")
    plt.ylim(0, 1.05)
    plt.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.12),
        ncol=5
    )
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        "Building_851h_Normalized_Metrics.png",
        dpi=300,
        bbox_inches="tight"
    )


# ==========================================================
# Plot 4 - Nominal vs corrected vs actual GSI
# ==========================================================

def plot_gsi_comparison(history):

    hours = [
        row["hour"]
        for row in history
    ]

    actualGSI = [
        row["actualGSI"]
        for row in history
    ]

    nominalGSI = [
        row["nominalGSI"]
        for row in history
    ]

    correctedGSI = [
        row["correctedGSI"]
        for row in history
    ]

    plt.figure(figsize=(14, 7))

    plt.plot(
        hours,
        nominalGSI,
        linewidth=1.0,
        label="Nominal predicted GSI"
    )

    plt.plot(
        hours,
        correctedGSI,
        linewidth=1.0,
        label="Corrected predicted GSI"
    )

    plt.plot(
        hours,
        actualGSI,
        linewidth=1.3,
        label="Actual GSI"
    )

    plt.xlabel("Simulation hour")
    plt.ylabel("GSI")
    plt.title(
        "Building - Nominal, Corrected and Actual GSI Evolution"
    )

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        "Building_851h_GSI_Prediction_Comparison.png",
        dpi=300,
        bbox_inches="tight"
    )


# ==========================================================
# Main
# ==========================================================

def main():

    history, elapsedTime, initialStorage, initialICUStor = (
        run_simulation()
    )

    # print_summary(
    #     history=history,
    #     elapsedTime=elapsedTime,
    #     initialUsedStorage=initialStorage,
    #     initialICUStor=initialICUStor
    # )

    # print()
    # print("Generating plots...")

    # plot_gsi_boxplot(history)
    # plot_gsi_time_series(history)
    # plot_normalized_metrics(history)
    # plot_gsi_comparison(history)

    # print()
    # print("Plots saved:")
    # print("  Building_851h_GSI_Boxplot.png")
    # print("  Building_851h_GSI_TimeSeries.png")
    # print("  Building_851h_Normalized_Metrics.png")
    # print("  Building_851h_GSI_Prediction_Comparison.png")

    # Show all generated figures
    # plt.show()
    correctedGSI = [
        row["actualGSI"]
        for row in history
    ]

    return correctedGSI

if __name__ == "__main__":
    main()