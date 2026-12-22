import random


def generate_energy_disturbances_by_device_type(deviceTypeNames, totalSteps, maxVariation=0.10, persistence=0.80,
        seed=42):

    if not isinstance(totalSteps, int):
        raise TypeError("totalSteps must be an integer")

    if totalSteps <= 0:
        raise ValueError("totalSteps must be greater than zero")

    if (maxVariation < 0 or maxVariation >= 1):
        raise ValueError("maxVariation must be in [0, 1)")

    if (persistence < 0 or persistence >= 1):
        raise ValueError("persistence must be in [0, 1)")

    if not deviceTypeNames:
        raise ValueError("deviceTypeNames cannot be empty")

    deviceTypeNames = list(dict.fromkeys(deviceTypeNames))

    rng = random.Random(seed)

    disturbances = []

    # ======================================================
    # Initial disturbances
    # ======================================================

    currentDisturbances = {}

    for deviceTypeName in deviceTypeNames:
        currentDisturbances[deviceTypeName] = (1.0 + rng.uniform(-maxVariation, maxVariation))

    disturbances.append(currentDisturbances.copy())

    # ======================================================
    # Correlated disturbances
    # ======================================================

    for step in range(1, totalSteps):

        newDisturbances = {}

        for deviceTypeName in (deviceTypeNames):
            previousMultiplier = (currentDisturbances[deviceTypeName])

            previousDeviation = (previousMultiplier - 1.0)

            # New random innovation.
            #
            # Scaling it by (1-persistence) prevents
            # the process from becoming excessively noisy
            # when persistence is high.
            innovation = (rng.uniform(-maxVariation, maxVariation) * (1.0 - persistence))

            newDeviation = (persistence * previousDeviation + innovation)

            # Keep disturbance inside configured limits
            newDeviation = max(-maxVariation, min(maxVariation, newDeviation))

            newMultiplier = (1.0 + newDeviation)

            newDisturbances[deviceTypeName] = newMultiplier

        currentDisturbances = (newDisturbances)

        disturbances.append(currentDisturbances.copy())

    return disturbances


def disturbance_to_percentage(multiplier):
    return (multiplier - 1.0) * 100


def print_device_type_disturbances(disturbances):
    for (step, stepDisturbances) in enumerate(disturbances):

        print()
        print(f"STEP {step}")

        print("-" * 45)

        for (deviceTypeName, multiplier) in stepDisturbances.items():
            percentage = (disturbance_to_percentage(multiplier))

            print(f"{deviceTypeName:<20} "
                  f"{multiplier:.4f} "
                  f"({percentage:+.2f}%)")
