# validate_always_active_v2.py

import matplotlib.pyplot as plt
from validation_setup_v2 import create_large_scale_system


def set_always_active(system, refs):


    sensor_group = refs["sensor_group"]
    shared_ap = refs["shared_ap"]
    shared_server = refs["shared_server"]

    sensor_group.setControl(
        SR=sensor_group.deviceType.SRmin,
        TR=sensor_group.deviceType.TRmin,
        operationalState="active"
    )

    shared_ap.setOperationalState("active")
    shared_server.setOperationalState("active")


def main():
    print("=== ALWAYS ACTIVE SIMULATION V2 ===")

    system, refs = create_large_scale_system(sensor_count=10000)

    deltaTime = 3600  # 1 hour
    simulation_days = 14
    simulation_hours = simulation_days * 24

    hours = []

    gsi_values = []

    nec_values = []
    ce_values = []
    ghg_values = []
    wci_values = []
    pue_values = []
    ew_values = []

    traffic_values = []

    icu_net_values = []
    icu_mem_values = []
    icu_cpu_values = []
    icu_stor_values = []

    used_storage_values = []
    available_storage_values = []

    sensor_rl_values = []
    ap_rl_values = []
    server_rl_values = []

    for hour in range(simulation_hours + 1):

        set_always_active(system, refs)

        raw = system.calculateRawState()
        state = system.calculateNormalizedState()
        gsi = system.calculateGSI(state)

        hours.append(hour)

        gsi_values.append(gsi)

        nec_values.append(raw["NEC"])
        ce_values.append(raw["CE"])
        ghg_values.append(raw["GHG"])
        wci_values.append(raw["WCI"])
        pue_values.append(raw["PUE"])
        ew_values.append(raw["EW"])

        traffic_values.append(raw["traffic_avg"])

        icu_net_values.append(raw["ICU_net"])
        icu_mem_values.append(raw["ICU_mem"])
        icu_cpu_values.append(raw["ICU_cpu"])
        icu_stor_values.append(raw["ICU_stor"])

        used_storage_values.append(system.usedStorage)
        available_storage_values.append(system.StoAC())

        sensor_rl_values.append(refs["sensor_group"].remainingLifetime)
        ap_rl_values.append(refs["shared_ap"].remainingLifetime)
        server_rl_values.append(refs["shared_server"].remainingLifetime)

        try:
            system.step(deltaTime)
        except ValueError as error:
            print(f"Simulation stopped at hour {hour}: {error}")
            break

    # ==========================================================
    # Plot 1: GSI
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, gsi_values, label="GSI")
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title(f"Always active GSI over {simulation_days} days")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.show()

    # ==========================================================
    # Plot 2: Raw energy-related metrics
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, nec_values, label="NEC")
    plt.plot(hours, ce_values, label="CE")
    plt.plot(hours, ghg_values, label="GHG")
    plt.plot(hours, wci_values, label="WCI")
    plt.plot(hours, pue_values, label="PUE")
    plt.xlabel("Time (hours)")
    plt.ylabel("Raw metric value")
    plt.title("Always active raw energy-related metrics")
    plt.grid(True)
    plt.legend()
    plt.show()

    # ==========================================================
    # Plot 3: Resource utilization
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, icu_net_values, label="ICU_net")
    plt.plot(hours, icu_mem_values, label="ICU_mem")
    plt.plot(hours, icu_cpu_values, label="ICU_cpu")
    plt.plot(hours, icu_stor_values, label="ICU_stor")
    plt.xlabel("Time (hours)")
    plt.ylabel("Raw ICU")
    plt.title("Always active resource utilization")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.show()

    # ==========================================================
    # Plot 4: Storage
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, used_storage_values, label="Used storage")
    plt.plot(hours, available_storage_values, label="Available storage")
    plt.xlabel("Time (hours)")
    plt.ylabel("Storage (bytes)")
    plt.title("Always active storage evolution")
    plt.grid(True)
    plt.legend()
    plt.show()

    # ==========================================================
    # Plot 5: Remaining lifetime
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, sensor_rl_values, label="Sensor group RL")
    plt.plot(hours, ap_rl_values, label="AP RL")
    plt.plot(hours, server_rl_values, label="Server RL")
    plt.xlabel("Time (hours)")
    plt.ylabel("Remaining lifetime (years)")
    plt.title("Always active remaining lifetime evolution")
    plt.grid(True)
    plt.legend()
    plt.show()

    # ==========================================================
    # Final report
    # ==========================================================

    print()
    print("=== ALWAYS ACTIVE SIMULATION FINISHED ===")
    print("Simulation days:", simulation_days)
    print("Final hour:", hours[-1])

    print()
    print("GSI")
    print("Final GSI:", gsi_values[-1])
    print("Average GSI:", sum(gsi_values) / len(gsi_values))
    print("Minimum GSI:", min(gsi_values))
    print("Maximum GSI:", max(gsi_values))

    print()
    print("Energy / impact")
    print("Final NEC:", nec_values[-1])
    print("Final CE:", ce_values[-1])
    print("Final GHG:", ghg_values[-1])
    print("Final WCI:", wci_values[-1])
    print("Final PUE:", pue_values[-1])
    print("Final EW:", ew_values[-1])

    print()
    print("Resource utilization")
    print("Final traffic:", traffic_values[-1])
    print("Final ICU_net:", icu_net_values[-1])
    print("Final ICU_mem:", icu_mem_values[-1])
    print("Final ICU_cpu:", icu_cpu_values[-1])
    print("Final ICU_stor:", icu_stor_values[-1])

    print()
    print("Storage")
    print("Initial used storage:", used_storage_values[0])
    print("Final used storage:", used_storage_values[-1])
    print("Initial available storage:", available_storage_values[0])
    print("Final available storage:", available_storage_values[-1])

    print()
    print("Remaining lifetime")
    print("Initial sensor RL:", sensor_rl_values[0])
    print("Final sensor RL:", sensor_rl_values[-1])
    print("Initial AP RL:", ap_rl_values[0])
    print("Final AP RL:", ap_rl_values[-1])
    print("Initial server RL:", server_rl_values[0])
    print("Final server RL:", server_rl_values[-1])

    print()
    print("Expected behavior:")
    print("- NEC, CE, GHG, WCI and PUE should remain almost constant.")
    print("- Traffic should remain constant.")
    print("- ICU_net, ICU_mem and ICU_cpu should remain almost constant.")
    print("- ICU_stor should increase progressively because storage accumulates data.")
    print("- EW should increase slowly because remaining lifetime decreases.")
    print("- GSI may change slowly due to storage and remaining lifetime.")


if __name__ == "__main__":
    main()