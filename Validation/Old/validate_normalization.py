from validation_setup import create_test_system


def main():
    system = create_test_system()

    wSR = 1 / 3
    wTR = 1 / 3
    wOS = 1 / 3

    deltaTime = 3600
    simulationHours = 1000

    print("=== NORMALIZATION VALIDATION ===")

    for hour in range(simulationHours + 1):
        state = system.calculateNormalizedState(wSR, wTR, wOS)

        for metric, value in state.items():
            if not 0 <= value <= 1:
                raise ValueError(
                    f"{metric} out of range at hour {hour}: {value}"
                )

        system.step(deltaTime, wSR, wTR, wOS)

    print("All normalized metrics remained within [0, 1].")


if __name__ == "__main__":
    main()