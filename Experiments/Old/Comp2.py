import time
import statistics

from MPC.Disturbances import (
    generate_energy_disturbances_by_device_type
)

from Experiments.setupLab import (
    createSystem
)

from MPC.system_utils import (
    clone_system
)

from MPC.control_actions import (
    apply_module_actions
)

from MPC.mpc_controller import (
    choose_best_action_horizon_1
)

from MPC.prediction_error import (
    calculate_metric_errors,
    update_error_estimate
)

from MAB.mab_actions import (
    get_valid_arm_keys,
    key_to_arm
)

from MAB.mab_simulation import (
    train_mab
)


# ==========================================================
# Configuration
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


CORRECTABLE_METRICS = {
    "WCI",
    "NEC",
    "PUE",
    "GHG",
    "EW"
}


# ==========================================================
# Utility:
# Calculate MPC prediction error
# ==========================================================

def calculate_current_errors(
    nominalPredictedRaw,
    observedRaw
):

    predictedMetrics = {
        metric:
            nominalPredictedRaw[
                metric
            ]

        for metric
        in CORRECTABLE_METRICS
    }

    observedMetrics = {
        metric:
            observedRaw[
                metric
            ]

        for metric
        in CORRECTABLE_METRICS
    }

    return calculate_metric_errors(
        predictedMetrics=
            predictedMetrics,
        observedMetrics=
            observedMetrics
    )


# ==========================================================
# Evaluate MPC H1
# ==========================================================

def evaluate_mpc_h1(
    system,
    disturbances,
    deltaTime,
    totalHours,
    errorAlpha=0.30,
    capacityPenaltyWeight=100,
    qosPenaltyWeight=50
):

    history = []

    stepHours = (
        deltaTime / 3600
    )

    totalSteps = int(
        totalHours
        / stepHours
    )

    # ------------------------------------------------------
    # Adaptive prediction-error estimate
    # ------------------------------------------------------

    errorEstimate = {}

    startTime = (
        time.perf_counter()
    )

    # ======================================================
    # Receding Horizon loop
    # ======================================================

    for step in range(
        totalSteps
    ):

        hour = (
            step
            * stepHours
        )

        # ==================================================
        # 1. MPC optimization
        # ==================================================

        decision = (
            choose_best_action_horizon_1(
                system=system,
                deltaTime=deltaTime,
                hour=hour,
                errorEstimate=
                    errorEstimate,
                capacityPenaltyWeight=
                    capacityPenaltyWeight,
                qosPenaltyWeight=
                    qosPenaltyWeight
            )
        )

        moduleActions = (
            decision[
                "bestModuleActions"
            ]
        )

        bestResult = (
            decision[
                "bestResult"
            ]
        )

        nominalPredictedGSI = (
            bestResult[
                "nominalGSI"
            ]
        )

        correctedPredictedGSI = (
            bestResult[
                "correctedGSI"
            ]
        )

        nominalPredictedRaw = (
            bestResult[
                "rawPrediction"
            ]
        )

        # ==================================================
        # 2. Apply MPC action to REAL MPC evaluation system
        # ==================================================

        apply_module_actions(
            system=system,
            moduleActions=
                moduleActions
        )

        # ==================================================
        # 3. Execute same external disturbance
        # ==================================================

        energyMultipliers = (
            disturbances[
                step
            ]
        )

        (
            state,
            actualGSI
        ) = (
            system.stepWithEnergyDisturbance(
                deltaTime=
                    deltaTime,
                energyMultipliers=
                    energyMultipliers
            )
        )

        # ==================================================
        # 4. Observability
        # ==================================================

        observedRaw = (
            system.calculateRawState(
                deltaTime=
                    deltaTime,
                energyMultipliers=
                    energyMultipliers
            )
        )

        # ==================================================
        # 5. Model prediction error
        # ==================================================

        currentErrors = (
            calculate_current_errors(
                nominalPredictedRaw=
                    nominalPredictedRaw,
                observedRaw=
                    observedRaw
            )
        )

        # ==================================================
        # 6. Adapt prediction model
        # ==================================================

        errorEstimate = (
            update_error_estimate(
                previousEstimate=
                    errorEstimate,
                currentErrors=
                    currentErrors,
                alpha=
                    errorAlpha
            )
        )

        # ==================================================
        # 7. Save
        # ==================================================

        history.append(
            {
                "step":
                    step,

                "hour":
                    hour,

                "actions":
                    moduleActions.copy(),

                "nominalPredictedGSI":
                    nominalPredictedGSI,

                "correctedPredictedGSI":
                    correctedPredictedGSI,

                "actualGSI":
                    actualGSI,

                "icuStor":
                    system.ICUSto(),

                "usedStorage":
                    system.usedStorage,

                "capacityPenalty":
                    bestResult[
                        "capacityPenalty"
                    ],

                "qosPenalty":
                    bestResult[
                        "qosPenalty"
                    ],

                "errorEstimate":
                    errorEstimate.copy(),

                "energyMultipliers":
                    energyMultipliers.copy()
            }
        )
        print(hour)

    elapsedTime = (
        time.perf_counter()
        - startTime
    )

    return (
        history,
        elapsedTime
    )


# ==========================================================
# Evaluate trained MAB
# ==========================================================

def evaluate_trained_mab(
    system,
    bandit,
    disturbances,
    deltaTime,
    totalHours
):

    history = []

    stepHours = (
        deltaTime / 3600
    )

    totalSteps = int(
        totalHours
        / stepHours
    )

    startTime = (
        time.perf_counter()
    )

    # ======================================================
    # Evaluation loop
    # ======================================================

    for step in range(
        totalSteps
    ):

        hour = (
            step
            * stepHours
        )

        # ==================================================
        # 1. Current QoS-valid arms
        # ==================================================

        validArmKeys = (
            get_valid_arm_keys(
                system=system,
                hour=hour,
                deltaTime=deltaTime
            )
        )

        if not validArmKeys:

            raise ValueError(
                f"No valid MAB arms "
                f"at hour {hour}"
            )

        # ==================================================
        # 2. Select best learned arm
        #
        # IMPORTANT:
        # No exploration.
        # No learning.
        # ==================================================

        (
            selectedArmKey,
            estimatedReward
        ) = (
            bandit.get_best_arm(
                validArmKeys
            )
        )

        selectedArm = (
            key_to_arm(
                selectedArmKey
            )
        )

        # ==================================================
        # 3. Apply action
        # ==================================================

        apply_module_actions(
            system=system,
            moduleActions=
                selectedArm
        )

        # ==================================================
        # 4. Execute EXACT SAME disturbance as MPC
        # ==================================================

        energyMultipliers = (
            disturbances[
                step
            ]
        )

        (
            state,
            actualGSI
        ) = (
            system.stepWithEnergyDisturbance(
                deltaTime=
                    deltaTime,
                energyMultipliers=
                    energyMultipliers
            )
        )

        # ==================================================
        # 5. Save
        # ==================================================

        history.append(
            {
                "step":
                    step,

                "hour":
                    hour,

                "actions":
                    selectedArm.copy(),

                "estimatedReward":
                    estimatedReward,

                "actualGSI":
                    actualGSI,

                "icuStor":
                    system.ICUSto(),

                "usedStorage":
                    system.usedStorage,

                "energyMultipliers":
                    energyMultipliers.copy()
            }
        )

    elapsedTime = (
        time.perf_counter()
        - startTime
    )

    return (
        history,
        elapsedTime
    )


# ==========================================================
# Compare two action dictionaries
# ==========================================================

def count_action_differences(
    actionsMPC,
    actionsMAB
):

    differentModules = []

    allModules = set(
        actionsMPC.keys()
    ) | set(
        actionsMAB.keys()
    )

    for moduleId in sorted(
        allModules
    ):

        actionMPC = (
            actionsMPC.get(
                moduleId
            )
        )

        actionMAB = (
            actionsMAB.get(
                moduleId
            )
        )

        if (
            actionMPC
            != actionMAB
        ):

            differentModules.append(
                moduleId
            )

    return differentModules


# ==========================================================
# Print hour-by-hour comparison
# ==========================================================

def print_hourly_comparison(
    historyMPC,
    historyMAB
):

    print()
    print(
        "=========================================================="
    )

    print(
        "MPC H1 vs MAB - HOURLY COMPARISON"
    )

    print(
        "=========================================================="
    )

    print()

    differentSteps = 0
    totalDifferentModules = 0

    for (
        rowMPC,
        rowMAB
    ) in zip(
        historyMPC,
        historyMAB
    ):

        actionsMPC = (
            rowMPC[
                "actions"
            ]
        )

        actionsMAB = (
            rowMAB[
                "actions"
            ]
        )

        differentModules = (
            count_action_differences(
                actionsMPC,
                actionsMAB
            )
        )

        actionMatch = (
            len(
                differentModules
            )
            == 0
        )

        if not actionMatch:

            differentSteps += 1

            totalDifferentModules += (
                len(
                    differentModules
                )
            )

        gsiDifference = (
            rowMPC[
                "actualGSI"
            ]
            - rowMAB[
                "actualGSI"
            ]
        )

        print(
            "----------------------------------------------------------"
        )

        print(
            f"Hour "
            f"{rowMPC['hour']:.1f}"
        )

        print(
            f"MPC actions: "
            f"{actionsMPC}"
        )

        print(
            f"MAB actions: "
            f"{actionsMAB}"
        )

        print(
            f"Action match: "
            f"{actionMatch}"
        )

        if differentModules:

            print(
                f"Different modules: "
                f"{differentModules}"
            )

        print()

        print(
            f"MPC actual GSI: "
            f"{rowMPC['actualGSI']:.6f}"
        )

        print(
            f"MAB actual GSI: "
            f"{rowMAB['actualGSI']:.6f}"
        )

        print(
            f"GSI difference "
            f"(MPC - MAB): "
            f"{gsiDifference:+.6f}"
        )

        print()

        print(
            f"MPC ICUStor: "
            f"{rowMPC['icuStor']:.6f}"
        )

        print(
            f"MAB ICUStor: "
            f"{rowMAB['icuStor']:.6f}"
        )

    return (
        differentSteps,
        totalDifferentModules
    )


# ==========================================================
# Final comparison summary
# ==========================================================

def print_final_summary(
    historyMPC,
    historyMAB,
    timeMPC,
    timeMAB,
    differentSteps,
    totalDifferentModules
):

    gsiMPC = [
        row[
            "actualGSI"
        ]
        for row
        in historyMPC
    ]

    gsiMAB = [
        row[
            "actualGSI"
        ]
        for row
        in historyMAB
    ]

    differences = [
        mpc - mab
        for mpc, mab
        in zip(
            gsiMPC,
            gsiMAB
        )
    ]

    absoluteDifferences = [
        abs(
            difference
        )
        for difference
        in differences
    ]

    meanMPC = (
        statistics.mean(
            gsiMPC
        )
    )

    meanMAB = (
        statistics.mean(
            gsiMAB
        )
    )

    meanDifference = (
        meanMPC
        - meanMAB
    )

    if meanMAB != 0:

        relativeDifference = (
            meanDifference
            / meanMAB
        ) * 100

    else:

        relativeDifference = 0

    actionMatchSteps = (
        len(
            historyMPC
        )
        - differentSteps
    )

    actionMatchRate = (
        actionMatchSteps
        / len(
            historyMPC
        )
    ) * 100

    qosViolationsMPC = sum(
        1
        for row
        in historyMPC
        if row[
            "qosPenalty"
        ] > 0
    )

    capacityViolationsMPC = sum(
        1
        for row
        in historyMPC
        if row[
            "capacityPenalty"
        ] > 0
    )

    print()
    print(
        "=========================================================="
    )

    print(
        "FINAL MPC H1 vs MAB COMPARISON"
    )

    print(
        "=========================================================="
    )

    print()
    print(
        "---------------- GSI ----------------"
    )

    print(
        f"MPC mean GSI:            "
        f"{meanMPC:.6f}"
    )

    print(
        f"MAB mean GSI:            "
        f"{meanMAB:.6f}"
    )

    print(
        f"Absolute difference:     "
        f"{meanDifference:+.9f}"
    )

    print(
        f"Relative difference:     "
        f"{relativeDifference:+.4f}%"
    )

    print()

    print(
        f"MPC median GSI:          "
        f"{statistics.median(gsiMPC):.6f}"
    )

    print(
        f"MAB median GSI:          "
        f"{statistics.median(gsiMAB):.6f}"
    )

    print()

    print(
        f"Mean absolute GSI diff.: "
        f"{statistics.mean(absoluteDifferences):.9f}"
    )

    print()

    print(
        "------------- ACTION AGREEMENT -------------"
    )

    print(
        f"Identical control steps: "
        f"{actionMatchSteps}/"
        f"{len(historyMPC)}"
    )

    print(
        f"Action agreement rate:   "
        f"{actionMatchRate:.2f}%"
    )

    print(
        f"Different control steps: "
        f"{differentSteps}"
    )

    print(
        f"Different module actions:"
        f" {totalDifferentModules}"
    )

    print()

    print(
        "--------------- CONSTRAINTS ---------------"
    )

    print(
        f"MPC QoS violations:      "
        f"{qosViolationsMPC}"
    )

    print(
        f"MPC capacity violations: "
        f"{capacityViolationsMPC}"
    )

    print(
        f"MPC final ICUStor:       "
        f"{historyMPC[-1]['icuStor']:.6f}"
    )

    print(
        f"MAB final ICUStor:       "
        f"{historyMAB[-1]['icuStor']:.6f}"
    )

    print()

    print(
        "--------------- COMPUTATION ---------------"
    )

    print(
        f"MPC evaluation time:     "
        f"{timeMPC:.4f} s"
    )

    print(
        f"MAB evaluation time:     "
        f"{timeMAB:.4f} s"
    )

    if timeMAB > 0:

        print(
            f"MPC / MAB time ratio:   "
            f"{timeMPC / timeMAB:.2f}x"
        )


# ==========================================================
# Main
# ==========================================================

def main():

    # ======================================================
    # General configuration
    # ======================================================

    deltaTime = 3600

    evaluationHours = 24

    evaluationSeed = 42

    # ======================================================
    # MAB training configuration
    # ======================================================

    trainingEpisodes = 100

    trainingHoursPerEpisode = 96

    epsilon = 0.10

    mabAlpha = 0.10

    trainingSeed = 1000

    # ======================================================
    # MPC adaptive prediction configuration
    # ======================================================

    errorAlpha = 0.30

    capacityPenaltyWeight = 100

    qosPenaltyWeight = 50

    # ======================================================
    # 1. TRAIN MAB
    # ======================================================

    print()
    print(
        "##########################################################"
    )

    print(
        "TRAINING MAB"
    )

    print(
        "##########################################################"
    )

    (
        bandit,
        trainingHistory,
        trainingTime
    ) = (
        train_mab(
            deltaTime=
                deltaTime,
            episodes=
                trainingEpisodes,
            hoursPerEpisode=
                trainingHoursPerEpisode,
            epsilon=
                epsilon,
            alpha=
                mabAlpha,
            baseSeed=
                trainingSeed
        )
    )

    print()

    print(
        f"MAB training completed."
    )

    print(
        f"Training interactions: "
        f"{len(trainingHistory)}"
    )

    print(
        f"Training time: "
        f"{trainingTime:.2f} s"
    )

    # ======================================================
    # 2. GENERATE ONE COMMON EVALUATION DISTURBANCE
    # ======================================================

    stepHours = (
        deltaTime / 3600
    )

    totalSteps = int(
        evaluationHours
        / stepHours
    )

    evaluationDisturbances = (
        generate_energy_disturbances_by_device_type(
            deviceTypeNames=
                DEVICE_TYPE_NAMES,
            totalSteps=
                totalSteps,
            maxVariation=
                0.10,
            persistence=
                0.80,
            seed=
                evaluationSeed
        )
    )

    # ======================================================
    # 3. CREATE IDENTICAL SYSTEMS
    # ======================================================

    baseSystem = (
        createSystem(
            deltaTime
        )
    )

    systemMPC = (
        clone_system(
            baseSystem
        )
    )

    systemMAB = (
        clone_system(
            baseSystem
        )
    )

    print()
    print(
        "=========================================================="
    )

    print(
        "COMMON INITIAL STATE"
    )

    print(
        "=========================================================="
    )

    print(
        f"Initial storage: "
        f"{baseSystem.usedStorage:.2f}"
    )

    print(
        f"Initial ICUStor: "
        f"{baseSystem.ICUSto():.6f}"
    )

    # ======================================================
    # 4. EVALUATE MPC H1
    # ======================================================

    print()
    print(
        "##########################################################"
    )

    print(
        "EVALUATING MPC H1"
    )

    print(
        "##########################################################"
    )

    (
        historyMPC,
        timeMPC
    ) = (
        evaluate_mpc_h1(
            system=
                systemMPC,
            disturbances=
                evaluationDisturbances,
            deltaTime=
                deltaTime,
            totalHours=
                evaluationHours,
            errorAlpha=
                errorAlpha,
            capacityPenaltyWeight=
                capacityPenaltyWeight,
            qosPenaltyWeight=
                qosPenaltyWeight
        )
    )

    # ======================================================
    # 5. EVALUATE TRAINED MAB
    # ======================================================

    print()
    print(
        "##########################################################"
    )

    print(
        "EVALUATING TRAINED MAB"
    )

    print(
        "##########################################################"
    )

    (
        historyMAB,
        timeMAB
    ) = (
        evaluate_trained_mab(
            system=
                systemMAB,
            bandit=
                bandit,
            disturbances=
                evaluationDisturbances,
            deltaTime=
                deltaTime,
            totalHours=
                evaluationHours
        )
    )

    # ======================================================
    # 6. Hour-by-hour comparison
    # ======================================================

    (
        differentSteps,
        totalDifferentModules
    ) = (
        print_hourly_comparison(
            historyMPC=
                historyMPC,
            historyMAB=
                historyMAB
        )
    )

    # ======================================================
    # 7. Final summary
    # ======================================================

    print_final_summary(
        historyMPC=
            historyMPC,
        historyMAB=
            historyMAB,
        timeMPC=
            timeMPC,
        timeMAB=
            timeMAB,
        differentSteps=
            differentSteps,
        totalDifferentModules=
            totalDifferentModules
    )


if __name__ == "__main__":
    main()