from Experiments.setupLab import createSystem
from mpc_simulation import (
    run_mpc_horizon_1_simulation,
    #run_mpc_horizon_N_simulation,
    summarize_history
)


def print_comparison(name, summary):
    print()
    print("===", name, "===")
    print("Average GSI:", summary["avg_gsi"])
    print("Total NEC:", summary["total_nec"])
    print("Total GHG:", summary["total_ghg"])
    print("Final storage:", summary["final_storage"])
    print("Final EW:", summary["final_ew"])
    #print("Action counts:", summary["action_counts"])
    for row in history[:10]:

        print("Hour:", row["hour"])
        print("Actions:", row["module_actions"])
        print("GSI:", row["gsi"])
        print("QoS penalty:", row["qos_penalty"])
        print()

def main():
    deltaTime = 3600
    totalHours = 1000
    horizon = 3

    system_h1 = createSystem(deltaTime)

    history_h1 = run_mpc_horizon_1_simulation(
        system=system_h1,
        deltaTime=deltaTime,
        totalHours=totalHours,
        capacityPenaltyWeight=100,
        qosPenaltyWeight=50
    )

    # system_hN = createSystem(deltaTime)
    # history_hN = run_mpc_horizon_N_simulation(
    #     system=system_hN,
    #     deltaTime=deltaTime,
    #     totalHours=totalHours,
    #     horizon=horizon,
    #     capacityPenaltyWeight=100,
    #     qosPenaltyWeight=50,
    #     discountFactor=1.0
    # )

    summary_h1 = summarize_history(history_h1)
   # summary_hN = summarize_history(history_hN)

    print_comparison("MPC Horizon 1", summary_h1)
    #print_comparison("MPC Horizon N", summary_hN)


if __name__ == "__main__":
    main()