import csv
import math
import os
import statistics
import time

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
# GENERAL CONFIGURATION
# ==========================================================

DELTA_TIME = 3600

EVALUATION_HOURS = 48

NUMBER_OF_SEEDS = 30

FIRST_EVALUATION_SEED = 42


# ==========================================================
# MAB TRAINING CONFIGURATION
# ==========================================================

TRAINING_EPISODES = 500

TRAINING_HOURS_PER_EPISODE = 24

MAB_EPSILON = 0.10

MAB_ALPHA = 0.10

TRAINING_SEED = 1000


# ==========================================================
# MPC CONFIGURATION
# ==========================================================

ERROR_ALPHA = 0.30

CAPACITY_PENALTY_WEIGHT = 100

QOS_PENALTY_WEIGHT = 50


# ==========================================================
# DISTURBANCE CONFIGURATION
# ==========================================================

MAX_VARIATION = 0.10

PERSISTENCE = 0.80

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
# OUTPUT
# ==========================================================

RESULTS_FILE = (
    "MPC_MAB_851h_multiseed_results.csv"
)

BOXPLOT_FILE = (
    "MPC_MAB_851h_multiseed_boxplot.png"
)

DIFFERENCE_FILE = (
    "MPC_MAB_851h_multiseed_differences.png"
)


# ==========================================================
# Calculate one evaluation result
# ==========================================================

def summarize_controller_history(
    history
):

    gsiValues = [
        row["actualGSI"]
        for row in history
    ]

    return {
        "minimumGSI":
            min(gsiValues),

        "meanGSI":
            statistics.mean(
                gsiValues
            ),

        "maximumGSI":
            max(gsiValues),

        "medianGSI":
            statistics.median(
                gsiValues
            ),

        "stdGSI":
            statistics.stdev(
                gsiValues
            ),

        "finalICUStor":
            history[-1][
                "icuStor"
            ]
    }


# ==========================================================
# CSV persistence
# ==========================================================

CSV_FIELDS = [
    "seed",

    "mpcMinGSI",
    "mpcMeanGSI",
    "mpcMaxGSI",
    "mpcMedianGSI",
    "mpcStdGSI",

    "mabMinGSI",
    "mabMeanGSI",
    "mabMaxGSI",
    "mabMedianGSI",
    "mabStdGSI",

    "meanDifference",
    "relativeDifferencePercent",

    "mpcFinalICUStor",
    "mabFinalICUStor",

    "mpcTimeSeconds",
    "mabTimeSeconds"
]


def load_existing_results():

    if not os.path.exists(
        RESULTS_FILE
    ):

        return []

    results = []

    with open(
        RESULTS_FILE,
        "r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = (
            csv.DictReader(
                file
            )
        )

        for row in reader:

            converted = {}

            for key, value in (
                row.items()
            ):

                if key == "seed":

                    converted[key] = int(
                        value
                    )

                else:

                    converted[key] = float(
                        value
                    )

            results.append(
                converted
            )

    return results


def save_results(
    results
):

    with open(
        RESULTS_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = (
            csv.DictWriter(
                file,
                fieldnames=
                    CSV_FIELDS
            )
        )

        writer.writeheader()

        for result in results:

            writer.writerow(
                result
            )


# ==========================================================
# Run one seed
# ==========================================================

def evaluate_seed(
    seed,
    bandit
):

    totalSteps = int(
        EVALUATION_HOURS
        / (
            DELTA_TIME
            / 3600
        )
    )

    # ======================================================
    # Generate ONE disturbance matrix
    #
    # MPC and MAB receive exactly the same realization.
    # ======================================================

    disturbances = (
        generate_energy_disturbances_by_device_type(
            deviceTypeNames=
                DEVICE_TYPE_NAMES,

            totalSteps=
                totalSteps,

            maxVariation=
                MAX_VARIATION,

            persistence=
                PERSISTENCE,

            seed=
                seed
        )
    )

    # ======================================================
    # Identical initial systems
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

    # ======================================================
    # MPC
    # ======================================================

    (
        historyMPC,
        timeMPC
    ) = (
        evaluate_mpc_h1(
            system=
                systemMPC,

            disturbances=
                disturbances,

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

    # ======================================================
    # MAB
    #
    # Frozen policy:
    # no learning and no exploration.
    # ======================================================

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
                disturbances,

            deltaTime=
                DELTA_TIME,

            totalHours=
                EVALUATION_HOURS
        )
    )

    # ======================================================
    # Summaries
    # ======================================================

    summaryMPC = (
        summarize_controller_history(
            historyMPC
        )
    )

    summaryMAB = (
        summarize_controller_history(
            historyMAB
        )
    )

    meanDifference = (
        summaryMPC[
            "meanGSI"
        ]
        -
        summaryMAB[
            "meanGSI"
        ]
    )

    if (
        summaryMAB[
            "meanGSI"
        ]
        != 0
    ):

        relativeDifference = (
            meanDifference
            /
            summaryMAB[
                "meanGSI"
            ]
            * 100
        )

    else:

        relativeDifference = 0.0

    return {
        "seed":
            seed,

        "mpcMinGSI":
            summaryMPC[
                "minimumGSI"
            ],

        "mpcMeanGSI":
            summaryMPC[
                "meanGSI"
            ],

        "mpcMaxGSI":
            summaryMPC[
                "maximumGSI"
            ],

        "mpcMedianGSI":
            summaryMPC[
                "medianGSI"
            ],

        "mpcStdGSI":
            summaryMPC[
                "stdGSI"
            ],

        "mabMinGSI":
            summaryMAB[
                "minimumGSI"
            ],

        "mabMeanGSI":
            summaryMAB[
                "meanGSI"
            ],

        "mabMaxGSI":
            summaryMAB[
                "maximumGSI"
            ],

        "mabMedianGSI":
            summaryMAB[
                "medianGSI"
            ],

        "mabStdGSI":
            summaryMAB[
                "stdGSI"
            ],

        "meanDifference":
            meanDifference,

        "relativeDifferencePercent":
            relativeDifference,

        "mpcFinalICUStor":
            summaryMPC[
                "finalICUStor"
            ],

        "mabFinalICUStor":
            summaryMAB[
                "finalICUStor"
            ],

        "mpcTimeSeconds":
            timeMPC,

        "mabTimeSeconds":
            timeMAB
    }


# ==========================================================
# 95% confidence interval
# ==========================================================

def calculate_95_ci(
    values
):

    meanValue = (
        statistics.mean(
            values
        )
    )

    if len(values) < 2:

        return (
            meanValue,
            meanValue
        )

    stdValue = (
        statistics.stdev(
            values
        )
    )

    standardError = (
        stdValue
        / math.sqrt(
            len(values)
        )
    )

    # ------------------------------------------------------
    # Normal approximation.
    #
    # For n = 30 this is acceptable for the first analysis.
    # ------------------------------------------------------

    margin = (
        1.96
        * standardError
    )

    return (
        meanValue - margin,
        meanValue + margin
    )


# ==========================================================
# Print final statistical summary
# ==========================================================

def print_final_summary(
    results
):

    mpcMeans = [
        row[
            "mpcMeanGSI"
        ]
        for row in results
    ]

    mabMeans = [
        row[
            "mabMeanGSI"
        ]
        for row in results
    ]

    differences = [
        row[
            "meanDifference"
        ]
        for row in results
    ]

    relativeDifferences = [
        row[
            "relativeDifferencePercent"
        ]
        for row in results
    ]

    mpcWins = sum(
        1
        for difference
        in differences
        if difference > 0
    )

    mabWins = sum(
        1
        for difference
        in differences
        if difference < 0
    )

    ties = (
        len(differences)
        - mpcWins
        - mabWins
    )

    (
        differenceCILow,
        differenceCIHigh
    ) = (
        calculate_95_ci(
            differences
        )
    )

    print()
    print(
        "=========================================================="
    )

    print(
        "MULTI-SEED 851-HOUR COMPARISON"
    )

    print(
        "=========================================================="
    )

    print()

    print(
        f"Seeds evaluated:          "
        f"{len(results)}"
    )

    print()

    print(
        "---------------- MEAN GSI ACROSS RUNS ----------------"
    )

    print(
        f"MPC mean:                 "
        f"{statistics.mean(mpcMeans):.6f}"
    )

    print(
        f"MPC std across seeds:     "
        f"{statistics.stdev(mpcMeans):.6f}"
    )

    print()

    print(
        f"MAB mean:                 "
        f"{statistics.mean(mabMeans):.6f}"
    )

    print(
        f"MAB std across seeds:     "
        f"{statistics.stdev(mabMeans):.6f}"
    )

    print()

    print(
        "---------------- PAIRED DIFFERENCE ----------------"
    )

    print(
        f"Mean difference:          "
        f"{statistics.mean(differences):+.9f}"
    )

    print(
        f"Std difference:           "
        f"{statistics.stdev(differences):.9f}"
    )

    print(
        f"95% CI:                   "
        f"[{differenceCILow:+.9f}, "
        f"{differenceCIHigh:+.9f}]"
    )

    print()

    print(
        f"Mean relative advantage: "
        f"{statistics.mean(relativeDifferences):+.4f}%"
    )

    print()

    print(
        "---------------- WINS ----------------"
    )

    print(
        f"MPC wins:                 "
        f"{mpcWins}/"
        f"{len(results)}"
    )

    print(
        f"MAB wins:                 "
        f"{mabWins}/"
        f"{len(results)}"
    )

    print(
        f"Ties:                     "
        f"{ties}/"
        f"{len(results)}"
    )

    print()

    print(
        "---------------- RANGE OF RUN MEANS ----------------"
    )

    print(
        f"MPC minimum run mean:     "
        f"{min(mpcMeans):.6f}"
    )

    print(
        f"MPC maximum run mean:     "
        f"{max(mpcMeans):.6f}"
    )

    print()

    print(
        f"MAB minimum run mean:     "
        f"{min(mabMeans):.6f}"
    )

    print(
        f"MAB maximum run mean:     "
        f"{max(mabMeans):.6f}"
    )

    print()

    print(
        "---------------- COMPUTATION ----------------"
    )

    totalMPCTime = sum(
        row[
            "mpcTimeSeconds"
        ]
        for row in results
    )

    totalMABTime = sum(
        row[
            "mabTimeSeconds"
        ]
        for row in results
    )

    print(
        f"Total MPC evaluation time:"
        f" {totalMPCTime:.2f} s"
    )

    print(
        f"Total MAB evaluation time:"
        f" {totalMABTime:.2f} s"
    )

    print()

    print(
        "---------------- FINAL STORAGE ----------------"
    )

    print(
        f"MPC mean final ICUStor:   "
        f"{statistics.mean([row['mpcFinalICUStor'] for row in results]):.6f}"
    )

    print(
        f"MAB mean final ICUStor:   "
        f"{statistics.mean([row['mabFinalICUStor'] for row in results]):.6f}"
    )


# ==========================================================
# Plot 1:
# Boxplot of mean GSI obtained in each seed
# ==========================================================

def plot_multiseed_boxplot(
    results
):

    mpcMeans = [
        row[
            "mpcMeanGSI"
        ]
        for row in results
    ]

    mabMeans = [
        row[
            "mabMeanGSI"
        ]
        for row in results
    ]

    plt.figure(
        figsize=(7, 3)
    )

    plt.boxplot(
        [
            mpcMeans,
            mabMeans
        ],
        whis=(
            0,
            100
        ),
        showmeans=True,
        meanprops={
            "marker":
                "o",

            "markerfacecolor":
                "white",

            "markeredgecolor":
                "black",

            "markersize":
                7
        }
    )

    plt.xticks(
        [
            1,
            2
        ],
        [
            "MPC H1",
            "MAB"
        ]
    )

    plt.ylabel(
        "Mean GSI per 851-hour simulation"
    )

    # plt.title(
    #     "Mean GSI Across Disturbance Realizations"
    # )

    plt.grid(
        True,
        axis="y",
        alpha=0.30
    )

    plt.tight_layout()

    plt.savefig(
        BOXPLOT_FILE,
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()


# ==========================================================
# Plot 2:
# Paired GSI difference for every seed
# ==========================================================

def plot_seed_differences(
    results
):

    seeds = [
        row[
            "seed"
        ]
        for row in results
    ]

    differences = [
        row[
            "meanDifference"
        ]
        for row in results
    ]

    plt.figure(
        figsize=(7, 3)
    )

    plt.axhline(
        y=0,
        linewidth=1
    )

    plt.plot(
        seeds,
        differences,
        marker="o",
        linewidth=1.2
    )

    plt.xlabel(
        "Evaluation Seed"
    )

    plt.ylabel(
        "Mean GSI Difference (MPC - MAB)"
    )

    # plt.title(
    #     "Paired MPC H1 vs MAB Difference Across Seeds"
    # )

    plt.grid(
        True,
        alpha=0.30
    )

    plt.tight_layout()

    plt.savefig(
        DIFFERENCE_FILE,
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()


# ==========================================================
# Main
# ==========================================================

def main():

    print()
    print(
        "##########################################################"
    )

    print(
        "851-HOUR MULTI-SEED MPC H1 vs MAB EXPERIMENT"
    )

    print(
        "##########################################################"
    )

    # ======================================================
    # 1. Train MAB ONCE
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
        f"MAB training complete."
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
    # 2. Load previous runs if they exist
    # ======================================================

    results = (
        load_existing_results()
    )

    completedSeeds = {
        result[
            "seed"
        ]
        for result in results
    }

    if results:

        print()

        print(
            f"Loaded "
            f"{len(results)} "
            f"completed seed(s) "
            f"from {RESULTS_FILE}"
        )

    # ======================================================
    # 3. Evaluation seed list
    # ======================================================

    evaluationSeeds = [
        FIRST_EVALUATION_SEED
        + i

        for i in range(
            NUMBER_OF_SEEDS
        )
    ]

    experimentStartTime = (
        time.perf_counter()
    )

    # ======================================================
    # 4. Run seeds
    # ======================================================

    for index, seed in enumerate(
        evaluationSeeds,
        start=1
    ):

        if seed in completedSeeds:

            print()

            print(
                f"[{index:02d}/"
                f"{NUMBER_OF_SEEDS}] "
                f"Seed {seed} "
                f"already completed. "
                f"Skipping."
            )

            continue

        print()
        print(
            "=========================================================="
        )

        print(
            f"[{index:02d}/"
            f"{NUMBER_OF_SEEDS}] "
            f"EVALUATING SEED {seed}"
        )

        print(
            "=========================================================="
        )

        seedStartTime = (
            time.perf_counter()
        )

        result = (
            evaluate_seed(
                seed=
                    seed,

                bandit=
                    bandit
            )
        )

        seedElapsedTime = (
            time.perf_counter()
            - seedStartTime
        )

        results.append(
            result
        )

        # --------------------------------------------------
        # Immediately persist result.
        # --------------------------------------------------

        results.sort(
            key=lambda row:
                row[
                    "seed"
                ]
        )

        save_results(
            results
        )

        print()

        print(
            f"Seed {seed} completed."
        )

        print(
            f"MPC mean GSI: "
            f"{result['mpcMeanGSI']:.6f}"
        )

        print(
            f"MAB mean GSI: "
            f"{result['mabMeanGSI']:.6f}"
        )

        print(
            f"Difference:   "
            f"{result['meanDifference']:+.6f}"
        )

        print(
            f"Relative:     "
            f"{result['relativeDifferencePercent']:+.4f}%"
        )

        print(
            f"Seed runtime: "
            f"{seedElapsedTime:.2f} s"
        )

        print(
            f"Results saved to: "
            f"{RESULTS_FILE}"
        )

        # --------------------------------------------------
        # Runtime estimate
        # --------------------------------------------------

        completedCount = sum(
            1
            for evaluationSeed
            in evaluationSeeds
            if any(
                row["seed"]
                == evaluationSeed
                for row
                in results
            )
        )

        remainingCount = (
            NUMBER_OF_SEEDS
            - completedCount
        )

        averageMPCTime = (
            statistics.mean(
                row[
                    "mpcTimeSeconds"
                ]
                for row
                in results
                if row[
                    "seed"
                ]
                in evaluationSeeds
            )
        )

        estimatedRemainingSeconds = (
            averageMPCTime
            * remainingCount
        )

        print(
            f"Estimated remaining MPC time: "
            f"{estimatedRemainingSeconds / 60:.1f} min"
        )

    # ======================================================
    # Only analyze requested seeds
    # ======================================================

    results = [
        result
        for result
        in results
        if result[
            "seed"
        ]
        in evaluationSeeds
    ]

    results.sort(
        key=lambda row:
            row[
                "seed"
            ]
    )

    experimentElapsedTime = (
        time.perf_counter()
        - experimentStartTime
    )

    # ======================================================
    # 5. Final analysis
    # ======================================================

    print_final_summary(
        results
    )

    print()

    print(
        f"Current process elapsed time: "
        f"{experimentElapsedTime / 60:.2f} min"
    )

    # ======================================================
    # 6. Figures
    # ======================================================

    plot_multiseed_boxplot(
        results
    )

    plot_seed_differences(
        results
    )


if __name__ == "__main__":
    main()