import copy
import time
import statistics

from MPC.Disturbances import generate_energy_disturbances_by_device_type
from Experiments.setupLab import baseSystem as bs

from MPC.mpc_controller import (
    choose_best_action_horizon_1,
    choose_best_action_horizon_1_spatial_beam
)

from MPC.control_actions import apply_module_actions
from MPC.system_utils import clone_system, direct_icu_ratios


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
# Generic controller simulation
# ==========================================================

def run_controller(
    name,
    system,
    disturbances,
    controller,
    beamWidth=None
):

    history = []

    errorEstimate = {}

    stepHours = DELTA_TIME / 3600
    totalSteps = int(TOTAL_HOURS / stepHours)

    initialUsedStorage = system.usedStorage
    initialICUStor = system.ICUSto()

    startTime = time.perf_counter()

    for step in range(totalSteps):

        hour = step * stepHours

        # ==================================================
        # 1. MPC optimization
        # ==================================================

        decisionStart = time.perf_counter()

        if beamWidth is None:

            decision = controller(
                system=system,
                deltaTime=DELTA_TIME,
                hour=hour,
                errorEstimate=errorEstimate,
                capacityPenaltyWeight=CAPACITY_PENALTY_WEIGHT,
                qosPenaltyWeight=QOS_PENALTY_WEIGHT
            )

        else:

            decision = controller(
                system=system,
                deltaTime=DELTA_TIME,
                hour=hour,
                errorEstimate=errorEstimate,
                beamWidth=beamWidth,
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
        # 2. Apply action to REAL system
        # ==================================================

        apply_module_actions(
            system=system,
            moduleActions=moduleActions
        )

        # ==================================================
        # 3. Advance REAL system with SAME disturbance
        # ==================================================

        energyMultipliers = disturbances[step]

        actualState, actualGSI = system.stepWithEnergyDisturbance(
            deltaTime=DELTA_TIME,
            energyMultipliers=energyMultipliers
        )

        actualRaw = system.calculateRawState(
            deltaTime=DELTA_TIME,
            energyMultipliers=energyMultipliers
        )

        # ==================================================
        # 4. Adaptive model-error correction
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
        # 5. Capacity state
        # ==================================================

        icus = direct_icu_ratios(system)

        # ==================================================
        # 6. Candidate counters
        # ==================================================

        evaluatedCandidates = decision["evaluatedCombinations"]

        if "prunedCombinations" in decision:
            prunedCandidates = decision["prunedCombinations"]
        else:
            prunedCandidates = 0

        # ==================================================
        # 7. Save history
        # ==================================================

        history.append({
            "hour": hour,

            "actualGSI": actualGSI,
            "nominalGSI": nominalGSI,
            "correctedGSI": correctedGSI,

            "moduleActions": moduleActions.copy(),

            "cost": bestResult["cost"],

            "ICU_cpu": icus["ICU_cpu"],
            "ICU_mem": icus["ICU_mem"],
            "ICU_net": icus["ICU_net"],
            "ICU_stor": icus["ICU_stor"],

            "capacityPenalty": bestResult["capacityPenalty"],
            "qosPenalty": bestResult["qosPenalty"],

            "evaluatedCandidates": evaluatedCandidates,
            "prunedCandidates": prunedCandidates,

            "decisionTime": decisionTime,

            "nominalError": actualGSI - nominalGSI,
            "correctedError": actualGSI - correctedGSI
        })

        # Print only occasionally to avoid huge output
        if step % 50 == 0 or step == totalSteps - 1:

            print(
                f"[{name}] "
                f"Hour {hour:.0f} | "
                f"GSI={actualGSI:.6f} | "
                f"Candidates={evaluatedCandidates} | "
                f"Time={decisionTime:.3f}s"
            )

    elapsedTime = time.perf_counter() - startTime

    metadata = {
        "initialUsedStorage": initialUsedStorage,
        "initialICUStor": initialICUStor
    }

    return history, elapsedTime, metadata


# ==========================================================
# Controller summary
# ==========================================================

def summarize_controller(name, history, elapsedTime):

    actualGSIs = [row["actualGSI"] for row in history]
    costs = [row["cost"] for row in history]

    nominalErrors = [
        abs(row["nominalError"])
        for row in history
    ]

    correctedErrors = [
        abs(row["correctedError"])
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

    return {
        "name": name,

        "meanGSI": statistics.mean(actualGSIs),
        "medianGSI": statistics.median(actualGSIs),
        "minGSI": min(actualGSIs),
        "maxGSI": max(actualGSIs),
        "stdGSI": statistics.pstdev(actualGSIs),

        "meanCost": statistics.mean(costs),

        "nominalMAE": statistics.mean(nominalErrors),
        "correctedMAE": statistics.mean(correctedErrors),

        "totalEvaluated": totalEvaluated,
        "totalPruned": totalPruned,

        "meanCandidates": statistics.mean(
            row["evaluatedCandidates"]
            for row in history
        ),

        "meanDecisionTime": statistics.mean(
            row["decisionTime"]
            for row in history
        ),

        "maxDecisionTime": max(
            row["decisionTime"]
            for row in history
        ),

        "elapsedTime": elapsedTime,

        "qosViolations": qosViolations,
        "capacityViolations": capacityViolations,

        "finalICUStor": history[-1]["ICU_stor"]
    }


# ==========================================================
# Print individual summary
# ==========================================================

def print_controller_summary(summary):

    print()
    print("==========================================================")
    print(summary["name"])
    print("==========================================================")

    print()
    print("---------------- GSI ----------------")
    print(f"Mean GSI:               {summary['meanGSI']:.6f}")
    print(f"Median GSI:             {summary['medianGSI']:.6f}")
    print(f"Minimum GSI:            {summary['minGSI']:.6f}")
    print(f"Maximum GSI:            {summary['maxGSI']:.6f}")
    print(f"GSI std:                {summary['stdGSI']:.6f}")
    print(f"Mean cost:              {summary['meanCost']:.6f}")

    print()
    print("--------- PREDICTION QUALITY ---------")
    print(f"Nominal MAE:            {summary['nominalMAE']:.8f}")
    print(f"Corrected MAE:          {summary['correctedMAE']:.8f}")

    print()
    print("------------- SEARCH -------------")
    print(f"Total evaluated:        {summary['totalEvaluated']}")
    print(f"Total pruned:           {summary['totalPruned']}")
    print(f"Mean candidates/hour:   {summary['meanCandidates']:.2f}")

    print()
    print("----------- COMPUTATION -----------")
    print(f"Mean decision time:     {summary['meanDecisionTime']:.4f} s")
    print(f"Max decision time:      {summary['maxDecisionTime']:.4f} s")
    print(f"Total time:             {summary['elapsedTime']:.2f} s")
    print(f"Total time:             {summary['elapsedTime'] / 60:.2f} min")

    print()
    print("----------- CONSTRAINTS -----------")
    print(f"QoS violations:         {summary['qosViolations']}")
    print(f"Capacity violations:    {summary['capacityViolations']}")
    print(f"Final ICUStor:          {summary['finalICUStor']:.6f}")


# ==========================================================
# Compare controllers
# ==========================================================

def compare_controllers(
    exhaustiveHistory,
    beamHistory,
    exhaustiveSummary,
    beamSummary
):

    totalSteps = len(exhaustiveHistory)

    identicalActions = 0
    differentModuleActions = 0

    gsiDifferences = []
    costDifferences = []

    for exhaustiveRow, beamRow in zip(
        exhaustiveHistory,
        beamHistory
    ):

        exhaustiveActions = exhaustiveRow["moduleActions"]
        beamActions = beamRow["moduleActions"]

        if exhaustiveActions == beamActions:
            identicalActions += 1

        for moduleId in exhaustiveActions:

            if (
                exhaustiveActions[moduleId]
                != beamActions[moduleId]
            ):
                differentModuleActions += 1

        gsiDifferences.append(
            beamRow["actualGSI"]
            - exhaustiveRow["actualGSI"]
        )

        costDifferences.append(
            beamRow["cost"]
            - exhaustiveRow["cost"]
        )

    actionAgreement = (
        identicalActions / totalSteps
    ) * 100

    meanGSIDifference = statistics.mean(
        gsiDifferences
    )

    meanAbsoluteGSIDifference = statistics.mean(
        abs(value)
        for value in gsiDifferences
    )

    maxAbsoluteGSIDifference = max(
        abs(value)
        for value in gsiDifferences
    )

    meanCostDifference = statistics.mean(
        costDifferences
    )

    if exhaustiveSummary["meanGSI"] != 0:
        relativeGSIDifference = (
            (
                beamSummary["meanGSI"]
                - exhaustiveSummary["meanGSI"]
            )
            / exhaustiveSummary["meanGSI"]
        ) * 100
    else:
        relativeGSIDifference = 0

    if beamSummary["elapsedTime"] > 0:
        speedup = (
            exhaustiveSummary["elapsedTime"]
            / beamSummary["elapsedTime"]
        )
    else:
        speedup = float("inf")

    candidateReduction = (
        1
        - (
            beamSummary["totalEvaluated"]
            / exhaustiveSummary["totalEvaluated"]
        )
    ) * 100

    print()
    print()
    print("==========================================================")
    print("EXHAUSTIVE H1 vs SPATIAL BEAM H1")
    print("==========================================================")

    print()
    print("---------------- GSI ----------------")
    print(
        f"Exhaustive mean GSI:    "
        f"{exhaustiveSummary['meanGSI']:.6f}"
    )

    print(
        f"Spatial Beam mean GSI:  "
        f"{beamSummary['meanGSI']:.6f}"
    )

    print(
        f"Mean difference:        "
        f"{meanGSIDifference:+.9f}"
    )

    print(
        f"Relative difference:    "
        f"{relativeGSIDifference:+.6f}%"
    )

    print(
        f"Mean absolute diff:     "
        f"{meanAbsoluteGSIDifference:.9f}"
    )

    print(
        f"Max absolute diff:      "
        f"{maxAbsoluteGSIDifference:.9f}"
    )

    print()
    print("------------- ACTION AGREEMENT -------------")
    print(
        f"Identical control steps: "
        f"{identicalActions}/{totalSteps}"
    )

    print(
        f"Action agreement rate:   "
        f"{actionAgreement:.2f}%"
    )

    print(
        f"Different control steps: "
        f"{totalSteps - identicalActions}"
    )

    print(
        f"Different module actions:"
        f" {differentModuleActions}"
    )

    print()
    print("---------------- COST ----------------")
    print(
        f"Exhaustive mean cost:   "
        f"{exhaustiveSummary['meanCost']:.9f}"
    )

    print(
        f"Beam mean cost:         "
        f"{beamSummary['meanCost']:.9f}"
    )

    print(
        f"Mean cost difference:   "
        f"{meanCostDifference:+.9f}"
    )

    print()
    print("--------------- SEARCH ---------------")
    print(
        f"Exhaustive candidates:  "
        f"{exhaustiveSummary['totalEvaluated']}"
    )

    print(
        f"Beam candidates:        "
        f"{beamSummary['totalEvaluated']}"
    )

    print(
        f"Candidate reduction:    "
        f"{candidateReduction:.2f}%"
    )

    print()
    print("------------- COMPUTATION -------------")
    print(
        f"Exhaustive time:        "
        f"{exhaustiveSummary['elapsedTime']:.2f} s"
    )

    print(
        f"Spatial Beam time:      "
        f"{beamSummary['elapsedTime']:.2f} s"
    )

    print(
        f"Speedup:                "
        f"{speedup:.2f}x"
    )

    print()
    print("------------- CONSTRAINTS -------------")
    print(
        f"Exhaustive QoS violations: "
        f"{exhaustiveSummary['qosViolations']}"
    )

    print(
        f"Beam QoS violations:       "
        f"{beamSummary['qosViolations']}"
    )

    print(
        f"Exhaustive capacity violations: "
        f"{exhaustiveSummary['capacityViolations']}"
    )

    print(
        f"Beam capacity violations:       "
        f"{beamSummary['capacityViolations']}"
    )

    print()
    print("==========================================================")


# ==========================================================
# Main
# ==========================================================

def main():

    stepHours = DELTA_TIME / 3600
    totalSteps = int(TOTAL_HOURS / stepHours)

    # ======================================================
    # Generate ONE disturbance sequence
    # ======================================================

    disturbances = generate_energy_disturbances_by_device_type(
        deviceTypeNames=DEVICE_TYPE_NAMES,
        totalSteps=totalSteps,
        maxVariation=0.10,
        seed=42
    )

    # ======================================================
    # Create ONE common initial system
    # ======================================================

    baseSystem = copy.deepcopy(bs)

    exhaustiveSystem = clone_system(baseSystem)
    beamSystem = clone_system(baseSystem)

    print()
    print("##########################################################")
    print("851-HOUR EXHAUSTIVE H1 vs SPATIAL BEAM H1")
    print("##########################################################")

    print()
    print("Common configuration")
    print("----------------------------------------------------------")
    print(f"Hours:                  {TOTAL_HOURS}")
    print(f"Delta time:             {DELTA_TIME}")
    print(f"Beam width:             {BEAM_WIDTH}")
    print(f"Disturbance seed:       {DISTURBANCE_SEED}")
    print(f"Disturbance variation:  {DISTURBANCE_VARIATION}")
    print(f"Error alpha:            {ERROR_ALPHA}")
    print(f"Initial storage:        {baseSystem.usedStorage:.2f}")
    print(f"Initial ICUStor:        {baseSystem.ICUSto():.6f}")

    # ======================================================
    # Exhaustive H1
    # ======================================================

    print()
    print("##########################################################")
    print("RUNNING EXHAUSTIVE H1")
    print("##########################################################")

    exhaustiveHistory, exhaustiveTime, _ = run_controller(
        name="EXHAUSTIVE",
        system=exhaustiveSystem,
        disturbances=disturbances,
        controller=choose_best_action_horizon_1
    )

    # ======================================================
    # Spatial Beam H1
    # ======================================================

    print()
    print("##########################################################")
    print("RUNNING SPATIAL BEAM H1")
    print("##########################################################")

    beamHistory, beamTime, _ = run_controller(
        name="SPATIAL BEAM",
        system=beamSystem,
        disturbances=disturbances,
        controller=choose_best_action_horizon_1_spatial_beam,
        beamWidth=BEAM_WIDTH
    )

    # ======================================================
    # Summaries
    # ======================================================

    exhaustiveSummary = summarize_controller(
        name="EXHAUSTIVE H1",
        history=exhaustiveHistory,
        elapsedTime=exhaustiveTime
    )

    beamSummary = summarize_controller(
        name="SPATIAL BEAM H1",
        history=beamHistory,
        elapsedTime=beamTime
    )

    print_controller_summary(
        exhaustiveSummary
    )

    print_controller_summary(
        beamSummary
    )

    # ======================================================
    # Final comparison
    # ======================================================

    compare_controllers(
        exhaustiveHistory=exhaustiveHistory,
        beamHistory=beamHistory,
        exhaustiveSummary=exhaustiveSummary,
        beamSummary=beamSummary
    )


if __name__ == "__main__":
    main()