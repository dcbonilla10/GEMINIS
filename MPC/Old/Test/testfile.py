from Disturbances import (
    generate_energy_disturbances_by_device_type
)


TOTAL_STEPS = 24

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


def main():

    # ======================================================
    # Generate temporally correlated disturbances
    # ======================================================

    disturbances = (
        generate_energy_disturbances_by_device_type(
            deviceTypeNames=DEVICE_TYPE_NAMES,
            totalSteps=TOTAL_STEPS,
            maxVariation=0.10,
            persistence=0.80,
            seed=42
        )
    )

    # ======================================================
    # Print complete disturbance matrix
    # ======================================================

    print()
    print(
        "=========================================================="
    )
    print(
        "TEMPORALLY CORRELATED ENERGY DISTURBANCE TEST"
    )
    print(
        "=========================================================="
    )

    print()
    print(
        f"{'Step':<6}"
        f"{'SensorA':<11}"
        f"{'SensorB':<11}"
        f"{'SensorC':<11}"
        f"{'camera':<11}"
        f"{'ApA':<11}"
        f"{'ApB':<11}"
        f"{'ServA':<11}"
        f"{'ServB':<11}"
    )

    print(
        "-" * 94
    )

    for step, stepDisturbances in enumerate(
        disturbances
    ):

        print(
            f"{step:<6}"
            f"{(stepDisturbances['SensorA'] - 1) * 100:<+11.2f}"
            f"{(stepDisturbances['SensorB'] - 1) * 100:<+11.2f}"
            f"{(stepDisturbances['SensorC'] - 1) * 100:<+11.2f}"
            f"{(stepDisturbances['camera'] - 1) * 100:<+11.2f}"
            f"{(stepDisturbances['ApA'] - 1) * 100:<+11.2f}"
            f"{(stepDisturbances['ApB'] - 1) * 100:<+11.2f}"
            f"{(stepDisturbances['ServA'] - 1) * 100:<+11.2f}"
            f"{(stepDisturbances['ServB'] - 1) * 100:<+11.2f}"
        )

    # ======================================================
    # Detailed trajectory for selected device types
    # ======================================================

    selectedDevices = [
        "camera",
        "ServA",
        "ServB"
    ]

    print()
    print(
        "=========================================================="
    )
    print(
        "SELECTED DEVICE TRAJECTORIES"
    )
    print(
        "=========================================================="
    )

    for deviceName in selectedDevices:

        print()
        print(
            f"{deviceName}"
        )

        print(
            "-" * 35
        )

        previousDeviation = None

        for step, stepDisturbances in enumerate(
            disturbances
        ):

            multiplier = (
                stepDisturbances[
                    deviceName
                ]
            )

            deviation = (
                multiplier - 1.0
            ) * 100

            if previousDeviation is None:

                changeText = "N/A"

            else:

                change = (
                    deviation
                    - previousDeviation
                )

                changeText = (
                    f"{change:+.2f} pp"
                )

            print(
                f"Step {step:<3} | "
                f"Disturbance = "
                f"{deviation:+6.2f}% | "
                f"Change = {changeText}"
            )

            previousDeviation = (
                deviation
            )

    # ======================================================
    # Simple persistence diagnostic
    #
    # Count how often the sign of the disturbance remains
    # the same between consecutive steps.
    # ======================================================

    print()
    print(
        "=========================================================="
    )
    print(
        "SIGN PERSISTENCE"
    )
    print(
        "=========================================================="
    )

    for deviceName in DEVICE_TYPE_NAMES:

        sameSignCount = 0
        totalTransitions = 0

        for step in range(
            1,
            TOTAL_STEPS
        ):

            previousDeviation = (
                disturbances[
                    step - 1
                ][
                    deviceName
                ]
                - 1.0
            )

            currentDeviation = (
                disturbances[
                    step
                ][
                    deviceName
                ]
                - 1.0
            )

            # Ignore exact zero values
            if (
                previousDeviation == 0
                or currentDeviation == 0
            ):
                continue

            totalTransitions += 1

            if (
                previousDeviation
                * currentDeviation
                > 0
            ):

                sameSignCount += 1

        if totalTransitions > 0:

            persistenceRate = (
                sameSignCount
                / totalTransitions
            ) * 100

        else:

            persistenceRate = 0

        print(
            f"{deviceName:<12} "
            f"Same-sign transitions: "
            f"{sameSignCount:>2}/"
            f"{totalTransitions:<2} "
            f"({persistenceRate:6.2f}%)"
        )


if __name__ == "__main__":
    main()