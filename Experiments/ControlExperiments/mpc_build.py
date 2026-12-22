from Experiments.setupBuilding import system as baseSystem
import matplotlib.pyplot as plt
import csv
from datetime import datetime
from pathlib import Path
from time import perf_counter
from copy import deepcopy
from MPC.Disturbances import generate_energy_disturbances_by_device_type
from MPC.control_actions import apply_module_actions
from MPC.mpc_controller import choose_best_action_horizon_1_spatial_beam
from statistics import mean
from MPC.prediction_error import calculate_metric_errors, update_error_estimate


def main():
    executionStart = perf_counter()
    totalCandidates = 0
    totalPruned = 0
    globalActionsApplied = 0
    moduleActionsApplied = 0
    changedModuleProfiles = 0
    decisionTimes = []
    previousActions = None
    terminationReason = "Configured horizon completed"

    deltaTime = 3600
    simulation_steps = 43800
    CAPACITY_PENALTY_WEIGHT = 100
    QOS_PENALTY_WEIGHT = 50
    BEAM_WIDTH = 10
    system = deepcopy(baseSystem)
    correctableMetrics = ("WCI", "NEC", "PUE", "GHG", "EW")
    errorEstimate = {metric: 0.0 for metric in correctableMetrics}
    errorAlpha = 0.30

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
    nominal_gsi_values = []
    corrected_gsi_values = []

    deviceTypeNames = ["SensorA", "SensorB", "SensorC", "camera", "ApA", "ApB", "ServA", "ServB"]
    disturbances = (
        generate_energy_disturbances_by_device_type(deviceTypeNames=deviceTypeNames, totalSteps=simulation_steps,
                                                    maxVariation=0.10, persistence=0.80, seed=42))

    outputDirectory = Path(__file__).resolve().parent / "Results"
    outputDirectory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    csvPath = outputDirectory / f"MPC_Building_SpatialBeam_{timestamp}.csv"
    print(f"Saving results to: {csvPath}")

    try:
        with csvPath.open("x", newline="", encoding="utf-8") as csvFile:
            writer = None
            for step in range(simulation_steps):
                print(step)
                hour = step * deltaTime / 3600
                if hour >= 1200:
                    break
                errorEstimateUsed = errorEstimate.copy()

                decisionStart = perf_counter()
                try:
                    decision = choose_best_action_horizon_1_spatial_beam(
                        system=system,
                        deltaTime=deltaTime,
                        hour=hour,
                        errorEstimate=errorEstimateUsed,
                        beamWidth=BEAM_WIDTH,
                        capacityPenaltyWeight=CAPACITY_PENALTY_WEIGHT,
                        qosPenaltyWeight=QOS_PENALTY_WEIGHT,
                    )
                except ValueError as error:
                    decisionTimes.append((perf_counter() - decisionStart) * 1000)
                    terminationReason = f"Spatial search stopped at hour {hour}: {error}"
                    print(terminationReason)
                    break
                decision_ms = (perf_counter() - decisionStart) * 1000
                decisionTimes.append(decision_ms)
                totalCandidates += decision["evaluatedCombinations"]
                totalPruned += decision["prunedCombinations"]
                if not decision["bestResult"]["valid"]:
                    terminationReason = (f"No feasible MPC action at hour {hour}: "
                                         f"{decision['bestResult'].get('error')}")
                    print(terminationReason)
                    break
                apply_module_actions(system=system, moduleActions=decision["bestModuleActions"], )
                globalActionsApplied += 1
                moduleActionsApplied += len(decision["bestModuleActions"])
                if previousActions is not None:
                    changedModuleProfiles += sum(action != previousActions[moduleId] for moduleId, action in
                                                 decision["bestModuleActions"].items())
                previousActions = decision["bestModuleActions"].copy()

                energyMultipliers = disturbances[step]

                try:
                    state, gsi = system.stepWithEnergyDisturbance(deltaTime=deltaTime,
                                                                  energyMultipliers=energyMultipliers)

                    raw = system.calculateRawState(deltaTime=deltaTime, energyMultipliers=energyMultipliers)

                except ValueError as error:
                    terminationReason = f"Stopped at hour {hour}: {error}"
                    print(f"Simulation stopped at hour {hour}: {error}")
                    break

                except ZeroDivisionError as error:
                    terminationReason = f"Stopped at hour {hour}: {error}"
                    print(f"Simulation stopped at hour {hour}: {error}")
                    break

                nominalPrediction = decision["bestResult"]["rawPrediction"]
                currentErrors = calculate_metric_errors(
                    predictedMetrics={metric: nominalPrediction[metric] for metric in correctableMetrics},
                    observedMetrics={metric: raw[metric] for metric in correctableMetrics})
                errorEstimate = update_error_estimate(previousEstimate=errorEstimateUsed, currentErrors=currentErrors,
                    alpha=errorAlpha)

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
                nominal_gsi_values.append(decision["bestResult"]["nominalGSI"])
                corrected_gsi_values.append(decision["bestResult"]["correctedGSI"])

                row = {"cumulative_candidates": totalCandidates, "global_actions_applied": globalActionsApplied,
                    "module_actions_applied": moduleActionsApplied, "changed_module_profiles": changedModuleProfiles,
                    "elapsed_execution_s": perf_counter() - executionStart, "step": step, "hour": hour,
                    "end_hour": hour + deltaTime / 3600, "deltaTime": deltaTime, "GSI": gsi, "decision_ms": decision_ms,
                    "predicted_cost": decision["bestResult"]["cost"], "predicted_GSI": decision["bestResult"]["gsi"],
                    "nominal_predicted_GSI": decision["bestResult"]["nominalGSI"],
                    "corrected_predicted_GSI": decision["bestResult"]["correctedGSI"],
                    "predicted_capacity_penalty": decision["bestResult"]["capacityPenalty"],
                    "predicted_qos_penalty": decision["bestResult"]["qosPenalty"],
                    "evaluated_combinations": decision["evaluatedCombinations"], }
                row["beam_width"] = BEAM_WIDTH
                row["pruned_combinations"] = decision["prunedCombinations"]
                row["cumulative_pruned"] = totalPruned
                row["final_beam_size"] = decision["finalBeamSize"]
                row["module_order"] = "|".join(decision["moduleOrder"])
                row.update({f"raw_{name}": value for name, value in raw.items()})
                row.update({f"normalized_{name}": value for name, value in state.items()})
                for name in ("WCImin", "WCImax", "NECmin", "NECmax", "CEmin", "CEmax", "GHGmin", "GHGmax", "PUEmax",
                             "EWmin", "EWmax"):
                    row[name] = getattr(system, name)
                for moduleId, action in decision["bestModuleActions"].items():
                    row[f"action_{moduleId}"] = action
                    row[f"demand_{moduleId}"] = system.modules[moduleId].getDemand(hour)
                for name, value in energyMultipliers.items():
                    row[f"disturbance_{name}"] = value
                for moduleId, module in system.modules.items():
                    for groupId, group in module.moduleDevices.items():
                        prefix = f"group_{moduleId}_{groupId}"
                        row[f"{prefix}_lifetime"] = group.remainingLifetime
                        row[f"{prefix}_state"] = group.operationalState
                        row[f"{prefix}_SR"] = group.currentSR
                        row[f"{prefix}_TR"] = group.currentTR
                for groupId, group in system.sharedDevices.items():
                    row[f"shared_{groupId}_lifetime"] = group.remainingLifetime

                row["errorAlpha"] = errorAlpha
                for metric in correctableMetrics:
                    row[f"nominal_prediction_{metric}"] = nominalPrediction[metric]
                    row[f"corrected_prediction_{metric}"] = (decision["bestResult"]["correctedRawPrediction"][metric])
                    row[f"relative_error_{metric}"] = currentErrors[metric]
                    row[f"error_estimate_used_{metric}"] = errorEstimateUsed[metric]
                    row[f"error_estimate_next_{metric}"] = errorEstimate[metric]

                if writer is None:
                    writer = csv.DictWriter(csvFile, fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                csvFile.flush()



    except KeyboardInterrupt:
        terminationReason = "Interrupted by user"
        print(terminationReason)
    except Exception as error:
        terminationReason = f"{type(error).__name__}: {error}"
        raise
    finally:
        totalExecutionSeconds = perf_counter() - executionStart
        summary = {"completed_intervals": len(gsi_values), "total_candidates_evaluated": totalCandidates,
            "global_actions_applied": globalActionsApplied, "module_actions_applied": moduleActionsApplied,
            "changed_module_profiles_after_first_action": changedModuleProfiles,
            "total_decision_time_s": sum(decisionTimes) / 1000,
            "mean_decision_ms": mean(decisionTimes) if decisionTimes else 0,
            "max_decision_ms": max(decisionTimes, default=0), "total_execution_s": totalExecutionSeconds,
            "termination_reason": terminationReason, }
        summary["beam_width"] = BEAM_WIDTH
        summary["total_pruned_candidates"] = totalPruned
        summary["candidate_count_scope"] = "Successful full proxy evaluations in completed searches"
        summaryPath = csvPath.with_name(csvPath.stem + "_summary.csv")
        with summaryPath.open("x", newline="", encoding="utf-8") as summaryFile:
            summaryWriter = csv.DictWriter(summaryFile, fieldnames=list(summary))
            summaryWriter.writeheader()
            summaryWriter.writerow(summary)
        print("\nExecution statistics")
        for name, value in summary.items():
            print(f"{name}: {value}")
        print(f"Summary saved to: {summaryPath}")

    if not hours:
        print("No completed intervals to plot.")
        return gsi_values

    plt.rcParams.update(
        {"font.size": 12, "axes.titlesize": 13, "axes.labelsize": 12, "xtick.labelsize": 11, "ytick.labelsize": 11,
         "legend.fontsize": 9, })

    fig = plt.figure(figsize=(8.5, 8.5), layout="constrained")
    grid = fig.add_gridspec(3, 1)

    ax_gsi = fig.add_subplot(grid[0, 0])
    ax_storage = fig.add_subplot(grid[1, 0], sharex=ax_gsi)
    ax_nec = fig.add_subplot(grid[2, 0])

    ax_gsi.plot(hours, gsi_values, color="C0", linewidth=1.2)
    ax_gsi.set(title="GSI evolution", ylabel="GSI", ylim=(0, 1))
    ax_gsi.set_xlim(0, max(hours))
    ax_gsi.tick_params(axis="x", labelbottom=False)

    storage_percent = [value * 100 for value in icu_stor]
    ax_storage.plot(hours, storage_percent, color="C3", linewidth=1.5)
    ax_storage.set(title="Storage utilization", ylabel="Occupied capacity (%)", xlabel="Time (h)", )
    ax_storage.set_ylim(bottom=0)

    detail_count = sum(hour < 48 for hour in hours)
    ax_nec.plot(hours[:detail_count], nec[:detail_count], color="C0", linewidth=1.5)
    ax_nec.set(title="Network energy consumption: first 48 h", ylabel="NEC (Wh)", xlabel="Time (h)",
        xlim=(0, min(48, max(hours))), )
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

        ax.boxplot([gsi_values], positions=[1], widths=0.20, whis=(0, 100), showmeans=True,
            boxprops={"color": "black", "linewidth": 1.5}, whiskerprops={"color": "black", "linewidth": 1.5},
            capprops={"color": "black", "linewidth": 1.5}, medianprops={"color": "darkorange", "linewidth": 1.5},
            meanprops={"marker": "o", "markerfacecolor": "white", "markeredgecolor": "black", "markeredgewidth": 1.5,
                "markersize": 9, }, )

        ax.annotate(f"Mean = {average:.4f}", xy=(1, average), xytext=(30, 0), textcoords="offset points", ha="left",
            va="center", fontsize=13, )

        ax.annotate(f"Max = {maximum:.4f}", xy=(1, maximum), xytext=(15, 8), textcoords="offset points", ha="left",
            va="bottom", fontsize=12, )

        ax.annotate(f"Min = {minimum:.4f}", xy=(1, minimum), xytext=(15, -8), textcoords="offset points", ha="left",
            va="top", fontsize=12, )

        ax.set_xticks([1])
        ax.set_xticklabels(["MPC H1 Spatial Beam Search"], fontsize=13)
        ax.set_ylabel("GSI", fontsize=14)
        ax.tick_params(axis="y", labelsize=12)
        ax.set_xlim(0.6, 1.6)
        ax.margins(y=0.15)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="0.88", linewidth=1)

        plt.show()
        plt.close(fig)

    # Both forecasts correspond to the same selected action and interval.
    nominal_errors = [predicted - observed for predicted, observed in zip(nominal_gsi_values, gsi_values)]
    corrected_errors = [predicted - observed for predicted, observed in zip(corrected_gsi_values, gsi_values)]
    nominal_mae = mean(abs(error) for error in nominal_errors)
    corrected_mae = mean(abs(error) for error in corrected_errors)
    nominal_rmse = mean(error ** 2 for error in nominal_errors) ** 0.5
    corrected_rmse = mean(error ** 2 for error in corrected_errors) ** 0.5

    print(f"Nominal GSI prediction: MAE={nominal_mae:.6f}, RMSE={nominal_rmse:.6f}")
    print(f"Corrected GSI prediction: MAE={corrected_mae:.6f}, RMSE={corrected_rmse:.6f}")

    fig, axes = plt.subplots(2, 1, figsize=(8.5, 7), layout="constrained")
    for ax in axes:
        ax.plot(hours, gsi_values, label="Observed GSI", color="black", linewidth=1.5)
        ax.plot(hours, nominal_gsi_values, label="Nominal prediction", color="C1", linestyle="-", linewidth=1.1)
        ax.plot(hours, corrected_gsi_values, label="Corrected prediction", color="C0", linestyle="-", linewidth=1.4)
        ax.set_ylabel("GSI")
        ax.set_xlabel("Time (h)")
        ax.grid(axis="y", alpha=0.25)

    axes[0].set_title("GSI prediction over the evaluation horizon")
    axes[0].set_xlim(0, max(hours))
    axes[0].legend(loc="best")
    axes[1].set_title("GSI prediction: first 48 h")
    axes[1].set_xlim(0, min(48, max(hours)))

    plt.show()
    plt.close(fig)

    return gsi_values


if __name__ == "__main__":
    main()

