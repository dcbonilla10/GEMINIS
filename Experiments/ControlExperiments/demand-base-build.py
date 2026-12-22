from Experiments.setupBuilding import system as baseSystem
import matplotlib.pyplot as plt
from copy import deepcopy
from MPC.Disturbances import generate_energy_disturbances_by_device_type
from MPC.control_actions import apply_action_to_module
from statistics import mean
import csv
from pathlib import Path
from datetime import datetime



def control(system, hour):

    profiles = {
        "high": "active_low",
        "medium": "idle_mid",
        "low": "sleep"
    }

    for moduleId in system.modules.keys():
        module = system.getModule(moduleId)
        demand = module.getDemand(hour)

        apply_action_to_module(
            system=system,
            moduleId=moduleId,
            actionName=profiles[demand]
        )


def main():

    deltaTime = 3600
    simulation_steps = 43800
    evaluation_steps = 1200
    system = deepcopy(baseSystem)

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

    deviceTypeNames = ["SensorA", "SensorB", "SensorC", "camera", "ApA", "ApB", "ServA", "ServB"]
    disturbances = (generate_energy_disturbances_by_device_type(deviceTypeNames=deviceTypeNames, totalSteps=simulation_steps,
                                                    maxVariation=0.10, persistence=0.80, seed=42))

    resultsDirectory = Path(__file__).resolve().parent / "Results"
    resultsDirectory.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    csvPath = resultsDirectory / f"Demand_Build_{stamp}.csv"
    print(f"CSV: {csvPath}")
    with csvPath.open("x", newline="", encoding="utf-8") as csvFile:
        writer = None
        for step in range(evaluation_steps):
            print(step)
            hour = step*deltaTime/3600

            control(system, hour%24)

            energyMultipliers = disturbances[step]

            try:
                state, gsi = system.stepWithEnergyDisturbance(deltaTime=deltaTime, energyMultipliers=energyMultipliers)

                raw = system.calculateRawState(deltaTime=deltaTime, energyMultipliers=energyMultipliers)

            except ValueError as error:
                print(f"Simulation stopped at hour {hour}: {error}")
                break

            except ZeroDivisionError as error:
                print(f"Simulation stopped at hour {hour}: {error}")
                break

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

            row = {"step": step, "hour": hour,
                   "end_hour": hour + deltaTime / 3600, "GSI": gsi,
                   "usedStorage": system.usedStorage}
            row.update({f"raw_{name}": value for name, value in raw.items()})
            row.update({f"normalized_{name}": value for name, value in state.items()})
            row.update({f"disturbance_{name}": value for name, value in energyMultipliers.items()})
            row.update({name: getattr(system, name) for name in (
                "WCImin", "WCImax", "NECmin", "NECmax", "GHGmin", "GHGmax",
                "PUEmax", "EWmin", "EWmax")})
            if writer is None:
                writer = csv.DictWriter(csvFile, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            csvFile.flush()

    print(f"Completed intervals: {len(hours)}")

    plt.rcParams.update(
        {"font.size": 12, "axes.titlesize": 13, "axes.labelsize": 12, "xtick.labelsize": 11, "ytick.labelsize": 11,
         "legend.fontsize": 9, })

    if not gsi_values:
        print("No completed intervals to plot.")
        return gsi_values

    fig = plt.figure(figsize=(8.5, 8.5), layout="constrained")
    grid = fig.add_gridspec(3, 1)

    ax_gsi = fig.add_subplot(grid[0, 0])
    ax_storage = fig.add_subplot(grid[1, 0], sharex=ax_gsi)
    ax_nec = fig.add_subplot(grid[2, 0])

    ax_gsi.plot(hours, gsi_values, color="C0", linewidth=1.2)
    ax_gsi.set(ylabel="GSI", ylim=(0, 1), title="GSI evolution")
    ax_gsi.set_xlim(0, max(hours))
    ax_gsi.tick_params(axis="x", labelbottom=False)

    storage_percent = [value * 100 for value in icu_stor]
    ax_storage.plot(hours, storage_percent, color="C3", linewidth=1.5)
    ax_storage.set(
        title="Storage utilization",
        ylabel="Occupied capacity (%)",
        xlabel="Time (h)",
    )
    ax_storage.set_ylim(bottom=0)

    detail_count = sum(hour < 48 for hour in hours)
    ax_nec.plot(
        hours[:detail_count], nec[:detail_count], color="C0", linewidth=1.5
    )
    ax_nec.set(
        title="Network energy consumption: first 48 h",
        ylabel="NEC (Wh)",
        xlabel="Time (h)",
        xlim=(0, min(48, max(hours))),
    )
    ax_nec.set_xticks(range(0, 49, 6))

    for ax in (ax_gsi, ax_storage, ax_nec):
        ax.grid(axis="y", alpha=0.25)

    plt.show()
    plt.close(fig)

    if gsi_values:
        minimum = min(gsi_values)
        maximum = max(gsi_values)
        average = mean(gsi_values)

        fig, ax = plt.subplots(figsize=(7, 6), layout="constrained")

        ax.boxplot(
            [gsi_values],
            positions=[1],
            widths=0.20,
            whis=(0, 100),
            showmeans=True,
            boxprops={"color": "black", "linewidth": 1.5},
            whiskerprops={"color": "black", "linewidth": 1.5},
            capprops={"color": "black", "linewidth": 1.5},
            medianprops={"color": "darkorange", "linewidth": 1.5},
            meanprops={
                "marker": "o",
                "markerfacecolor": "white",
                "markeredgecolor": "black",
                "markeredgewidth": 1.5,
                "markersize": 9,
            },
        )

        ax.annotate(
            f"Mean = {average:.4f}",
            xy=(1, average),
            xytext=(30, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=13,
        )

        ax.annotate(
            f"Max = {maximum:.4f}",
            xy=(1, maximum),
            xytext=(15, 8),
            textcoords="offset points",
            ha="left",
            va="bottom",
            fontsize=12,
        )

        ax.annotate(
            f"Min = {minimum:.4f}",
            xy=(1, minimum),
            xytext=(15, -8),
            textcoords="offset points",
            ha="left",
            va="top",
            fontsize=12,
        )

        ax.set_xticks([1])
        ax.set_xticklabels(["Demand-based control"], fontsize=13)
        ax.set_ylabel("GSI", fontsize=14)
        ax.tick_params(axis="y", labelsize=12)
        ax.set_xlim(0.6, 1.6)
        ax.margins(y=0.15)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="0.88", linewidth=1)

        plt.show()
        plt.close(fig)

    return gsi_values

if __name__ == "__main__":
    main()
