# GSIWithoutControl.py

import matplotlib.pyplot as plt
from Experiments.setupLab import baseSystem
from MPC.system_utils import clone_system


def main():
    deltaTime = 3600
    simulation_steps = 851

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
    flag = False

    for step in range(simulation_steps + 1):

        hour = step*deltaTime/3600

        raw = system.calculateRawState(deltaTime)
        if not flag:
            print(system.NetPC())
            print(system.TotalTraffic())
            flag = True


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

        if system.generatedData(deltaTime) > system.StoAC():
            print("Out of storage")

        #system.step(deltaTime)
        try:
            system.step(deltaTime)
        except ValueError as error:
            print(f"Simulation stopped at hour {hour}: {error}")
            break

    return hours, gsi_values

if __name__ == "__main__":
    main()
