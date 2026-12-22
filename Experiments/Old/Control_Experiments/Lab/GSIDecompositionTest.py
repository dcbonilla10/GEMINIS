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


# ==========================================================
# Configuration
# ==========================================================

DELTA_TIME = 3600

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
# Common action during hours 0-5
# ==========================================================

COMMON_ACTION = {
    "A": "sleep",
    "B": "idle_mid",
    "C": "active_low",
    "cam": "active_high"
}


# ==========================================================
# Competing actions at hour 6
# ==========================================================

MPC_ACTION = {
    "A": "active_low",
    "B": "idle_mid",
    "C": "sleep",
    "cam": "active_high"
}


MAB_ACTION = {
    "A": "active_mid",
    "B": "active_low",
    "C": "sleep",
    "cam": "active_high"
}


# ==========================================================
# Reconstruct common system state up to hour 6
# ==========================================================

def advance_to_hour_6(
    system,
    disturbances
):

    for hour in range(6):

        apply_module_actions(
            system=system,
            moduleActions=COMMON_ACTION
        )

        system.stepWithEnergyDisturbance(
            deltaTime=DELTA_TIME,
            energyMultipliers=
                disturbances[hour]
        )


# ==========================================================
# Evaluate one action
# ==========================================================

def evaluate_action(
    system,
    action,
    disturbance,
    label
):

    apply_module_actions(
        system=system,
        moduleActions=action
    )

    # ------------------------------------------------------
    # Execute disturbed physical system
    # ------------------------------------------------------

    (
        normalizedState,
        actualGSI
    ) = (
        system.stepWithEnergyDisturbance(
            deltaTime=
                DELTA_TIME,
            energyMultipliers=
                disturbance
        )
    )

    # ------------------------------------------------------
    # Obtain corresponding raw metrics
    # ------------------------------------------------------

    rawState = (
        system.calculateRawState(
            deltaTime=
                DELTA_TIME,
            energyMultipliers=
                disturbance
        )
    )

    return {
        "label":
            label,

        "action":
            action.copy(),

        "rawState":
            rawState,

        "normalizedState":
            normalizedState,

        "actualGSI":
            actualGSI
    }


# ==========================================================
# Get GSI weights from System
# ==========================================================

def get_system_weights(
    system
):

    if not hasattr(
        system,
        "weights"
    ):

        raise AttributeError(
            "System does not have a "
            "'weights' attribute."
        )

    weights = (
        system.weights
    )

    if not isinstance(
        weights,
        dict
    ):

        raise TypeError(
            "system.weights must be "
            "a dictionary for this test."
        )

    return weights


# ==========================================================
# Decompose GSI
# ==========================================================

def decompose_gsi(
    normalizedState,
    weights
):

    decomposition = {}

    for metric, value in (
        normalizedState.items()
    ):

        if metric not in weights:

            continue

        weight = (
            weights[metric]
        )

        contribution = (
            weight
            * value
        )

        decomposition[
            metric
        ] = {
            "normalized":
                value,

            "weight":
                weight,

            "contribution":
                contribution
        }

    return decomposition


# ==========================================================
# Print normalized state and contributions
# ==========================================================

def print_decomposition(
    result,
    weights
):

    decomposition = (
        decompose_gsi(
            normalizedState=
                result[
                    "normalizedState"
                ],
            weights=
                weights
        )
    )

    print()
    print(
        "=========================================================="
    )

    print(
        result[
            "label"
        ]
    )

    print(
        "=========================================================="
    )

    print(
        f"Action: "
        f"{result['action']}"
    )

    print()

    print(
        f"{'Metric':<12}"
        f"{'Normalized':>15}"
        f"{'Weight':>15}"
        f"{'Contribution':>18}"
    )

    print(
        "-" * 60
    )

    contributionSum = 0.0

    for metric in (
        result[
            "normalizedState"
        ]
    ):

        if metric not in decomposition:

            continue

        data = (
            decomposition[
                metric
            ]
        )

        contributionSum += (
            data[
                "contribution"
            ]
        )

        print(
            f"{metric:<12}"
            f"{data['normalized']:>15.9f}"
            f"{data['weight']:>15.9f}"
            f"{data['contribution']:>18.9f}"
        )

    print(
        "-" * 60
    )

    print(
        f"{'Contribution sum':<42}"
        f"{contributionSum:>18.9f}"
    )

    print(
        f"{'Actual GSI':<42}"
        f"{result['actualGSI']:>18.9f}"
    )

    print(
        f"{'Residual':<42}"
        f"{result['actualGSI'] - contributionSum:>18.12f}"
    )

    return decomposition


# ==========================================================
# Direct MPC vs MAB contribution comparison
# ==========================================================

def print_comparison(
    resultMPC,
    resultMAB,
    weights
):

    decompositionMPC = (
        decompose_gsi(
            normalizedState=
                resultMPC[
                    "normalizedState"
                ],
            weights=
                weights
        )
    )

    decompositionMAB = (
        decompose_gsi(
            normalizedState=
                resultMAB[
                    "normalizedState"
                ],
            weights=
                weights
        )
    )

    print()
    print(
        "=========================================================="
    )

    print(
        "GSI DECOMPOSITION: MPC vs MAB - HOUR 6"
    )

    print(
        "=========================================================="
    )

    print()

    print(
        f"{'Metric':<10}"
        f"{'MPC Norm':>13}"
        f"{'MAB Norm':>13}"
        f"{'MPC Contr.':>14}"
        f"{'MAB Contr.':>14}"
        f"{'Delta':>14}"
    )

    print(
        "-" * 78
    )

    totalMPC = 0.0
    totalMAB = 0.0

    # ------------------------------------------------------
    # Use union of metrics to avoid silently losing one
    # ------------------------------------------------------

    metrics = list(
        dict.fromkeys(
            list(
                resultMPC[
                    "normalizedState"
                ].keys()
            )
            +
            list(
                resultMAB[
                    "normalizedState"
                ].keys()
            )
        )
    )

    contributionDifferences = []

    for metric in metrics:

        if (
            metric not in decompositionMPC
            or metric not in decompositionMAB
        ):

            continue

        mpc = (
            decompositionMPC[
                metric
            ]
        )

        mab = (
            decompositionMAB[
                metric
            ]
        )

        delta = (
            mpc[
                "contribution"
            ]
            -
            mab[
                "contribution"
            ]
        )

        totalMPC += (
            mpc[
                "contribution"
            ]
        )

        totalMAB += (
            mab[
                "contribution"
            ]
        )

        contributionDifferences.append(
            (
                metric,
                delta
            )
        )

        print(
            f"{metric:<10}"
            f"{mpc['normalized']:>13.9f}"
            f"{mab['normalized']:>13.9f}"
            f"{mpc['contribution']:>14.9f}"
            f"{mab['contribution']:>14.9f}"
            f"{delta:>+14.9f}"
        )

    print(
        "-" * 78
    )

    print(
        f"{'TOTAL':<36}"
        f"{totalMPC:>14.9f}"
        f"{totalMAB:>14.9f}"
        f"{totalMPC-totalMAB:>+14.9f}"
    )

    print()

    print(
        f"MPC actual GSI: "
        f"{resultMPC['actualGSI']:.9f}"
    )

    print(
        f"MAB actual GSI: "
        f"{resultMAB['actualGSI']:.9f}"
    )

    print(
        f"Actual difference: "
        f"{resultMPC['actualGSI'] - resultMAB['actualGSI']:+.9f}"
    )

    # ======================================================
    # Rank metrics according to contribution to difference
    # ======================================================

    contributionDifferences.sort(
        key=lambda item:
            abs(
                item[1]
            ),
        reverse=True
    )

    print()
    print(
        "=========================================================="
    )

    print(
        "METRICS RANKED BY CONTRIBUTION TO GSI DIFFERENCE"
    )

    print(
        "=========================================================="
    )

    print()

    for rank, (
        metric,
        difference
    ) in enumerate(
        contributionDifferences,
        start=1
    ):

        if difference > 0:

            favors = (
                "MPC"
            )

        elif difference < 0:

            favors = (
                "MAB"
            )

        else:

            favors = (
                "Equal"
            )

        print(
            f"{rank:>2}. "
            f"{metric:<10} | "
            f"Delta contribution = "
            f"{difference:+.9f} | "
            f"Favors: {favors}"
        )


# ==========================================================
# Raw metric comparison
# ==========================================================

def print_raw_comparison(
    resultMPC,
    resultMAB
):

    print()
    print(
        "=========================================================="
    )

    print(
        "RAW METRIC DIFFERENCES"
    )

    print(
        "=========================================================="
    )

    print()

    print(
        f"{'Metric':<12}"
        f"{'MPC':>18}"
        f"{'MAB':>18}"
        f"{'MPC-MAB':>18}"
    )

    print(
        "-" * 66
    )

    rawMPC = (
        resultMPC[
            "rawState"
        ]
    )

    rawMAB = (
        resultMAB[
            "rawState"
        ]
    )

    for metric in rawMPC:

        if metric not in rawMAB:

            continue

        mpcValue = (
            rawMPC[
                metric
            ]
        )

        mabValue = (
            rawMAB[
                metric
            ]
        )

        # Only numeric metrics
        if not isinstance(
            mpcValue,
            (int, float)
        ):

            continue

        if not isinstance(
            mabValue,
            (int, float)
        ):

            continue

        difference = (
            mpcValue
            - mabValue
        )

        print(
            f"{metric:<12}"
            f"{mpcValue:>18.9f}"
            f"{mabValue:>18.9f}"
            f"{difference:>+18.9f}"
        )


# ==========================================================
# Main
# ==========================================================

def main():

    # ======================================================
    # Same disturbances as previous experiments
    # ======================================================

    disturbances = (
        generate_energy_disturbances_by_device_type(
            deviceTypeNames=
                DEVICE_TYPE_NAMES,
            totalSteps=
                24,
            maxVariation=
                0.10,
            persistence=
                0.80,
            seed=
                42
        )
    )

    # ======================================================
    # Create initial system
    # ======================================================

    baseSystem = (
        createSystem(
            DELTA_TIME
        )
    )

    # ======================================================
    # Reconstruct common history
    # ======================================================

    advance_to_hour_6(
        system=
            baseSystem,
        disturbances=
            disturbances
    )

    # ======================================================
    # Clone identical hour-6 state
    # ======================================================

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
    # Common hour-6 disturbance
    # ======================================================

    hour6Disturbance = (
        disturbances[
            6
        ]
    )

    # ======================================================
    # Evaluate MPC action
    # ======================================================

    resultMPC = (
        evaluate_action(
            system=
                systemMPC,
            action=
                MPC_ACTION,
            disturbance=
                hour6Disturbance,
            label=
                "MPC ACTION"
        )
    )

    # ======================================================
    # Evaluate MAB action
    # ======================================================

    resultMAB = (
        evaluate_action(
            system=
                systemMAB,
            action=
                MAB_ACTION,
            disturbance=
                hour6Disturbance,
            label=
                "MAB ACTION"
        )
    )

    # ======================================================
    # Get weights
    # ======================================================

    weights = (
        get_system_weights(
            baseSystem
        )
    )

    print()
    print(
        "=========================================================="
    )

    print(
        "SYSTEM GSI WEIGHTS"
    )

    print(
        "=========================================================="
    )

    print()

    for metric, weight in (
        weights.items()
    ):

        print(
            f"{metric:<12} = "
            f"{weight:.9f}"
        )

    print()

    print(
        f"Weight sum = "
        f"{sum(weights.values()):.9f}"
    )

    # ======================================================
    # Individual decompositions
    # ======================================================

    print_decomposition(
        result=
            resultMPC,
        weights=
            weights
    )

    print_decomposition(
        result=
            resultMAB,
        weights=
            weights
    )

    # ======================================================
    # Raw comparison
    # ======================================================

    print_raw_comparison(
        resultMPC=
            resultMPC,
        resultMAB=
            resultMAB
    )

    # ======================================================
    # Contribution comparison
    # ======================================================

    print_comparison(
        resultMPC=
            resultMPC,
        resultMAB=
            resultMAB,
        weights=
            weights
    )


if __name__ == "__main__":
    main()