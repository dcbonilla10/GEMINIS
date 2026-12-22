import argparse
import csv
import json
from copy import deepcopy
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from Experiments.setupLab import baseSystem
from MPC.Disturbances import generate_energy_disturbances_by_device_type

DELTA_TIME = 3600
SIMULATION_STEPS = 43800
DEVICE_TYPES = ["SensorA", "SensorB", "SensorC", "camera", "ApA", "ApB", "ServA", "ServB"]
RELATIVE_CHANGES = [-0.50, -0.25, 0.0, 0.25, 0.50]
JOINT_SAMPLES = 2000
JOINT_SEED = 2026
DIRICHLET_CONCENTRATION = 100.0  # alpha_i = 100 * baseline weight_i.


# This is an assumed distribution of preferences, not measurement uncertainty.


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")


def simulate(directory, metrics, weights, steps):
    system = deepcopy(baseSystem)
    disturbances = generate_energy_disturbances_by_device_type(deviceTypeNames=DEVICE_TYPES,
        totalSteps=SIMULATION_STEPS, maxVariation=0.10, persistence=0.80, seed=42)
    initial = system.calculateRawState(DELTA_TIME, energyMultipliers=disturbances[0])
    metadata = {"scenario": "Laboratory without control", "delta_time_s": DELTA_TIME, "configured_intervals": steps,
        "baseline_weights": dict(zip(metrics, weights.tolist())), "initial_used_storage_bytes": initial["used_storage"],
        "initial_storage_ratio": initial["ICU_stor"],
        "storage_policy": "Inherited unchanged from setupLab and System.updateUsedStorage",
        "disturbances": {"device_types": DEVICE_TYPES, "total_steps": SIMULATION_STEPS, "maxVariation": 0.10,
                         "persistence": 0.80, "seed": 42}, "termination": "Configured horizon completed",
        "completed_intervals": 0, }
    rows = []
    path = directory / "states.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = None
        for step in range(steps):
            # A failed physical update cannot contaminate the last valid state.
            trial = deepcopy(system)
            try:
                normalized, reported_gsi = trial.stepWithEnergyDisturbance(DELTA_TIME, disturbances[step])
                raw = trial.calculateRawState(DELTA_TIME, energyMultipliers=disturbances[step])
            except (ValueError, ZeroDivisionError) as error:
                metadata["termination"] = f"Failed interval {step}--{step + 1} h: {error}"
                print(metadata["termination"], flush=True)
                break
            expected = sum(weights[i] * normalized[m] for i, m in enumerate(metrics))
            if not np.isclose(expected, reported_gsi, atol=1e-12, rtol=0):
                raise ValueError("Weighted sum disagrees with System.calculateGSI")
            row = {"hour": step, "end_hour": step + 1, "baseline_GSI": reported_gsi}
            row.update({"normalized_" + m: normalized[m] for m in metrics})
            row.update({"raw_" + k: v for k, v in raw.items()})
            row.update({"disturbance_" + k: v for k, v in disturbances[step].items()})
            if writer is None:
                writer = csv.DictWriter(handle, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            handle.flush()
            rows.append(row)
            system = trial
            metadata["completed_intervals"] = len(rows)
            if (step + 1) % 24 == 0:
                print(f"Uncontrolled laboratory: {step + 1}/{steps} h", flush=True)
    write_json(directory / "simulation.json", metadata)
    return rows


def load_states(path, metrics):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(handle)]
    required = {"hour", "end_hour", *["normalized_" + m for m in metrics]}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("States CSV must contain hour, end_hour and all normalized indicators")
    times = [r["hour"] for r in rows]
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("States must have strictly increasing hours")
    return rows


def weight_design(metrics, baseline):
    names = ["baseline"]
    descriptions = [{"kind": "baseline", "metric": "", "relative_weight_change_pct": 0.0}]
    vectors = [baseline.copy()]
    for i, metric in enumerate(metrics):
        if baseline[i] <= 0 or baseline[i] >= 1:
            raise ValueError("Sensitivity design requires strictly positive baseline weights below one")
        for change in RELATIVE_CHANGES:
            if change == 0:
                continue
            new_weight = baseline[i] * (1 + change)
            if not 0 <= new_weight <= 1:
                raise ValueError("Requested weight falls outside [0,1]")
            w = baseline * ((1 - new_weight) / (1 - baseline[i]))
            w[i] = new_weight
            names.append(f"{metric}_{change:+.2f}")
            descriptions.append({"kind": "one_at_a_time", "metric": metric, "relative_weight_change_pct": change * 100})
            vectors.append(w)
    rng = np.random.default_rng(JOINT_SEED)
    for index, w in enumerate(rng.dirichlet(baseline * DIRICHLET_CONCENTRATION, JOINT_SAMPLES)):
        names.append(f"joint_{index:04d}")
        descriptions.append({"kind": "joint", "metric": "", "relative_weight_change_pct": ""})
        vectors.append(w)
    weights = np.array(vectors)
    if np.any(weights < 0) or not np.allclose(weights.sum(axis=1), 1, atol=1e-12):
        raise ValueError("Invalid generated weights")
    return names, descriptions, weights


def analyze(rows, metrics, baseline, directory, show):
    states = np.array([[r["normalized_" + m] for m in metrics] for r in rows])
    if not np.isfinite(states).all():
        raise ValueError("Non-finite normalized states")
    names, descriptions, weights = weight_design(metrics, baseline)
    scores = states @ weights.T
    reference = scores[:, 0]
    reference_mean = reference.mean()
    if reference_mean <= 0 or np.any(reference <= 0):
        raise ValueError("Relative changes require a strictly positive baseline GSI")
    summaries = []
    for j, name in enumerate(names):
        relative = 100 * (scores[:, j] - reference) / reference
        summaries.append({"configuration": name, **descriptions[j],
                          **{"weight_" + m: float(weights[j, i]) for i, m in enumerate(metrics)},
                          "mean_GSI": float(scores[:, j].mean()), "minimum_GSI": float(scores[:, j].min()),
                          "maximum_GSI": float(scores[:, j].max()),
                          "change_in_mean_GSI_pct": float(100 * (scores[:, j].mean() / reference_mean - 1)),
                          "mean_hourly_relative_change_pct": float(relative.mean()),
                          "min_hourly_relative_change_pct": float(relative.min()),
                          "max_hourly_relative_change_pct": float(relative.max())})
    write_csv(directory / "weight_summaries.csv", summaries)
    # Closed-simplex directional derivative under proportional redistribution.
    means = states.mean(axis=0)
    derivatives = (means - reference_mean) / (1 - baseline)
    write_csv(directory / "local_sensitivity.csv", [
        {"metric": m, "baseline_weight": float(baseline[i]), "mean_normalized_score": float(means[i]),
         "mean_GSI_change_per_unit_weight": float(derivatives[i]),
         "mean_GSI_relative_change_pct_for_1pct_relative_weight_increase": float(
             derivatives[i] * baseline[i] / reference_mean)} for i, m in enumerate(metrics)])
    joint_indices = [j for j, d in enumerate(descriptions) if d["kind"] == "joint"]
    joint_scores = scores[:, joint_indices]
    joint_means = joint_scores.mean(axis=0)
    low, median, high = np.quantile(joint_scores, [0.05, 0.50, 0.95], axis=1)
    write_csv(directory / "joint_hourly_envelope.csv", [
        {"hour": r["hour"], "end_hour": r["end_hour"], "baseline_GSI": float(reference[i]),
         "weight_scenario_p05": float(low[i]), "weight_scenario_median": float(median[i]),
         "weight_scenario_p95": float(high[i])} for i, r in enumerate(rows)])
    write_json(directory / "analysis.json",
               {"observations": len(rows), "first_hour": rows[0]["hour"], "last_end_hour": rows[-1]["end_hour"],
                   "baseline_mean_GSI": float(reference_mean), "relative_weight_changes": RELATIVE_CHANGES,
                   "redistribution": "Other weights rescaled proportionally; all weights sum to one",
                   "joint_samples": JOINT_SAMPLES, "joint_seed": JOINT_SEED,
                   "dirichlet_total_concentration": DIRICHLET_CONCENTRATION,
                   "joint_mean_GSI_quantiles_05_50_95": np.quantile(joint_means, [.05, .5, .95]).tolist(),
                   "interpretation": "Conditional sensitivity of assessment on one uncontrolled trajectory; "
                                     "not controller robustness, ranking stability, or a statistical confidence interval"})
    order = np.argsort(np.abs(derivatives * baseline))[::-1]
    decrease_color = "#0072B2"
    increase_color = "#D55E00"
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    for position, i in enumerate(order):
        for weight_change, color, marker, label in [(-50, decrease_color, "o", "Weight reduced by 50%"),
            (50, increase_color, "s", "Weight increased by 50%"), ]:
            value = next(s["change_in_mean_GSI_pct"] for s in summaries if
                         s["metric"] == metrics[i] and s["relative_weight_change_pct"] == weight_change)
            ax.plot([0, value], [position, position], color=color, linewidth=3)
            ax.scatter(value, position, color=color, marker=marker, s=65, label=label if position == 0 else None,
                       zorder=3)
    ax.set_yticks(range(len(order)), [metrics[i] for i in order])
    ax.invert_yaxis()
    ax.axvline(0, color="black", linewidth=1)
    ax.set(xlabel="Change in mean GSI relative to baseline (%)", title="Individual weight sensitivity")
    ax.margins(x=.1)
    ax.legend(loc="lower right", fontsize=9)
    ax.grid(axis="x", alpha=.25)
    fig.savefig(directory / "IndividualSensitivity.png", dpi=300)
    fig, ax = plt.subplots(figsize=(11, 4), layout="constrained")
    hours = [r["end_hour"] for r in rows]
    ax.fill_between(hours, low, high, alpha=.18, color=decrease_color,
                    label="5th--95th percentile across weight scenarios")
    ax.plot(hours, reference, color="#333333", linewidth=1.6, label="Baseline weights")
    ax.plot(hours, median, color=increase_color, linewidth=1.2, label="Median across weight scenarios")
    ax.set(xlabel="Time (h)", ylabel="GSI", title="Joint variation of GSI weights", ylim=(0, 1))
    ax.legend(fontsize=8)
    ax.grid(alpha=.25)
    fig.savefig(directory / "JointSensitivity.png", dpi=300)
    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    relative_means = 100 * (joint_means / reference_mean - 1)
    ax.hist(relative_means, bins=40, color="#7A9EAF", edgecolor="white")
    ax.axvline(0, color="#333333", linewidth=1.5, label="Baseline weights")
    ax.set(xlabel="Change in mean GSI relative to baseline (%)", ylabel="Weight configurations",
           title="Joint weight sensitivity over the completed period")
    ax.legend()
    fig.savefig(directory / "JointMeanDistribution.png", dpi=300)
    print(f"Baseline mean GSI: {reference_mean:.6f}")
    print("Most influential weights under proportional redistribution:", ", ".join(metrics[i] for i in order[:3]))
    if show:
        plt.show()
    plt.close("all")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--states", type=Path, help="Reuse states.csv without simulating again")
    parser.add_argument("--steps", type=int, default=SIMULATION_STEPS)
    parser.add_argument("--no-show", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.steps <= SIMULATION_STEPS:
        parser.error(f"steps must be between 1 and {SIMULATION_STEPS}")
    metrics = list(baseSystem.weights)
    baseline = np.array([baseSystem.weights[m] for m in metrics], dtype=float)
    if not np.isfinite(baseline).all() or not np.isclose(baseline.sum(), 1):
        raise ValueError("Invalid baseline weights")
    directory = Path(__file__).resolve().parent / "Results" / datetime.now().strftime(
        "LabWeightSensitivity_%Y%m%d_%H%M%S_%f")
    directory.mkdir(parents=True)
    print(f"Results: {directory}", flush=True)
    if args.states:
        rows = load_states(args.states, metrics)
        write_json(directory / "source.json", {"states": str(args.states.resolve()),
                                               "baseline_weights_for_analysis": dict(zip(metrics, baseline.tolist()))})
    else:
        rows = simulate(directory, metrics, baseline, args.steps)
    if not rows:
        raise ValueError("No completed intervals to analyze")
    analyze(rows, metrics, baseline, directory, show=not args.no_show)


if __name__ == "__main__":
    main()
