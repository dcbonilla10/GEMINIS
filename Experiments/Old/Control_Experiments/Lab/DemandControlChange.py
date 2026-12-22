
import matplotlib.pyplot as plt
import statistics
from Experiments.setupLab import baseSystem
from MPC.system_utils import clone_system

def control(system, hour):

    for moduleId in system.modules.keys():
        module = system.getModule(moduleId)
        demand = module.getDemand(hour)
        for moduleDevice in module.getAllModuleDevices():
            if demand == "high":
                moduleDevice.setControl(0,0,"active")
            elif demand == "medium":
                moduleDevice.setControl(0.5,0.5,"idle")
            else:
                moduleDevice.setControl(1,1,"sleep")


def main():

    deltaTime = 3600
    simulation_steps = 48
    system = clone_system(baseSystem)

    hours = []
    wci = []
    wci_max = []
    wci_min = []

    nec = []
    nec_max = []
    nec_min = []

    ghg = []
    ghg_max = []
    ghg_min = []

    pue = []
    pue_max = []

    ew = []
    ew_max = []
    ew_min = []

    ede = []

    icu_net = []
    icu_cpu = []
    icu_mem = []
    icu_stor = []

    wci_norm = []
    nec_norm = []
    ghg_norm = []
    pue_norm = []
    ew_norm = []
    ede_norm = []

    icu_net_norm = []
    icu_cpu_norm = []
    icu_mem_norm = []
    icu_stor_norm = []

    gsi_values = []


    for step in range(simulation_steps + 1):

        hour = step*deltaTime/3600

        if hour > 851:
            break

        control(system, hour%24)

        raw = system.calculateRawState(deltaTime)
        state = system.calculateNormalizedState(deltaTime)
        gsi = system.calculateGSI(state)

        hours.append(hour)
        wci.append(raw["WCI"])
        wci_max.append(system.WCImax)
        wci_min.append(system.WCImin)

        nec.append(raw["NEC"])
        nec_max.append(system.NECmax)
        nec_min.append(system.NECmin)

        ghg.append(raw["GHG"])
        ghg_max.append(system.GHGmax)
        ghg_min.append(system.GHGmin)

        pue.append(raw["PUE"])
        pue_max.append(system.PUEmax)

        ew.append(raw["EW"])
        ew_max.append(system.EWmax)
        ew_min.append(system.EWmin)

        ede.append(raw["EDE"])

        icu_net.append(raw["ICU_net"])
        icu_cpu.append(raw["ICU_cpu"])
        icu_mem.append(raw["ICU_mem"])
        icu_stor.append(raw["ICU_stor"])

        wci_norm.append(state["WCI"])
        nec_norm.append(state["NEC"])
        ghg_norm.append(state["GHG"])
        pue_norm.append(state["PUE"])
        ew_norm.append(state["EW"])
        ede_norm.append(state["EDE"])
        icu_net_norm.append(state["ICU_net"])
        icu_cpu_norm.append(state["ICU_cpu"])
        icu_mem_norm.append(state["ICU_mem"])
        icu_stor_norm.append(state["ICU_stor"])

        gsi_values.append(gsi)

        if system.generatedData(deltaTime)*0.05 > system.StoAC():
            print("Out of storage")

        #system.step(deltaTime)
        try:
            system.step(deltaTime)
        except ValueError as error:
            print(f"Simulation stopped at hour {hour}: {error}")
            break

    plt.figure(figsize=(12, 5))
    plt.plot(hours, gsi_values, label="GSI")
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
   # plt.title("GSI evolution controlling by demand")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.savefig('Plots/GSIDemandControl48.png')
    #plt.show()
    plt.close()

    plt.figure(figsize=(8, 6))
    plt.boxplot(
        gsi_values,
        tick_labels=["Demand Control"],
        showmeans=True,
        whis=(0, 100)
    )

    plt.text(
        1, max(gsi_values),
        f"Max: {max(gsi_values):.6f}\n"
        f"Min: {min(gsi_values):.6f}\n"
        f"Mean: {statistics.mean(gsi_values):.6f}\n"
        f"Med: {statistics.median(gsi_values):.6f}",
        ha="center",
        va="bottom",
        fontsize=10
    )

    plt.ylabel("GSI")
    plt.margins(y=0.30)
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig("Plots/Boxplot_GSIDemandControl48.png", dpi=300)
    #plt.show()
    plt.close()

    # plt.figure(figsize=(12, 5))
    # plt.plot(hours, wci, label="WCI")
    # #plt.plot(hours, nec, label="NEC")
    # plt.plot(hours, pue, label="PUE")
    # plt.plot(hours, ghg, label="GHG")
    # #plt.plot(hours, ew, label="EW")
    # plt.plot(hours, ede, label="EDE")
    # plt.xlabel("Time (hours)")
    # plt.ylabel("Raw Metrics")
    # plt.title("Dynamic metrics evolution demand control")
    # plt.grid(True)
    # #plt.ylim(0, 2)
    # plt.legend()
    # plt.savefig('Plots/MetricsDemand.png')
    # #plt.show()
    # plt.close()
    #
    # plt.figure(figsize=(12, 5))
    # plt.plot(hours, icu_net, label="ICU NET")
    # plt.plot(hours, icu_cpu, label="ICU CPU")
    # plt.plot(hours, icu_mem, label="ICU MEM")
    # plt.plot(hours, icu_stor, label="ICU STOR")
    # plt.xlabel("Time (hours)")
    # plt.ylabel("Raw ICUs")
    # plt.title("Dynamic ICUs evolution demand control")
    # plt.grid(True)
    # plt.ylim(0, 1)
    # plt.legend()
    # plt.savefig('Plots/ICUsDemand.png')
    # #plt.show()
    # plt.close()
    #
    # plt.figure(figsize=(12, 5))
    # plt.plot(hours, wci_norm, label="WCI")
    # plt.plot(hours, nec_norm, label="NEC")
    # plt.plot(hours, pue_norm, label="PUE")
    # plt.plot(hours, ghg_norm, label="GHG")
    # plt.plot(hours, ew_norm, label="EW")
    # plt.plot(hours, ede_norm, label="EDE")
    # plt.plot(hours, icu_net_norm,label="ICU NET")
    # plt.plot(hours, icu_cpu_norm,label="ICU CPU")
    # plt.plot(hours, icu_mem_norm,label="ICU MEM")
    # plt.plot(hours, icu_stor_norm, label="ICU STOR")
    # plt.xlabel("Time (hours)")
    # plt.ylabel("Normalized Metrics")
    # plt.title("Dynamic normalized metrics evolution demand control")
    # plt.ylim(0, 1)
    # plt.grid(True)
    # plt.legend()
    # plt.savefig('Plots/NormStateDemand.png')
    # #plt.show()
    # plt.close()

    #print("Initial/final GSI:", gsi_values[0], gsi_values[-1])
    #avGSI = sum(gsi_values)/len(gsi_values)
    #return avGSI
    return gsi_values

if __name__ == "__main__":
    main()
