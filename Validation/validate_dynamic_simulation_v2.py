# validate_dynamic_simulation_v2.py

import matplotlib.pyplot as plt
from validation_setup_v2 import create_base_system, addServer


def main():
    print("=== DYNAMIC SIMULATION VALIDATION V2 ===")

    system, refs = create_base_system()

    delta_time = 3600
    simulation_hours = 24*365*4

    hours = []
    gsi_values = []
    used_storage_values = []
    available_storage_values = []
    ew_values = []
    co2_rl_values = []
    temp_rl_values = []

    for hour in range(simulation_hours + 1):
        raw = system.calculateRawState(3600)
        state = system.calculateNormalizedState(3600)
        gsi = system.calculateGSI(state)

        hours.append(hour)
        gsi_values.append(gsi)
        used_storage_values.append(system.usedStorage)
        available_storage_values.append(system.StoAC())
        ew_values.append(raw["EW"])
        co2_rl_values.append(refs["groupA"].remainingLifetime)
        temp_rl_values.append(refs["groupCam"].remainingLifetime)

        if system.generatedData(3600)*0.05 > system.StoAC():
            addServer(system)
            print("Server added")

        system.step(delta_time)
        # try:
        #     system.step(delta_time)
        # except ValueError as error:
        #     print(f"Simulation stopped at hour {hour}: {error}")
        #     break

    assert used_storage_values[-1] >= used_storage_values[0]
    assert available_storage_values[-1] <= available_storage_values[0]
    assert ew_values[-1] >= ew_values[0]
    assert co2_rl_values[-1] <= co2_rl_values[0]
    assert temp_rl_values[-1] <= temp_rl_values[0]

    plt.figure(figsize=(12, 5))
    plt.plot(hours, gsi_values, label="GSI")
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title("Dynamic GSI evolution")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, used_storage_values, label="Used storage")
    plt.plot(hours, available_storage_values, label="Available storage")
    plt.xlabel("Time (hours)")
    plt.ylabel("Storage (bytes)")
    plt.title("Dynamic storage evolution")
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, ew_values, label="EW")
    plt.xlabel("Time (hours)")
    plt.ylabel("EW")
    plt.title("Dynamic expected e-waste evolution")
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, co2_rl_values, label="CO2 group RL")
    plt.plot(hours, temp_rl_values, label="Temperature group RL")
    plt.xlabel("Time (hours)")
    plt.ylabel("Remaining lifetime (years)")
    plt.title("Remaining lifetime evolution")
    plt.grid(True)
    plt.legend()
    plt.show()

    print("Initial/final storage:", used_storage_values[0], used_storage_values[-1])
    print("Initial/final available storage:", available_storage_values[0], available_storage_values[-1])
    print("Initial/final EW:", ew_values[0], ew_values[-1])
    print("Initial/final CO2 RL:", co2_rl_values[0], co2_rl_values[-1])
    print("=== DYNAMIC SIMULATION VALIDATION PASSED ===")


if __name__ == "__main__":
    main()
