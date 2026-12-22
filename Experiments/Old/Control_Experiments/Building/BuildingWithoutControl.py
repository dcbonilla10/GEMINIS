# # GSIWithoutControl.py
#
import matplotlib.pyplot as plt
from Experiments.setupBuilding import system
from MPC.system_utils import clone_system
from Experiments.setupBuilding import system as initial_system


def main():
    system = clone_system(initial_system)

    deltaTime = 3600
    simulation_steps = 851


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

        if system.generatedData(deltaTime)*0.05 > system.StoAC():
            print("Out of storage")

        #system.step(deltaTime)
        try:
            system.step(deltaTime)
        except ValueError as error:
            print(f"Simulation stopped at hour {hour}: {error}")
            break

   #  plt.figure(figsize=(12, 5))
   #  plt.plot(hours, gsi_values, label="GSI")
   #  plt.xlabel("Time (hours)")
   #  plt.ylabel("GSI")
   #  plt.title("GSI evolution without control")
   #  plt.ylim(0, 1)
   #  plt.grid(True)
   #  plt.legend()
   #  #plt.savefig('Plots/GSIWithoutControl.png')
   #  plt.show()
   #  plt.close()
   #
   #  plt.figure(figsize=(12, 5))
   #  plt.plot(hours, wci, label="WCI")
   # # plt.plot(hours, nec, label="NEC")
   #  plt.plot(hours, pue, label="PUE")
   #  plt.plot(hours, ghg, label="GHG")
   # # plt.plot(hours, ew, label="EW")
   #  plt.plot(hours, ede, label="EDE")
   #  plt.xlabel("Time (hours)")
   #  plt.ylabel("Raw Metrics")
   #  plt.title("Dynamic metrics evolution without control")
   #  plt.grid(True)
   #  #plt.ylim(0, 2)
   #  plt.legend()
   #  #plt.savefig('Plots/MetricsWithoutControl.png')
   #  plt.show()
   #  plt.close()
   #
   #  plt.figure(figsize=(12, 5))
   #  plt.plot(hours, icu_net, label="ICU NET")
   #  plt.plot(hours, icu_cpu, label="ICU CPU")
   #  plt.plot(hours, icu_mem, label="ICU MEM")
   #  plt.plot(hours, icu_stor, label="ICU STOR")
   #  plt.xlabel("Time (hours)")
   #  plt.ylabel("Raw ICUs")
   #  plt.title("Dynamic ICUs evolution without control")
   #  plt.grid(True)
   #  plt.ylim(0, 1)
   #  plt.legend()
   #  #plt.savefig('Plots/ICUsWithoutControl.png')
   #  plt.show()
   #  plt.close()
   #
   #  plt.figure(figsize=(12, 5))
   #  plt.plot(hours, wci_norm, label="WCI")
   #  plt.plot(hours, nec_norm, label="NEC")
   #  plt.plot(hours, pue_norm, label="PUE")
   #  plt.plot(hours, ghg_norm, label="GHG")
   #  plt.plot(hours, ew_norm, label="EW")
   #  plt.plot(hours, ede_norm, label="EDE")
   #  plt.plot(hours, icu_net_norm,label="ICU NET")
   #  plt.plot(hours, icu_cpu_norm,label="ICU CPU")
   #  plt.plot(hours, icu_mem_norm,label="ICU MEM")
   #  plt.plot(hours, icu_stor_norm, label="ICU STOR")
   #  plt.xlabel("Time (hours)")
   #  plt.ylabel("Normalized Metrics")
   #  plt.title("Dynamic normalized metrics evolution without control")
   #  plt.ylim(0, 1)
   #  plt.grid(True)
   #  plt.legend()
   #  #plt.savefig('Plots/NormStateWithoutControl.png')
   #  plt.show()
   #  plt.close()

    #print("Initial/final GSI:", gsi_values[0], gsi_values[-1])

    #avGSI = sum(gsi_values)/len(gsi_values)
    return hours, gsi_values

if __name__ == "__main__":
    main()

# from Experiments.setupBuilding import system
#
#
# # ==========================================================
# # Simulation parameters
# # ==========================================================
#
# deltaTime = 3600
# totalHours = 1198
#
# stepHours = deltaTime / 3600
# totalSteps = int(totalHours / stepHours)
#
#
# # ==========================================================
# # History
# # ==========================================================
#
# history = []
#
# capacityViolations = {
#     "ICU_cpu": 0,
#     "ICU_mem": 0,
#     "ICU_net": 0,
#     "ICU_stor": 0
# }
#
# maxValues = {
#     "ICU_cpu": 0,
#     "ICU_mem": 0,
#     "ICU_net": 0,
#     "ICU_stor": 0
# }
#
#
# # ==========================================================
# # Initial state
# # ==========================================================
#
# print()
# print("==========================================================")
# print("BUILDING - NO CONTROL NOMINAL SIMULATION")
# print("==========================================================")
# print(f"Simulation hours: {totalHours}")
# print(f"Delta time: {deltaTime} s")
# print()
#
# print("Initial metrics:")
# print(f"ICU CPU:  {system.ICUCpu():.6f}")
# print(f"ICU MEM:  {system.ICUMem():.6f}")
# print(f"ICU NET:  {system.ICUNet():.6f}")
# print(f"ICU STOR: {system.ICUSto():.6f}")
# print()
#
#
# # ==========================================================
# # Simulation
# # ==========================================================
#
# for step in range(totalSteps):
#
#     hour = step * stepHours
#
#     # Advance system without any control action
#     state, gsi = system.step(deltaTime)
#
#     rawState = system.calculateRawState(deltaTime)
#
#     ICUcpu = rawState["ICU_cpu"]
#     ICUmem = rawState["ICU_mem"]
#     ICUnet = rawState["ICU_net"]
#     ICUstor = rawState["ICU_stor"]
#
#     NEC = rawState["NEC"]
#     PUE = rawState["PUE"]
#     GHG = rawState["GHG"]
#     WCI = rawState["WCI"]
#     EW = rawState["EW"]
#     EDE = rawState["EDE"]
#
#     maxValues["ICU_cpu"] = max(maxValues["ICU_cpu"], ICUcpu)
#     maxValues["ICU_mem"] = max(maxValues["ICU_mem"], ICUmem)
#     maxValues["ICU_net"] = max(maxValues["ICU_net"], ICUnet)
#     maxValues["ICU_stor"] = max(maxValues["ICU_stor"], ICUstor)
#
#     if ICUcpu > 1:
#         capacityViolations["ICU_cpu"] += 1
#
#     if ICUmem > 1:
#         capacityViolations["ICU_mem"] += 1
#
#     if ICUnet > 1:
#         capacityViolations["ICU_net"] += 1
#
#     if ICUstor > 1:
#         capacityViolations["ICU_stor"] += 1
#
#     history.append({
#         "hour": hour,
#         "GSI": gsi,
#         "ICU_cpu": ICUcpu,
#         "ICU_mem": ICUmem,
#         "ICU_net": ICUnet,
#         "ICU_stor": ICUstor,
#         "NEC": NEC,
#         "PUE": PUE,
#         "GHG": GHG,
#         "WCI": WCI,
#         "EW": EW,
#         "EDE": EDE,
#         "usedStorage": system.usedStorage
#     })
#
#     print(
#         f"Hour {hour:5.1f} | "
#         f"GSI={gsi:.6f} | "
#         f"CPU={ICUcpu:.4f} | "
#         f"MEM={ICUmem:.4f} | "
#         f"NET={ICUnet:.4f} | "
#         f"STOR={ICUstor:.4f}"
#     )
#
#
# # ==========================================================
# # Summary
# # ==========================================================
#
# meanGSI = sum(row["GSI"] for row in history) / len(history)
#
# meanICUCpu = sum(row["ICU_cpu"] for row in history) / len(history)
# meanICUMem = sum(row["ICU_mem"] for row in history) / len(history)
# meanICUNet = sum(row["ICU_net"] for row in history) / len(history)
# meanICUStor = sum(row["ICU_stor"] for row in history) / len(history)
#
#
# print()
# print("==========================================================")
# print("FINAL SUMMARY")
# print("==========================================================")
#
# print(f"Mean GSI: {meanGSI:.6f}")
# print()
#
# print(f"Mean ICU CPU:  {meanICUCpu:.6f}")
# print(f"Max ICU CPU:   {maxValues['ICU_cpu']:.6f}")
# print(f"CPU violations: {capacityViolations['ICU_cpu']}")
# print()
#
# print(f"Mean ICU MEM:  {meanICUMem:.6f}")
# print(f"Max ICU MEM:   {maxValues['ICU_mem']:.6f}")
# print(f"MEM violations: {capacityViolations['ICU_mem']}")
# print()
#
# print(f"Mean ICU NET:  {meanICUNet:.6f}")
# print(f"Max ICU NET:   {maxValues['ICU_net']:.6f}")
# print(f"NET violations: {capacityViolations['ICU_net']}")
# print()
#
# print(f"Mean ICU STOR: {meanICUStor:.6f}")
# print(f"Max ICU STOR:  {maxValues['ICU_stor']:.6f}")
# print(f"STOR violations: {capacityViolations['ICU_stor']}")
# print()
#
# print(f"Final used storage: {system.usedStorage:.2f}")
# print()
#
# print("==========================================================")

# from Experiments.setupBuilding import system
# from MPC.control_actions import apply_module_actions
#
#
# # ==========================================================
# # Simulation parameters
# # ==========================================================
#
# deltaTime = 3600
# totalHours = 24
#
# stepHours = deltaTime / 3600
# totalSteps = int(totalHours / stepHours)
#
#
# # ==========================================================
# # Force all modules to active_high
# # ==========================================================
#
# moduleActions = {
#     moduleId: "active_high"
#     for moduleId in system.modules.keys()
# }
#
# apply_module_actions(system, moduleActions)
#
#
# # ==========================================================
# # History
# # ==========================================================
#
# history = []
#
# capacityViolations = {
#     "ICU_cpu": 0,
#     "ICU_mem": 0,
#     "ICU_net": 0,
#     "ICU_stor": 0
# }
#
# maxValues = {
#     "ICU_cpu": 0,
#     "ICU_mem": 0,
#     "ICU_net": 0,
#     "ICU_stor": 0
# }
#
#
# # ==========================================================
# # Initial state after applying active_high
# # ==========================================================
#
# print()
# print("==========================================================")
# print("BUILDING - ACTIVE_HIGH STRESS TEST")
# print("==========================================================")
# print(f"Simulation hours: {totalHours}")
# print(f"Delta time: {deltaTime} s")
# print()
#
# print("Applied actions:")
# for moduleId, actionName in moduleActions.items():
#     print(f"  {moduleId}: {actionName}")
#
# print()
# print("Initial metrics after active_high:")
# print(f"ICU CPU:  {system.ICUCpu():.6f}")
# print(f"ICU MEM:  {system.ICUMem():.6f}")
# print(f"ICU NET:  {system.ICUNet():.6f}")
# print(f"ICU STOR: {system.ICUSto():.6f}")
# print()
#
#
# # ==========================================================
# # Simulation
# # ==========================================================
#
# for step in range(totalSteps):
#
#     hour = step * stepHours
#
#     state, gsi = system.step(deltaTime)
#
#     rawState = system.calculateRawState(deltaTime)
#
#     ICUcpu = rawState["ICU_cpu"]
#     ICUmem = rawState["ICU_mem"]
#     ICUnet = rawState["ICU_net"]
#     ICUstor = rawState["ICU_stor"]
#
#     NEC = rawState["NEC"]
#     PUE = rawState["PUE"]
#     GHG = rawState["GHG"]
#     WCI = rawState["WCI"]
#     EW = rawState["EW"]
#     EDE = rawState["EDE"]
#
#     maxValues["ICU_cpu"] = max(maxValues["ICU_cpu"], ICUcpu)
#     maxValues["ICU_mem"] = max(maxValues["ICU_mem"], ICUmem)
#     maxValues["ICU_net"] = max(maxValues["ICU_net"], ICUnet)
#     maxValues["ICU_stor"] = max(maxValues["ICU_stor"], ICUstor)
#
#     if ICUcpu > 1:
#         capacityViolations["ICU_cpu"] += 1
#
#     if ICUmem > 1:
#         capacityViolations["ICU_mem"] += 1
#
#     if ICUnet > 1:
#         capacityViolations["ICU_net"] += 1
#
#     if ICUstor > 1:
#         capacityViolations["ICU_stor"] += 1
#
#     history.append({
#         "hour": hour,
#         "GSI": gsi,
#         "ICU_cpu": ICUcpu,
#         "ICU_mem": ICUmem,
#         "ICU_net": ICUnet,
#         "ICU_stor": ICUstor,
#         "NEC": NEC,
#         "PUE": PUE,
#         "GHG": GHG,
#         "WCI": WCI,
#         "EW": EW,
#         "EDE": EDE,
#         "usedStorage": system.usedStorage
#     })
#
#     print(
#         f"Hour {hour:5.1f} | "
#         f"GSI={gsi:.6f} | "
#         f"CPU={ICUcpu:.4f} | "
#         f"MEM={ICUmem:.4f} | "
#         f"NET={ICUnet:.4f} | "
#         f"STOR={ICUstor:.4f}"
#     )
#
#
# # ==========================================================
# # Summary
# # ==========================================================
#
# meanGSI = sum(row["GSI"] for row in history) / len(history)
#
# meanICUCpu = sum(row["ICU_cpu"] for row in history) / len(history)
# meanICUMem = sum(row["ICU_mem"] for row in history) / len(history)
# meanICUNet = sum(row["ICU_net"] for row in history) / len(history)
# meanICUStor = sum(row["ICU_stor"] for row in history) / len(history)
#
#
# print()
# print("==========================================================")
# print("FINAL SUMMARY")
# print("==========================================================")
#
# print(f"Mean GSI: {meanGSI:.6f}")
# print()
#
# print(f"Mean ICU CPU:  {meanICUCpu:.6f}")
# print(f"Max ICU CPU:   {maxValues['ICU_cpu']:.6f}")
# print(f"CPU violations: {capacityViolations['ICU_cpu']}")
# print()
#
# print(f"Mean ICU MEM:  {meanICUMem:.6f}")
# print(f"Max ICU MEM:   {maxValues['ICU_mem']:.6f}")
# print(f"MEM violations: {capacityViolations['ICU_mem']}")
# print()
#
# print(f"Mean ICU NET:  {meanICUNet:.6f}")
# print(f"Max ICU NET:   {maxValues['ICU_net']:.6f}")
# print(f"NET violations: {capacityViolations['ICU_net']}")
# print()
#
# print(f"Mean ICU STOR: {meanICUStor:.6f}")
# print(f"Max ICU STOR:  {maxValues['ICU_stor']:.6f}")
# print(f"STOR violations: {capacityViolations['ICU_stor']}")
# print()
#
# print(f"Final used storage: {system.usedStorage:.2f}")
# print()
#
# print("==========================================================")