import matplotlib.pyplot as plt
from validation_setup import create_test_system


def main():
    system = create_test_system()

    wSR = 1 / 3
    wTR = 1 / 3
    wOS = 1 / 3

    deltaTime = 3600
    simulationHours = 6379

    hours = []
    gsi_values = []

    wci_values = []
    nec_values = []
    pue_values = []
    ghg_values = []
    ew_values = []
    ede_values = []
    icu_cpu_values = []
    icu_mem_values = []
    icu_stor_values = []
    icu_net_values = []

    used_storage_values = []
    available_storage_values = []

    for hour in range(simulationHours + 1):
        print(hour)
        state = system.calculateNormalizedState(wSR, wTR, wOS)
        gsi = system.calculateGSI(wSR, wTR, wOS)

        hours.append(hour)
        gsi_values.append(gsi)

        wci_values.append(state["WCI"])
        nec_values.append(state["NEC"])
        pue_values.append(state["PUE"])
        ghg_values.append(state["GHG"])
        ew_values.append(state["EW"])
        ede_values.append(state["EDE"])
        icu_cpu_values.append(state["ICU_cpu"])
        icu_mem_values.append(state["ICU_mem"])
        icu_stor_values.append(state["ICU_stor"])
        icu_net_values.append(state["ICU_net"])

        used_storage_values.append(system.usedStorage)
        available_storage_values.append(system.calculateACStorage())

        system.step(deltaTime, wSR, wTR, wOS)

    # GSI
    plt.figure(figsize=(10, 5))
    plt.plot(hours, gsi_values)
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title(f"GSI evolution over {simulationHours} hours")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.show()

    # Normalized metrics
    plt.figure(figsize=(12, 6))
    plt.plot(hours, wci_values, label="WCI'")
    plt.plot(hours, nec_values, label="NEC'")
    plt.plot(hours, pue_values, label="PUE'")
    plt.plot(hours, ghg_values, label="GHG'")
    plt.plot(hours, ew_values, label="EW'")
    plt.plot(hours, ede_values, label="EDE'")
    plt.plot(hours, icu_cpu_values, label="ICU_cpu'")
    plt.plot(hours, icu_mem_values, label="ICU_mem'")
    plt.plot(hours, icu_stor_values, label="ICU_stor'")
    plt.plot(hours, icu_net_values, label="ICU_net'")
    plt.xlabel("Time (hours)")
    plt.ylabel("Normalized value")
    plt.title("Normalized GEMINIS metrics over time")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True)
    plt.show()

    # Storage
    plt.figure(figsize=(10, 5))
    plt.plot(hours, used_storage_values, label="Used storage")
    plt.plot(hours, available_storage_values, label="Available storage")
    plt.xlabel("Time (hours)")
    plt.ylabel("Storage (bytes)")
    plt.title("Storage evolution over time")
    plt.legend()
    plt.grid(True)
    plt.show()

    print("Final GSI:", gsi_values[-1])
    print("Final used storage:", used_storage_values[-1])
    print("Final available storage:", available_storage_values[-1])


if __name__ == "__main__":
    main()