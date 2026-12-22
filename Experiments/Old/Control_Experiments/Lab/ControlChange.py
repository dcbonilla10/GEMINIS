# GSIWithoutControl.py

import matplotlib.pyplot as plt
from copy import deepcopy
from Experiments.setupLab import baseSystem

def control(system, state):

    if state == "active":
        system.allDevicesOperationalState("active")

    if state == "idle":
        system.allDevicesOperationalState("idle")

    if state == "sleep":
        system.allDevicesOperationalState("sleep")


def main():

    deltaTime = 3600
    simulation_steps = 90
    third = simulation_steps/3
    state = "active"
    system = deepcopy(baseSystem)

    control(system, state)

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

        if hour > simulation_steps:
            break

        if third <= hour <= (third*2) and state != "idle":
            control(system,"idle")
            state = "idle"
        if third*2 <= hour <= (simulation_steps) and state != "sleep":
            control(system,"sleep")
            state = "sleep"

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

#     plt.figure(figsize=(12, 5))
#     plt.plot(hours, gsi_values, label="GSI")
#     plt.xlabel("Time (hours)")
#     plt.ylabel("GSI")
# #    plt.title("GSI evolution A-I-S")
#     plt.ylim(0, 1)
#     plt.grid(True)
#     plt.axvline(third, c ='b', linestyle="--", label="Active → Idle")
#     plt.axvline(third*2, c ='r',  linestyle="--", label="Idle → Sleep")
#     plt.legend()
#     #plt.savefig('Plots/GSIA-I-S.png')
#     plt.show()
#     plt.close()
#
#     plt.figure(figsize=(12, 5))
#     plt.plot(hours, wci, label="WCI")
#    # plt.plot(hours, nec, label="NEC")
#     plt.plot(hours, pue, label="PUE")
#     plt.plot(hours, ghg, label="GHG")
#    # plt.plot(hours, ew, label="EW")
#     plt.plot(hours, ede, label="EDE")
#     plt.xlabel("Time (hours)")
#     plt.ylabel("Raw Metrics")
#    # plt.title("Dynamic metrics evolution A-I-S")
#     plt.grid(True)
#     plt.axvline(third, c ='b', linestyle="--", label="Active → Idle")
#     plt.axvline(third*2, c ='r',  linestyle="--", label="Idle → Sleep")
#     #plt.ylim(0, 2)
#     plt.legend()
#     #plt.savefig('Plots/MetricsA-I-S.png')
#     plt.show()
#     plt.close()
#
#     plt.figure(figsize=(12, 5))
#     plt.plot(hours, nec, label="NEC")
#     plt.plot(hours, ew, label="EW")
#     plt.xlabel("Time (hours)")
#     plt.ylabel("Raw Metrics")
#   #  plt.title("Dynamic metrics evolution A-I-S")
#     plt.grid(True)
#     plt.axvline(third, c ='b', linestyle="--", label="Active → Idle")
#     plt.axvline(third*2, c ='r',  linestyle="--", label="Idle → Sleep")
#     # plt.ylim(0, 2)
#     plt.legend()
#     #plt.savefig('Plots/MetricsA-I-S.png')
#     plt.show()
#     plt.close()
#
#     plt.figure(figsize=(12, 5))
#     plt.plot(hours, icu_net, label="ICU NET")
#     plt.plot(hours, icu_cpu, label="ICU CPU")
#     plt.plot(hours, icu_mem, label="ICU MEM")
#     plt.plot(hours, icu_stor, label="ICU STOR")
#     plt.xlabel("Time (hours)")
#     plt.ylabel("Raw ICUs")
#  #   plt.title("Dynamic ICUs evolution A-I-S")
#     plt.grid(True)
#     plt.axvline(third, c ='b', linestyle="--", label="Active → Idle")
#     plt.axvline(third*2, c ='r',  linestyle="--", label="Idle → Sleep")
#     plt.ylim(0, 1)
#     plt.legend()
#     #plt.savefig('Plots/ICUsA-I-S.png')
#     plt.show()
#     plt.close()
#
#     plt.figure(figsize=(12, 5))
#     plt.plot(hours, wci_norm, label="WCI")
#     plt.plot(hours, nec_norm, label="NEC")
#     plt.plot(hours, pue_norm, label="PUE")
#     plt.plot(hours, ghg_norm, label="GHG")
#     plt.plot(hours, ew_norm, label="EW")
#     plt.plot(hours, ede_norm, label="EDE")
#     plt.plot(hours, icu_net_norm,label="ICU NET")
#     plt.plot(hours, icu_cpu_norm,label="ICU CPU")
#     plt.plot(hours, icu_mem_norm,label="ICU MEM")
#     plt.plot(hours, icu_stor_norm, label="ICU STOR")
#     plt.xlabel("Time (hours)")
#     plt.ylabel("Normalized Metrics")
#  #   plt.title("Dynamic normalized metrics evolution A-I-S")
#     plt.ylim(0, 1)
#     plt.grid(True)
#     plt.axvline(third, c ='b', linestyle="--", label="Active → Idle")
#     plt.axvline(third*2, c ='r',  linestyle="--", label="Idle → Sleep")
#     plt.legend()
#     #plt.savefig('Plots/NormStateA-I-S.png')
#     plt.show()
#     plt.close()

    plt.rcParams.update(
        {"font.size": 12, "axes.titlesize": 13, "axes.labelsize": 12, "xtick.labelsize": 11, "ytick.labelsize": 11,
            "legend.fontsize": 9, })

    fig = plt.figure(figsize=(8.5,8.5), layout="constrained")
    grid = fig.add_gridspec(3, 2, height_ratios=[0.75, 1, 1])

    ax_gsi = fig.add_subplot(grid[0, :])
    ax_raw = fig.add_subplot(grid[1, 0], sharex=ax_gsi)
    ax_nec = fig.add_subplot(grid[1, 1], sharex=ax_gsi)
    ax_icu = fig.add_subplot(grid[2, 0], sharex=ax_gsi)
    ax_norm = fig.add_subplot(grid[2, 1], sharex=ax_gsi)

    ax_gsi.plot(hours, gsi_values, color="C0")
    ax_gsi.set(ylim=(0, 1), ylabel="GSI")

    for label, values in [("WCI (L/h)", wci), ("PUE", pue), ("GHG (kgCo2Eq)", ghg), ("EDE", ede)]:
        ax_raw.plot(hours, values, label=label)
    ax_raw.set(title="Raw sustainability indicators", ylabel="Raw value")
    ax_raw.legend(ncol=2, loc="upper right",bbox_to_anchor=(1, 0.80))

    # NEC y EW tienen unidades distintas y se leen en ejes separados.
    ax_ew = ax_nec.twinx()
    nec_line, = ax_nec.plot(hours, nec, color="C0", label="NEC")
    ew_line, = ax_ew.plot(hours, ew, color="C1", label="EW")
    ax_nec.set(title="Network energy and electronic waste", ylabel="NEC (Wh)")
    ax_ew.set_ylabel("EW (g/year)")
    ax_nec.tick_params(axis="y", labelcolor="C0")
    ax_ew.tick_params(axis="y", labelcolor="C1")
    ax_nec.legend(handles=[nec_line, ew_line], loc="upper right",bbox_to_anchor=(1, 0.90))

    for label, values in [("Network", icu_net), ("CPU", icu_cpu), ("Memory", icu_mem), ("Storage", icu_stor), ]:
        ax_icu.plot(hours, values, label=label)
    ax_icu.set(title="Resource utilization", ylabel="Utilization ratio", xlabel="Time (h)")
    ax_icu.legend(ncol=2)

    normalized = [("WCI", wci_norm), ("NEC", nec_norm), ("PUE", pue_norm), ("GHG", ghg_norm), ("EW", ew_norm),
        ("EDE", ede_norm), ("ICU network", icu_net_norm), ("ICU CPU", icu_cpu_norm), ("ICU memory", icu_mem_norm),
        ("ICU storage", icu_stor_norm), ]
    for label, values in normalized:
        ax_norm.plot(hours, values, label=label)
    ax_norm.set(title="Normalized sustainability indicators", ylim=(0, 1), ylabel="Normalized score",
        xlabel="Time (h)", )
    ax_norm.legend(ncol=2)

    for ax in (ax_gsi, ax_raw, ax_nec, ax_icu, ax_norm):
        ax.axvline(30, color="0.4", linestyle="--", linewidth=0.9)
        ax.axvline(60, color="0.4", linestyle="--", linewidth=0.9)
        ax.grid(axis="y", alpha=0.25)

    ax_gsi.set_xlim(0, 90)
    for midpoint, state in [(15, "Active"), (45, "Idle"), (75, "Sleep")]:
        ax_gsi.text(midpoint, 1.03, state, transform=ax_gsi.get_xaxis_transform(), ha="center", )

    for ax in (ax_gsi, ax_raw, ax_nec):
        ax.tick_params(axis="x", labelbottom=False)

    #output_dir = Path("Experiments/Plots")
    #output_dir.mkdir(parents=True, exist_ok=True)
    #fig.savefig(output_dir / "Lab_Active_Idle_Sleep_90h.pdf", bbox_inches="tight")
    #fig.savefig(output_dir / "Lab_Active_Idle_Sleep_90h.png", dpi=300, bbox_inches="tight")
    plt.show()
    plt.close(fig)
    #print("Initial/final GSI:", gsi_values[0], gsi_values[-1])
    #avGSI = sum(gsi_values)/len(gsi_values)
    #return avGSI
    return gsi_values


if __name__ == "__main__":
    main()
