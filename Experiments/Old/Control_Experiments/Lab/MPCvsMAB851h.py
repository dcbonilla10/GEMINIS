import time
import statistics

import matplotlib.pyplot as plt

from MPC.Disturbances import (
    generate_energy_disturbances_by_device_type
)

from Experiments.setupLab import (
    baseSystem as system
)

from MPC.system_utils import (
    clone_system
)

from MAB.mab_simulation import (
    train_mab
)

from Experiments.Control_Experiments.Lab.MPCvsMAB import (
    evaluate_mpc_h1,
    evaluate_trained_mab
)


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
# Plot 1:
# GSI through time
# ==========================================================

def plot_gsi_over_time(
    historyMPC,
    historyMAB
):

    hours = [
        row["hour"]
        for row in historyMPC
    ]

    gsiMPC = [
        row["actualGSI"]
        for row in historyMPC
    ]

    gsiMAB = [
        row["actualGSI"]
        for row in historyMAB
    ]

    plt.figure(
        figsize=(7, 3)
    )

    plt.plot(
        hours,
        gsiMPC,
        label="MPC H1",
        linewidth=1.4
    )

    plt.plot(
        hours,
        gsiMAB,
        label="MAB",
        linewidth=1.4
    )

    plt.xlabel(
        "Simulation Time (hours)"
    )

    plt.ylabel(
        "GSI"
    )

    # plt.title(
    #     "GSI Evolution: MPC H1 vs MAB"
    # )

    plt.grid(
        True,
        alpha=0.30
    )

    plt.legend()

    plt.tight_layout()

    plt.savefig(
        "MPC_MAB_GSI_851h.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()


# ==========================================================
# Plot 2:
# GSI boxplot
# ==========================================================

def plot_gsi_boxplot(
    historyMPC,
    historyMAB
):

    gsiMPC = [
        row["actualGSI"]
        for row in historyMPC
    ]

    gsiMAB = [
        row["actualGSI"]
        for row in historyMAB
    ]

    data = [
        gsiMPC,
        gsiMAB
    ]

    plt.figure(
        figsize=(7, 3)
    )

    box = plt.boxplot(
        data,
        tick_labels=[
            "MPC H1",
            "MAB"
        ],

        # ----------------------------------------------
        # Whiskers represent true minimum and maximum
        # ----------------------------------------------

        whis=(
            0,
            100
        ),

        # ----------------------------------------------
        # Show mean explicitly
        # ----------------------------------------------

        showmeans=True,

        meanprops={
            "marker": "o",
            "markerfacecolor": "white",
            "markeredgecolor": "black",
            "markersize": 7
        }
    )

    plt.ylabel(
        "GSI"
    )

    # plt.title(
    #     "GSI Distribution: MPC H1 vs MAB"
    # )

    plt.grid(
        True,
        axis="y",
        alpha=0.30
    )

    # ======================================================
    # Add mean values as text
    # ======================================================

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



    plt.text(
        1.08,
        meanMPC,
        f"Mean = {meanMPC:.4f}",
        verticalalignment="center"
    )

    plt.text(
        2.08,
        meanMAB,
        f"Mean = {meanMAB:.4f}",
        verticalalignment="center"
    )

    plt.tight_layout()

    plt.savefig(
        "MPC_MAB_GSI_Boxplot_851h.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()


# ==========================================================
# Numerical summary
# ==========================================================

def print_gsi_summary(
    historyMPC,
    historyMAB,
    timeMPC,
    timeMAB
):

    gsiMPC = [
        row["actualGSI"]
        for row in historyMPC
    ]

    gsiMAB = [
        row["actualGSI"]
        for row in historyMAB
    ]

    minMPC = min(
        gsiMPC
    )

    meanMPC = (
        statistics.mean(
            gsiMPC
        )
    )

    maxMPC = max(
        gsiMPC
    )

    minMAB = min(
        gsiMAB
    )

    meanMAB = (
        statistics.mean(
            gsiMAB
        )
    )

    maxMAB = max(
        gsiMAB
    )

    medianMPC = statistics.median(gsiMPC)
    medianMAB = statistics.median(gsiMAB)



    print()
    print(
        "=========================================================="
    )

    print(
        "851-HOUR GSI COMPARISON"
    )

    print(
        "=========================================================="
    )

    print()

    print(
        f"{'Controller':<15}"
        f"{'Minimum':>15}"
        f"{'Mean':>15}"
        f"{'Maximum':>15}"
    )

    print(
        "-" * 60
    )

    print(
        f"{'MPC H1':<15}"
        f"{minMPC:>15.6f}"
        f"{meanMPC:>15.6f}"
        f"{maxMPC:>15.6f}"
        f"{medianMPC:.6f}"

    )

    print(
        f"{'MAB':<15}"
        f"{minMAB:>15.6f}"
        f"{meanMAB:>15.6f}"
        f"{maxMAB:>15.6f}"
        f"{medianMAB:.6f}"
    )

    print()

    print(
        "----------------------------------------------------------"
    )

    meanDifference = (
        meanMPC
        - meanMAB
    )

    print(
        f"Mean GSI difference "
        f"(MPC - MAB): "
        f"{meanDifference:+.6f}"
    )

    if meanMAB != 0:

        relativeDifference = (
            meanDifference
            / meanMAB
        ) * 100

        print(
            f"Relative difference: "
            f"{relativeDifference:+.4f}%"
        )

    print()

    print(
        f"MPC execution time: "
        f"{timeMPC:.2f} s"
    )

    print(
        f"MAB execution time: "
        f"{timeMAB:.4f} s"
    )

    print()

    print(
        f"MPC final ICUStor: "
        f"{historyMPC[-1]['icuStor']:.6f}"
    )

    print(
        f"MAB final ICUStor: "
        f"{historyMAB[-1]['icuStor']:.6f}"
    )


# ==========================================================
# Main
# ==========================================================

def main():

    print()
    print(
        "##########################################################"
    )

    print(
        "851-HOUR MPC H1 vs MAB EXPERIMENT"
    )

    print(
        "##########################################################"
    )

    # ======================================================
    # 1. Train MAB
    # ======================================================

    print()
    print(
        "=========================================================="
    )

    print(
        "TRAINING MAB"
    )

    print(
        "=========================================================="
    )

    (
        bandit,
        trainingHistory,
        trainingTime
    ) = (
        train_mab(
            deltaTime=
                DELTA_TIME,

            episodes=
                TRAINING_EPISODES,

            hoursPerEpisode=
                TRAINING_HOURS_PER_EPISODE,

            epsilon=
                MAB_EPSILON,

            alpha=
                MAB_ALPHA,

            baseSeed=
                TRAINING_SEED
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
    # 2. Generate ONE common 851-hour disturbance sequence
    # ======================================================

    totalSteps = int(
        EVALUATION_HOURS
        / (
            DELTA_TIME
            / 3600
        )
    )

    print()

    print(
        "=========================================================="
    )

    print(
        "GENERATING COMMON DISTURBANCES"
    )

    print(
        "=========================================================="
    )

    print(
        f"Evaluation hours: "
        f"{EVALUATION_HOURS}"
    )

    print(
        f"Evaluation steps: "
        f"{totalSteps}"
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
                EVALUATION_SEED
        )
    )

    # ======================================================
    # 3. Create identical evaluation systems
    # ======================================================

    baseSystem = (
        clone_system(
            system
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
        f"Initial storage: "
        f"{baseSystem.usedStorage:.2f}"
    )

    print(
        f"Initial ICUStor: "
        f"{baseSystem.ICUSto():.6f}"
    )

    # ======================================================
    # 4. Evaluate MPC H1
    # ======================================================

    print()
    print(
        "=========================================================="
    )

    print(
        "RUNNING MPC H1 - 851 HOURS"
    )

    print(
        "=========================================================="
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
                DELTA_TIME,

            totalHours=
                EVALUATION_HOURS,

            errorAlpha=
                ERROR_ALPHA,

            capacityPenaltyWeight=
                CAPACITY_PENALTY_WEIGHT,

            qosPenaltyWeight=
                QOS_PENALTY_WEIGHT
        )
    )


    print(
        f"MPC completed in "
        f"{timeMPC:.2f} s"
    )

    # ======================================================
    # 5. Evaluate frozen MAB
    # ======================================================

    print()
    print(
        "=========================================================="
    )

    print(
        "RUNNING TRAINED MAB - 851 HOURS"
    )

    print(
        "=========================================================="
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
                DELTA_TIME,

            totalHours=
                EVALUATION_HOURS
        )
    )

    print(
        f"MAB completed in "
        f"{timeMAB:.4f} s"
    )

    # ======================================================
    # 6. Numerical summary
    # ======================================================

    print_gsi_summary(
        historyMPC=
            historyMPC,

        historyMAB=
            historyMAB,

        timeMPC=
            timeMPC,

        timeMAB=
            timeMAB
    )

    # ======================================================
    # 7. Plot GSI over time
    # ======================================================

    plot_gsi_over_time(
        historyMPC=
            historyMPC,

        historyMAB=
            historyMAB
    )

    # ======================================================
    # 8. GSI boxplot
    # ======================================================

    plot_gsi_boxplot(
        historyMPC=
            historyMPC,

        historyMAB=
            historyMAB
    )


if __name__ == "__main__":
    main()