from MAB.epsilon_greedy import (
    EpsilonGreedyBandit
)


def main():

    bandit = (
        EpsilonGreedyBandit(
            epsilon=0.10,
            alpha=0.10,
            seed=42
        )
    )

    # ------------------------------------------------------
    # Three artificial arms
    # ------------------------------------------------------

    armA = (
        ("module", "actionA"),
    )

    armB = (
        ("module", "actionB"),
    )

    armC = (
        ("module", "actionC"),
    )

    validArms = [
        armA,
        armB,
        armC
    ]

    # ------------------------------------------------------
    # Artificial true rewards
    #
    # B is the optimal arm
    # ------------------------------------------------------

    trueRewards = {
        armA: 0.30,
        armB: 0.80,
        armC: 0.50
    }

    # ------------------------------------------------------
    # Training
    # ------------------------------------------------------

    totalSteps = 500

    explorationCount = 0
    exploitationCount = 0

    for step in range(
        totalSteps
    ):

        (
            selectedArm,
            selectionType
        ) = bandit.select_arm(
            validArms
        )

        if (
            selectionType
            == "exploration"
        ):

            explorationCount += 1

        else:

            exploitationCount += 1

        reward = (
            trueRewards[
                selectedArm
            ]
        )

        bandit.update(
            armKey=selectedArm,
            reward=reward
        )

    # ------------------------------------------------------
    # Results
    # ------------------------------------------------------

    print()
    print(
        "=========================================================="
    )
    print(
        "EPSILON-GREEDY TEST"
    )
    print(
        "=========================================================="
    )

    print()
    print(
        f"Total steps: "
        f"{totalSteps}"
    )

    print(
        f"Exploration selections: "
        f"{explorationCount}"
    )

    print(
        f"Exploitation selections: "
        f"{exploitationCount}"
    )

    print()

    statistics = (
        bandit.get_arm_statistics()
    )

    for stat in statistics:

        print(
            f"Arm: "
            f"{stat['armKey']}"
        )

        print(
            f"  Estimated reward: "
            f"{stat['estimatedReward']:.6f}"
        )

        print(
            f"  Times selected: "
            f"{stat['count']}"
        )

    (
        bestArm,
        bestValue
    ) = bandit.get_best_arm(
        validArms
    )

    print()
    print(
        "BEST LEARNED ARM"
    )

    print(
        f"Arm: "
        f"{bestArm}"
    )

    print(
        f"Estimated reward: "
        f"{bestValue:.6f}"
    )

    print()

    if bestArm == armB:

        print(
            "RESULT: PASS"
        )

    else:

        print(
            "RESULT: FAIL"
        )


if __name__ == "__main__":
    main()