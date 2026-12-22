from Experiments.setupLab import createSystem
from mpc_simulation import run_mpc_horizon_1_simulation


def main():

    # ==========================================================
    # Simulation parameters
    # ==========================================================

    deltaTime = 3600       # 1 hour
    totalHours = 48

    capacityPenaltyWeight = 100
    qosPenaltyWeight = 50

    # ==========================================================
    # Create system
    # ==========================================================

    system = createSystem(deltaTime)

    # ==========================================================
    # Run MPC simulation
    # ==========================================================

    history = run_mpc_horizon_1_simulation(
        system=system,
        deltaTime=deltaTime,
        totalHours=totalHours,
        capacityPenaltyWeight=capacityPenaltyWeight,
        qosPenaltyWeight=qosPenaltyWeight
    )

    # ==========================================================
    # Print results
    # ==========================================================

    print("\n")
    print("==========================================================")
    print("MPC HORIZON 1 - MODULE LEVEL CONTROL")
    print("==========================================================")

    for row in history:

        print()
        print(f"Hour: {row['hour']}")

        print("----------------------------------------------------------")
        print("Module demands and selected actions")
        print("----------------------------------------------------------")

        for moduleId, actionName in row["module_actions"].items():

            module = system.getModule(moduleId)

            demand = module.getDemand(row["hour"])

            print(
                f"Module {moduleId} | "
                f"Demand: {demand:6} | "
                f"Action: {actionName}"
            )

        print("----------------------------------------------------------")

        print(f"GSI:                 {row['gsi']}")
        print(f"Decision GSI:        {row['decision_gsi']}")
        print(f"Decision cost:       {row['decision_cost']}")

        print()

        print(f"QoS penalty:         {row['qos_penalty']}")
        print(f"Capacity penalty:    {row['capacity_penalty']}")

        print()

        print(f"ICU net:             {row['ICU_net']}")
        print(f"ICU mem:             {row['ICU_mem']}")
        print(f"ICU cpu:             {row['ICU_cpu']}")
        print(f"ICU stor:            {row['ICU_stor']}")

        print()

        # print(f"Traffic:             {row['traffic_bps']} bps")
        # print(f"Used storage:        {row['used_storage']}")
        #
        # print()
        #
        # print(f"NEC:                 {row['NEC']}")
        # print(f"CE:                  {row['CE']}")
        # print(f"GHG:                 {row['GHG']}")
        # print(f"EW:                  {row['EW']}")
        #
        # print("==========================================================")


if __name__ == "__main__":
    main()