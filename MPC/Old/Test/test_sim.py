from Experiments.setupLab import createSystem
from mpc_simulation import (
    run_mpc_horizon_N_simulation,
    summarize_history,
    print_summary
)


def main():
    deltaTime = 2*3600
    totalHours = 1000
    horizon = 3

    system = createSystem(deltaTime)

    history = run_mpc_horizon_N_simulation(
        system=system,
        deltaTime=deltaTime,
        totalHours=totalHours,
        horizon=horizon,
        capacityPenaltyWeight=100,
        qosPenaltyWeight=50,
        discountFactor=1.0
    )

    summary = summarize_history(history)
    print_summary(summary)

    print()
    print("First 24 decisions:")

    for row in history[:24]:
        print(
            "hour:", row["hour"],
            "| action:", row["action"],
            "| sequence:", row["best_sequence"],
            "| gsi:", row["gsi"],
            "| cost:", row["decision_cost"]
        )


if __name__ == "__main__":
    main()