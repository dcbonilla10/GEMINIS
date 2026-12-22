import argparse
import csv
import hashlib
import inspect
import json
import math
import os
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from statistics import mean
from time import perf_counter

import matplotlib.pyplot as plt

from Experiments.setupBuilding import system as baseSystem
from MPC.control_actions import apply_module_actions
from MPC.Disturbances import generate_energy_disturbances_by_device_type
from MPC.mpc_controller import choose_best_action_horizon_1_spatial_beam
from MPC.mpc_objective import REQUIRED_SERVICE, SERVICE_LEVEL
from MPC.prediction_error import calculate_metric_errors, update_error_estimate
from Scalability.ScalabilityAssessment import create_deployment_branches, get_pareto_front, scalability_analysis

# Experiment configuration: hours coincide with step boundaries.
CONFIG = {
    "total_hours": 1500,
    "mpc_hour": 360,
    "analysis_hour": 600,
    "deployment_hour": 720,
    "readiness_hours": 120,
    "minimum_gsi": 0.40,
    "delta_time": 3600,
    "beam_width": 10,
    "error_alpha": 0.30,
    "disturbance_steps": 43800,
    "max_variation": 0.10,
    "persistence": 0.80,
    "seed": 42,
    "checkpoint_every": 12,
    "selected_modules": ["ENV4", "OCC_New", "HVAC3"],
    "device_types": ["SensorA", "SensorB", "SensorC", "camera", "ApA", "ApB", "ServA", "ServB"],
}
CORRECTABLE = ("WCI", "NEC", "PUE", "GHG", "EW")
LABELS = {
    "no_intervention": "No intervention",
    "mpc_no_deployment": "MPC without deployment",
    "mpc_deployment": "MPC and selected deployment",
}


def replicate_module(original, module_id):
    module = deepcopy(original)
    module.moduleId = module_id
    module.moduleName = f"{original.moduleName} replica"
    for group in module.moduleDevices.values():
        group.moduleId = module_id
        group.remainingLifetime = group.deviceType.lifespanMax
    return module


def build_candidates(system):
    return [replicate_module(system.getModule(source), target) for source, target in (
        ("ENV3", "ENV4"), ("OCC", "OCC_New"), ("HVAC2", "HVAC3"), ("CAM2", "CAM3"))]


def groups(system):
    for mid, module in system.modules.items():
        for gid, group in module.moduleDevices.items():
            yield f"{mid}/{gid}", group
    for gid, group in system.sharedDevices.items():
        yield f"shared/{gid}", group


def group_record(system):
    return {key: {"remaining_lifetime_years": g.remainingLifetime,
                  "quantity": g.quantity, "device_type": g.deviceType.deviceName,
                  "operational_state": g.operationalState,
                  "SR": g.currentSR, "TR": g.currentTR,
                  "activity_factor": g.getZ(system.wSR, system.wTR, system.wOS)}
            for key, g in groups(system)}


def model_signature():
    root = Path(inspect.getfile(type(baseSystem))).resolve().parent.parent
    paths = []
    for directory in ("Deployment", "MPC"):
        paths.extend((root / directory).glob("*.py"))
    paths.append(Path(inspect.getfile(scalability_analysis)).resolve())
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(set(paths))}


def assess(system, delta_time, multipliers):
    raw = system.calculateRawState(delta_time, multipliers)
    normalized = system.normalizeRawState(raw, delta_time)
    return raw, normalized, system.calculateGSI(normalized)


def analyze_observed_snapshot(snapshot, candidates, delta_time, observed_multipliers):
    # Reuse the implemented admission/capacity analysis. Reassess its feasible
    # alternatives under the SAME latest observed energy context, then rebuild
    # the front. This is an immediate assessment, not a forecast of disturbances.
    results = scalability_analysis(snapshot, candidates, delta_time)
    for scenario in results["scenarios"]:
        if scenario["feasible"]:
            try:
                raw, normalized, gsi = assess(scenario["system"], delta_time, observed_multipliers)
                scenario.update(raw=raw, normalized=normalized, GSI=gsi)
            except (ValueError, ZeroDivisionError) as error:
                scenario.update(feasible=False, errors=[str(error)], raw=None, normalized=None, GSI=None)
    results["paretoFront"] = get_pareto_front(results["scenarios"])
    return results


def new_track(system):
    return {"system": deepcopy(system), "hour": 0, "rows": [], "alive": True,
            "termination": None, "errors": {key: 0.0 for key in CORRECTABLE}}


def event(state, name, hour, **details):
    state["events"].append({"event": name, "hour": hour, **details})
    print(f"EVENT | {hour} h | {name}", flush=True)


def advance(track, controlled, cfg, disturbances):
    hour = track["hour"]
    trial = deepcopy(track["system"])
    multipliers = disturbances[hour]
    decision, actions = None, {}
    error_used = track["errors"].copy()
    decision_seconds = 0.0
    try:
        if controlled:
            started = perf_counter()
            decision = choose_best_action_horizon_1_spatial_beam(
                system=trial, deltaTime=cfg["delta_time"], hour=hour,
                errorEstimate=error_used, beamWidth=cfg["beam_width"])
            decision_seconds = perf_counter() - started
            if not decision["bestResult"]["valid"]:
                raise ValueError("MPC returned an invalid decision")
            actions = decision["bestModuleActions"]
            apply_module_actions(trial, actions)
        # Log the post-action state too: an endpoint average cannot hide a jump
        # below the target. This observed value is not supplied to MPC beforehand.
        _, _, instant_gsi = assess(trial, cfg["delta_time"], multipliers)
        normalized, gsi = trial.stepWithEnergyDisturbance(cfg["delta_time"], multipliers)
        raw = trial.calculateRawState(cfg["delta_time"], multipliers)
        row = {"hour": hour, "end_hour": hour + 1, "GSI": gsi,
               "post_action_GSI": instant_gsi,
               "minimum_sampled_GSI": min(gsi, instant_gsi),
               "controlled": controlled, "decision_ms": decision_seconds * 1000,
               "candidates_evaluated": decision["evaluatedCombinations"] if decision else 0,
               "pruned_combinations": decision["prunedCombinations"] if decision else 0,
               "actions": actions, "groups": group_record(trial),
               "qos_violations": sum(SERVICE_LEVEL[a] < REQUIRED_SERVICE[trial.modules[mid].getDemand(hour)]
                                     for mid, a in actions.items()) if controlled else None,
               "threshold_violation": min(gsi, instant_gsi) < cfg["minimum_gsi"],
               "capacity_violation": any(raw[k] > 1 for k in ("ICU_cpu", "ICU_mem", "ICU_stor", "ICU_net")),
               "provided_storage_bytes": trial.StoPC(),
               "provided_cpu": trial.CpuPC(), "provided_memory_bytes": trial.MemPC()}
        row.update({f"raw_{key}": value for key, value in raw.items()})
        row.update({f"normalized_{key}": value for key, value in normalized.items()})
        row.update({f"disturbance_{key}": value for key, value in multipliers.items()})
        row.update({key: getattr(trial, key) for key in (
            "WCImin", "WCImax", "NECmin", "NECmax", "CEmin", "CEmax",
            "GHGmin", "GHGmax", "PUEmax", "EWmin", "EWmax")})
        if controlled:
            prediction = decision["bestResult"]
            nominal_raw = {key: prediction["rawPrediction"][key] for key in CORRECTABLE}
            current_errors = calculate_metric_errors(nominal_raw, {key: raw[key] for key in CORRECTABLE})
            updated_errors = update_error_estimate(error_used, current_errors, cfg["error_alpha"])
            row["nominal_predicted_GSI"] = prediction["nominalGSI"]
            row["corrected_predicted_GSI"] = prediction["correctedGSI"]
            for key in CORRECTABLE:
                row[f"nominal_prediction_{key}"] = nominal_raw[key]
                row[f"corrected_prediction_{key}"] = prediction["correctedRawPrediction"][key]
                row[f"relative_error_{key}"] = current_errors[key]
                row[f"error_estimate_used_{key}"] = error_used[key]
                row[f"error_estimate_next_{key}"] = updated_errors[key]
        else:
            updated_errors = error_used
        previous = track["rows"][-1] if track["rows"] else {}
        row["energy_cumulative_kWh"] = previous.get("energy_cumulative_kWh", 0) + (raw["NEC"] + raw["CE"]) / 1000
        row["GHG_cumulative_kgCO2eq"] = previous.get("GHG_cumulative_kgCO2eq", 0) + raw["GHG"]
    except (ValueError, ZeroDivisionError) as error:
        track["alive"] = False
        track["termination"] = f"Stopped before completing {hour}–{hour + 1} h: {error}"
        print(track["termination"], flush=True)
        return False
    # Commit only after all calculations succeed; failed steps retain last valid state.
    track["system"] = trial
    track["errors"] = updated_errors
    track["hour"] = hour + 1
    track["rows"].append(row)
    return True


def atomic_write(path, contents, binary=False):
    temporary = path.with_name(path.name + ".tmp")
    if binary:
        with temporary.open("wb") as handle:
            pickle.dump(contents, handle, protocol=pickle.HIGHEST_PROTOCOL)
            handle.flush()
            os.fsync(handle.fileno())
    else:
        temporary.write_text(json.dumps(contents, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)


def export_results(state, directory):
    atomic_write(directory / "events.json", state["events"])
    analysis = state["analysis"]
    if analysis.get("results") is not None:
        front = {tuple(s["selectedModules"]) for s in analysis["results"]["paretoFront"]}
        report = {"snapshot_hour": analysis["hour"],
                  "energy_context": "latest completed interval; no future disturbances",
                  "observed_multipliers": analysis["multipliers"],
                  "scenarios": [{**{k: v for k, v in s.items() if k != "system"},
                                 "pareto": tuple(s["selectedModules"]) in front,
                                 "meets_gsi_target": s["feasible"] and s["GSI"] >= state["config"]["minimum_gsi"]}
                                for s in analysis["results"]["scenarios"]]}
        atomic_write(directory / "deployment_analysis.json", report)
    for name in LABELS:
        track = state["tracks"].get(name)
        if track is None:
            continue
        rows = track["rows"]
        fields = list(dict.fromkeys(key for row in rows for key in row))
        if not fields:
            continue
        path = directory / f"{name}.csv"
        temporary = path.with_name(path.name + ".tmp")
        with temporary.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows({key: json.dumps(value) if isinstance(value, (dict, list)) else value
                             for key, value in row.items()} for row in rows)
        os.replace(temporary, path)
    summaries = {}
    for name, track in state["tracks"].items():
        rows = track["rows"]
        if not rows:
            continue
        control_rows = [r for r in rows if r["controlled"]]
        summaries[name] = {"completed_intervals": len(rows), "last_completed_hour": track["hour"],
                           "termination": track["termination"],
                           "mean_GSI": mean(r["GSI"] for r in rows),
                           "minimum_GSI": min(r["GSI"] for r in rows),
                           "energy_total_kWh": rows[-1]["energy_cumulative_kWh"],
                           "GHG_total_kgCO2eq": rows[-1]["GHG_cumulative_kgCO2eq"],
                           "storage_final_percent": 100 * rows[-1]["raw_ICU_stor"],
                           "controlled_intervals_below_target": sum(r["threshold_violation"] for r in control_rows),
                           "qos_violations_during_control": sum(r["qos_violations"] for r in control_rows),
                           "decision_time_s": sum(r["decision_ms"] for r in rows) / 1000,
                           "candidates_evaluated": sum(r["candidates_evaluated"] for r in rows)}
        if control_rows:
            for kind, key in (("nominal", "nominal_predicted_GSI"), ("corrected", "corrected_predicted_GSI")):
                residuals = [r[key] - r["GSI"] for r in control_rows]
                summaries[name][kind + "_GSI_MAE"] = mean(abs(v) for v in residuals)
                summaries[name][kind + "_GSI_RMSE"] = math.sqrt(mean(v * v for v in residuals))
    atomic_write(directory / "summary.json", {"trajectories": summaries,
                 "deployment_status": state["deployment_status"], "stage": state["stage"]})
    comparisons = {}
    for title, left, right, start in (
        ("effect_of_control", "no_intervention", "mpc_no_deployment", state["config"]["mpc_hour"]),
        ("effect_of_deployment", "mpc_no_deployment", "mpc_deployment", state["config"]["deployment_hour"]),
    ):
        if left not in state["tracks"] or right not in state["tracks"]:
            continue
        a = {r["hour"]: r for r in state["tracks"][left]["rows"] if r["hour"] >= start}
        b = {r["hour"]: r for r in state["tracks"][right]["rows"] if r["hour"] >= start}
        common = sorted(a.keys() & b.keys())
        if not common:
            continue
        values = {}
        for label, mapping in ((left, a), (right, b)):
            rr = [mapping[h] for h in common]
            values[label] = {
                "mean_GSI": mean(r["GSI"] for r in rr),
                "minimum_sampled_GSI": min(r["minimum_sampled_GSI"] for r in rr),
                "energy_kWh": sum(r["raw_NEC"] + r["raw_CE"] for r in rr) / 1000,
                "GHG_kgCO2eq": sum(r["raw_GHG"] for r in rr),
                "mean_NEC_Wh": mean(r["raw_NEC"] for r in rr),
                "mean_CE_Wh": mean(r["raw_CE"] for r in rr),
                "final_storage_percent": 100 * rr[-1]["raw_ICU_stor"],
                "sampled_intervals_below_target": sum(r["threshold_violation"] for r in rr)}
            all_rows = {r["hour"]: r for r in state["tracks"][label]["rows"]}
            starting_groups = all_rows[common[0] - 1]["groups"] if common[0] else state["original_groups"]
            ending_groups = rr[-1]["groups"]
            values[label]["original_group_lifetime_loss_h"] = {
                group: (starting_groups[group]["remaining_lifetime_years"]
                        - ending_groups[group]["remaining_lifetime_years"]) * 365 * 24
                for group in state["original_groups"]}
        comparisons[title] = {"first_hour": common[0], "last_end_hour": common[-1] + 1,
                              "intervals": len(common), "values": values}
    atomic_write(directory / "common_period_comparisons.json", comparisons)


def checkpoint(state, directory, export=False):
    atomic_write(directory / "checkpoint.pkl", state, binary=True)
    if export:
        export_results(state, directory)


def initial_state(cfg, disturbances):
    if cfg["delta_time"] != 3600:
        raise ValueError("This experiment records one-hour steps; keep delta_time=3600")
    if not 0 < cfg["mpc_hour"] < cfg["analysis_hour"] < cfg["deployment_hour"] < cfg["total_hours"] <= cfg["disturbance_steps"]:
        raise ValueError("Require 0 < MPC hour < analysis hour < deployment hour < total hours <= disturbance steps")
    if not 0 < cfg["readiness_hours"] <= cfg["analysis_hour"] - cfg["mpc_hour"]:
        raise ValueError("Readiness window must fit inside the controlled observation period")
    probe = deepcopy(baseSystem)
    before = probe.usedStorage
    generated = probe.generatedData(cfg["delta_time"])
    probe.updateUsedStorage(cfg["delta_time"])
    if before != 0 or not math.isclose(probe.usedStorage - before, generated * 0.05, rel_tol=1e-9, abs_tol=1e-3):
        raise ValueError("Configure setupBuilding with empty storage and retention 0.05 before running; the script does not change that policy")
    initial = deepcopy(baseSystem)
    raw, normalized, gsi = assess(initial, cfg["delta_time"], disturbances[0])
    state = {"config": cfg, "stage": "initial", "tracks": {"initial": new_track(baseSystem)},
             "candidates": build_candidates(baseSystem), "events": [],
             "analysis": {"requested": False, "snapshot": None, "results": None},
             "original_groups": group_record(baseSystem), "model_signature": model_signature(),
             "deployment_status": "not_attempted", "physical_mpc_decisions": 0}
    event(state, "initial_assessment", 0, GSI=gsi, raw=raw, normalized=normalized)
    return state


def ensure_analysis_future(state, executor, pending):
    analysis = state["analysis"]
    if analysis.get("snapshot") is not None and analysis["results"] is None and pending is None:
        pending = executor.submit(analyze_observed_snapshot,
                                 deepcopy(analysis["snapshot"]), deepcopy(state["candidates"]),
                                 state["config"]["delta_time"], deepcopy(analysis["multipliers"]))
    return pending


def collect_analysis(state, pending, wait=False):
    if pending is not None and (wait or pending.done()):
        try:
            state["analysis"]["results"] = pending.result()
            event(state, "analysis_completed", state["tracks"]["controlled"]["hour"],
                  snapshot_hour=state["analysis"]["hour"],
                  pareto_selections=[s["selectedModules"] for s in pending.result()["paretoFront"]])
        except Exception as error:
            state["analysis"]["failure"] = str(error)
            state["analysis"]["snapshot"] = None
            event(state, "analysis_failed", state["tracks"]["controlled"]["hour"], error=str(error))
        return None
    return pending


def attempt_deployment(state, disturbances):
    cfg = state["config"]
    current = state["tracks"]["controlled"]
    state["tracks"]["mpc_no_deployment"] = deepcopy(current)
    state["tracks"]["mpc_deployment"] = deepcopy(current)
    report = state["analysis"].get("results")
    chosen = next((s for s in report["paretoFront"]
                   if set(s["selectedModules"]) == set(cfg["selected_modules"])), None) if report else None
    reason = None
    admission = None
    if chosen is None:
        reason = "No available Pareto alternative matches the administrator's selected modules"
    else:
        try:
            branch = create_deployment_branches(current["system"], state["candidates"], [chosen],
                                                cfg["delta_time"], current["hour"])[0]
            if not branch["feasible"]:
                reason = "; ".join(branch["errors"])
            else:
                # The administrator knows the latest measurement, not the next realization.
                observed = disturbances[current["hour"] - 1]
                raw, normalized, gsi = assess(branch["system"], cfg["delta_time"], observed)
                admission = {"GSI": gsi, "raw": raw, "normalized": normalized,
                             "observed_interval": current["hour"] - 1}
                if gsi < cfg["minimum_gsi"]:
                    reason = f"Immediate observed-context GSI {gsi:.6f} is below {cfg['minimum_gsi']}"
                else:
                    state["tracks"]["mpc_deployment"]["system"] = branch["system"]
        except (ValueError, ZeroDivisionError) as error:
            reason = str(error)
    state["deployment_status"] = "rejected" if reason else "admitted"
    event(state, "deployment_" + state["deployment_status"], current["hour"],
          selected_modules=cfg["selected_modules"], reason=reason, assessment=admission,
          error_estimate_inherited=current["errors"].copy())


def run_experiment(state, directory, disturbances):
    cfg = state["config"]
    pending = None
    with ThreadPoolExecutor(max_workers=1) as executor:
        while state["stage"] != "complete":
            stage = state["stage"]
            if stage == "initial":
                name, target, controlled = "initial", cfg["mpc_hour"], False
            elif stage == "uncontrolled":
                name, target, controlled = "no_intervention", cfg["total_hours"], False
            elif stage == "controlled_predeployment":
                name, target, controlled = "controlled", cfg["deployment_hour"], True
            elif stage == "mpc_no_deployment":
                name, target, controlled = "mpc_no_deployment", cfg["total_hours"], True
            else:
                name, target, controlled = "mpc_deployment", cfg["total_hours"], True
            track = state["tracks"][name]

            if stage == "controlled_predeployment":
                analysis = state["analysis"]
                if track["hour"] == cfg["analysis_hour"] and not analysis["requested"]:
                    analysis["requested"] = True
                    recent = [r for r in track["rows"]
                              if cfg["analysis_hour"] - cfg["readiness_hours"] <= r["hour"] < cfg["analysis_hour"]]
                    ready = len(recent) == cfg["readiness_hours"] and all(
                        r["controlled"] and not r["threshold_violation"] for r in recent)
                    if ready:
                        analysis.update(snapshot=deepcopy(track["system"]), hour=track["hour"],
                                        multipliers=deepcopy(disturbances[track["hour"] - 1]))
                        event(state, "analysis_requested", track["hour"], readiness_hours=cfg["readiness_hours"])
                    else:
                        event(state, "expansion_deferred", track["hour"],
                              reason="The preceding observation window does not continuously meet the sampled GSI target")
                    checkpoint(state, directory, export=True)
                pending = ensure_analysis_future(state, executor, pending)
                pending = collect_analysis(state, pending)

            if track["alive"] and track["hour"] < target:
                ok = advance(track, controlled, cfg, disturbances)
                if controlled:
                    state["physical_mpc_decisions"] += int(ok)
                if track["hour"] % cfg["checkpoint_every"] == 0 or not ok:
                    checkpoint(state, directory)
                if track["hour"] % 24 == 0 or not ok:
                    print(f"{name}: {track['hour']}/{target} h", flush=True)
                    export_results(state, directory)
                continue

            if stage == "initial":
                if not track["alive"]:
                    state["tracks"]["no_intervention"] = deepcopy(track)
                    state["stage"] = "complete"
                else:
                    state["tracks"]["no_intervention"] = deepcopy(track)
                    state["tracks"]["controlled"] = deepcopy(track)
                    event(state, "mpc_activation", track["hour"],
                          observed_GSI=track["rows"][-1]["GSI"], beam_width=cfg["beam_width"])
                    state["stage"] = "uncontrolled"
            elif stage == "uncontrolled":
                state["stage"] = "controlled_predeployment"
            elif stage == "controlled_predeployment":
                if not track["alive"]:
                    state["tracks"]["mpc_no_deployment"] = deepcopy(track)
                    state["tracks"]["mpc_deployment"] = deepcopy(track)
                    state["deployment_status"] = "not_reached"
                    state["stage"] = "complete"
                else:
                    # Normally finished long before this boundary. Wait here if necessary
                    # to retain a reproducible decision hour, rather than changing its date.
                    pending = collect_analysis(state, pending, wait=True)
                    attempt_deployment(state, disturbances)
                    state["stage"] = "mpc_no_deployment"
            elif stage == "mpc_no_deployment":
                if state["deployment_status"] != "admitted":
                    # No new services were admitted: avoid an identical second MPC run.
                    state["tracks"]["mpc_deployment"] = deepcopy(track)
                    state["stage"] = "complete"
                else:
                    state["stage"] = "mpc_deployment"
            else:
                state["stage"] = "complete"
            checkpoint(state, directory, export=True)
    return state


def daily(rows, key, aggregate=mean):
    bins = {}
    for row in rows:
        if row.get(key) is not None:
            bins.setdefault(row["hour"] // 24, []).append(row[key])
    complete = [(day, values) for day, values in sorted(bins.items()) if len(values) == 24]
    return [day * 24 + 12 for day, _ in complete], [aggregate(values) for _, values in complete]


def plot_results(state):
    cfg = state["config"]
    tracks = {name: state["tracks"][name] for name in LABELS if name in state["tracks"]}
    plt.rcParams.update({"font.size": 11, "axes.labelsize": 12})
    fig, axes = plt.subplots(len(tracks), 1, figsize=(11, 3 * len(tracks)), squeeze=False,
                             layout="constrained", sharex=True, sharey=True)
    for ax, (name, track) in zip(axes[:, 0], tracks.items()):
        rows = track["rows"]
        ax.plot([r["end_hour"] for r in rows], [r["GSI"] for r in rows], alpha=0.25, linewidth=0.6)
        x, y = daily(rows, "GSI")
        _, low = daily(rows, "minimum_sampled_GSI", min)
        _, high = daily(rows, "GSI", max)
        ax.plot(x, y, label="Daily mean", linewidth=1.5)
        ax.fill_between(x, low, high, alpha=0.18, label="Daily sampled range")
        ax.axhline(cfg["minimum_gsi"], color="black", label="GSI target")
        for event_hour, label in ((cfg["mpc_hour"], "MPC activation"),
                                  (cfg["deployment_hour"], "Deployment decision")):
            ax.axvline(event_hour, color="0.5", linewidth=0.7)
            ax.text(event_hour + 2, 0.98, label, rotation=90, fontsize=8,
                    va="top", transform=ax.get_xaxis_transform())
        ax.set(title=LABELS[name], ylabel="GSI", ylim=(0, 1))
        ax.grid(axis="y", alpha=0.25)
    axes[0, 0].legend(ncol=3)
    axes[-1, 0].set_xlabel("Time (h)")
    fig.suptitle("Assessment, control and deployment: observed GSI")

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    for name, track in tracks.items():
        rows = track["rows"]
        t = [r["end_hour"] for r in rows]
        total = [{**r, "total_energy": (r["raw_NEC"] + r["raw_CE"]) / 1000} for r in rows]
        x, y = daily(total, "total_energy", sum)
        axes[0, 0].plot(x, y, label=LABELS[name])
        axes[0, 1].plot(t, [r["energy_cumulative_kWh"] for r in rows], label=LABELS[name])
        axes[1, 0].plot(t, [100 * r["raw_ICU_stor"] for r in rows], label=LABELS[name])
        x, y = daily(rows, "raw_NEC")
        axes[1, 1].plot(x, y, label=LABELS[name])
    for ax, title, ylabel in zip(axes.flat,
        ["Energy per complete day", "Accumulated energy", "Storage occupancy", "Daily mean NEC"],
        ["kWh/day", "kWh", "%", "Wh/interval"]):
        ax.set(title=title, ylabel=ylabel, xlabel="Time (h)")
        ax.grid(alpha=0.25)
    axes[0, 0].legend(fontsize=8)

    # Resource utilization complements the aggregate score.
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True, layout="constrained")
    for ax, resource in zip(axes, ("cpu", "mem", "net")):
        for name, track in tracks.items():
            x, y = daily(track["rows"], "raw_ICU_" + resource)
            ax.plot(x, [100 * value for value in y], label=LABELS[name])
        ax.set_ylabel(f"{resource.upper()} (%)")
        ax.grid(alpha=0.25)
    axes[0].set_title("Daily mean resource utilization")
    axes[0].legend(fontsize=9)
    axes[-1].set_xlabel("Time (h)")

    # Never average new devices' full lifetimes into the original-device cohort.
    # Select the three original groups with the largest fractional loss in the
    # no-intervention reference. All other groups remain available in the data.
    reference = tracks.get("no_intervention")
    if reference and reference["rows"]:
        initial = state["original_groups"]
        last_groups = reference["rows"][-1]["groups"]
        ranked = sorted(initial, key=lambda k: (
            initial[k]["remaining_lifetime_years"] - last_groups[k]["remaining_lifetime_years"]
        ) / initial[k]["remaining_lifetime_years"], reverse=True)[:3]
        fig, axes = plt.subplots(len(ranked), 1, figsize=(10, 3 * len(ranked)),
                                 squeeze=False, sharex=True, layout="constrained")
        for ax, key in zip(axes[:, 0], ranked):
            life0 = initial[key]["remaining_lifetime_years"]
            for name, track in tracks.items():
                rr = track["rows"]
                ax.plot([r["end_hour"] for r in rr],
                        [(life0 - r["groups"][key]["remaining_lifetime_years"]) * 365 * 24 for r in rr],
                        label=LABELS[name])
            ax.set(title=key, ylabel="Modeled lifetime loss (h)")
            ax.grid(alpha=0.25)
        axes[0, 0].legend(fontsize=9)
        axes[-1, 0].set_xlabel("Time (h)")

    deployed = tracks.get("mpc_deployment")
    if deployed and deployed["rows"]:
        metrics = ["WCI", "NEC", "PUE", "GHG", "EW", "EDE", "ICU_cpu", "ICU_mem", "ICU_stor", "ICU_net"]
        matrix = [daily(deployed["rows"], "normalized_" + key)[1] for key in metrics]
        x = daily(deployed["rows"], "normalized_WCI")[0]
        if x:
            fig, ax = plt.subplots(figsize=(11, 5), layout="constrained")
            im = ax.imshow(matrix, origin="upper", aspect="auto", vmin=0, vmax=1,
                           extent=(x[0] - 12, x[-1] + 12, len(metrics) - 0.5, -0.5))
            ax.set_yticks(range(len(metrics)), metrics)
            ax.set(xlabel="Time (h)", title="Daily mean normalized indicators: deployment trajectory")
            fig.colorbar(im, ax=ax, label="Normalized score")

        prediction_rows = [r for r in deployed["rows"] if r["controlled"]]
        if prediction_rows:
            fig, axes = plt.subplots(2, 1, figsize=(11, 7), layout="constrained")
            detail = [r for r in prediction_rows if r["hour"] < cfg["mpc_hour"] + 48]
            for ax, rr in zip(axes, (prediction_rows, detail)):
                t = [r["end_hour"] for r in rr]
                for key, color, label in (("GSI", "black", "Observed GSI"),
                    ("nominal_predicted_GSI", "C1", "Nominal prediction"),
                    ("corrected_predicted_GSI", "C0", "Corrected prediction")):
                    ax.plot(t, [r[key] for r in rr], color=color, label=label, linewidth=1)
                ax.set(xlabel="Time (h)", ylabel="GSI")
                ax.grid(alpha=0.25)
            axes[0].set_title("MPC prediction and observed outcome")
            axes[1].set_title("First 48 controlled intervals")
            axes[0].legend()

    report = state["analysis"].get("results")
    if report:
        fig, ax = plt.subplots(figsize=(8.5, 5), layout="constrained")
        feasible = [s for s in report["scenarios"] if s["feasible"]]
        front = report["paretoFront"]
        ax.scatter([s["numberOfModules"] for s in feasible], [s["GSI"] for s in feasible],
                   color="0.65", label="Feasible configurations")
        ax.plot([s["numberOfModules"] for s in front], [s["GSI"] for s in front],
                marker="o", label="Pareto front")
        chosen = next((s for s in front if set(s["selectedModules"]) == set(cfg["selected_modules"])), None)
        if chosen:
            ax.scatter(chosen["numberOfModules"], chosen["GSI"], marker="*", s=160,
                       color="C3", label="Administrator selection")
        ax.axhline(cfg["minimum_gsi"], color="black", label="Institutional target")
        ax.set(xlabel="Number of admitted modules", ylabel="GSI", ylim=(0, 1),
               title=f"Deployment assessment at hour {state['analysis']['hour']}")
        ax.set_xticks(range(len(state["candidates"]) + 1))
        ax.legend()
        ax.grid(alpha=0.25)
    plt.show()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", type=Path, help="Run directory containing checkpoint.pkl")
    parser.add_argument("--plot-only", type=Path, help="Replot an existing checkpoint without simulation")
    parser.add_argument("--no-plots", action="store_true")
    parser.add_argument("--smoke-test", action="store_true", help="Short technical test, not thesis results")
    args = parser.parse_args()
    if args.resume and args.plot_only:
        parser.error("Choose resume or plot-only")
    if args.smoke_test and (args.resume or args.plot_only):
        parser.error("Smoke test creates its own run")
    directory = args.resume or args.plot_only
    if directory:
        with (directory / "checkpoint.pkl").open("rb") as handle:
            state = pickle.load(handle)
        if not args.plot_only and state["model_signature"] != model_signature():
            raise ValueError("Model source files changed since the checkpoint; restore the original model before resuming")
    else:
        cfg = deepcopy(CONFIG)
        if args.smoke_test:
            cfg.update(total_hours=8, mpc_hour=2, analysis_hour=4, deployment_hour=6,
                       readiness_hours=2, checkpoint_every=1)
            print("SHORT TECHNICAL TEST: altered event hours; not final experimental evidence")
        directory = Path(__file__).resolve().parent / "Results" / datetime.now().strftime("BuildingUseCase_%Y%m%d_%H%M%S_%f")
        directory.mkdir(parents=True, exist_ok=False)
        disturbances = generate_energy_disturbances_by_device_type(
            cfg["device_types"], cfg["disturbance_steps"], cfg["max_variation"], cfg["persistence"], cfg["seed"])
        state = initial_state(cfg, disturbances)
        atomic_write(directory / "configuration.json", {"config": cfg, "model_signature": state["model_signature"],
                     "initial_groups": state["original_groups"]})
        checkpoint(state, directory, export=True)
    print(f"Run directory: {directory}", flush=True)
    if not args.plot_only:
        cfg = state["config"]
        disturbances = generate_energy_disturbances_by_device_type(
            cfg["device_types"], cfg["disturbance_steps"], cfg["max_variation"], cfg["persistence"], cfg["seed"])
        try:
            run_experiment(state, directory, disturbances)
        except KeyboardInterrupt:
            print("Interrupted: saving the last completed state. Resume using --resume.", flush=True)
        finally:
            checkpoint(state, directory, export=True)
    if not args.no_plots:
        plot_results(state)
    print(f"Status: {state['stage']}; deployment: {state['deployment_status']}")


if __name__ == "__main__":
    main()
