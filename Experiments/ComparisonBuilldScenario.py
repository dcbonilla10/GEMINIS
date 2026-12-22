import csv
import math
from pathlib import Path
from statistics import mean, median, stdev

import matplotlib.pyplot as plt

PROJECT = Path("D:/OneDrive/Documentos/Universidad/PhD/Académico/Tesis/GEMINIS/GEMINIS")
CONTROL_RESULTS = PROJECT / "Experiments/ControlExperiments/Results"
BASELINE_RESULTS = PROJECT / "Experiments/NoControlExperiments/Results"

COMPARISONS = [
    ("Building: retention fraction 0.05", 1199, {
        "Without control": BASELINE_RESULTS / "Baseline_Build_20261119_044132_164723.csv",
        "Demand-based control": CONTROL_RESULTS / "Demand_Build_20261119_044326_711411.csv",
        "MPC": CONTROL_RESULTS / "MPC_Building_SpatialBeam_20261119_014758_465000.csv",
    }),
    ("Building: fixed storage occupancy 60%", 1200, {
        "Without control": BASELINE_RESULTS / "Baseline_Build_20261119_044110_006157.csv",
        "Demand-based control": CONTROL_RESULTS / "Demand_Build_20261119_044345_537962.csv",
        "MPC": CONTROL_RESULTS / "MPC_Building_SpatialBeam_20261119_022701_622082.csv",
    }),
]


def load_results(path, intervals):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) < intervals:
        raise ValueError(f"{path.name}: requires {intervals} rows; found {len(rows)}")
    rows = rows[:intervals]
    for step, row in enumerate(rows):
        if not math.isclose(float(row["hour"]), step, abs_tol=1e-9):
            raise ValueError(f"{path.name}: unexpected hour in row {step}")
    column = "GSI" if "GSI" in rows[0] else "actualGSI"
    values = [float(row[column]) for row in rows]
    if not all(math.isfinite(value) and 0 <= value <= 1 for value in values):
        raise ValueError(f"{path.name}: invalid GSI values")
    return rows, values


def compare_results(title, intervals, files):
    print(f"\n{title}")
    results = {label: load_results(path, intervals) for label, path in files.items()}
    reference = results["Without control"][0]
    disturbance_columns = [key for key in reference[0] if key.startswith("disturbance_")]
    if not disturbance_columns:
        raise ValueError("No disturbance columns found in the baseline CSV")
    for label, (rows, values) in results.items():
        for step, (row, baseline) in enumerate(zip(rows, reference)):
            for column in disturbance_columns:
                if column not in row or not math.isclose(
                    float(row[column]), float(baseline[column]), rel_tol=1e-12, abs_tol=1e-12
                ):
                    raise ValueError(f"{label}: disturbance mismatch at interval {step}: {column}")
    print(f"Verified {intervals} hourly intervals and matching disturbances for all three executions.")
    print("Strategy | Intervals | Mean | Median | Minimum | Maximum | SD | Final storage (%)")
    for label, (rows, values) in results.items():
        storage = 100 * float(rows[-1]["raw_ICU_stor"])
        print(f"{label} | {len(values)} | {mean(values):.4f} | {median(values):.4f} | "
              f"{min(values):.4f} | {max(values):.4f} | {stdev(values):.4f} | {storage:.2f}")

    plt.rcParams.update({"font.size": 13, "axes.labelsize": 15,
                         "xtick.labelsize": 12, "ytick.labelsize": 13})
    fig, ax = plt.subplots(figsize=(11, 6.5), layout="constrained")
    datasets = [values for rows, values in results.values()]
    ax.boxplot(
        datasets, positions=range(1, 4), widths=0.32, whis=(0, 100), showmeans=True,
        boxprops={"color": "black", "linewidth": 1.5},
        whiskerprops={"color": "black", "linewidth": 1.5},
        capprops={"color": "black", "linewidth": 1.5},
        medianprops={"color": "darkorange", "linewidth": 1.8},
        meanprops={"marker": "o", "markerfacecolor": "white", "markeredgecolor": "black",
                   "markeredgewidth": 1.5, "markersize": 7},
    )
    for position, values in enumerate(datasets, 1):
        ax.annotate(f"Mean = {mean(values):.4f}", (position + 0.16, mean(values)),
                    xytext=(8, 0), textcoords="offset points",
                    ha="left", va="center", fontsize=10)
        ax.annotate(f"Max = {max(values):.4f}", (position, max(values)),
                    xytext=(0, 9), textcoords="offset points", ha="center", va="bottom", fontsize=10)
        ax.annotate(f"Min = {min(values):.4f}", (position, min(values)),
                    xytext=(0, -9), textcoords="offset points", ha="center", va="top", fontsize=10)
    ax.set_xticks(range(1, 4))
    ax.set_xticklabels(["Without control", "Demand-based\ncontrol", "MPC"])
    ax.set_ylabel("GSI")
    ax.set_xlim(0.5, 3.9)
    ax.margins(y=0.18)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="0.88", linewidth=1)
    fig.canvas.manager.set_window_title(title)
    return fig


def main():
    figures = [compare_results(title, intervals, files)
               for title, intervals, files in COMPARISONS]
    plt.show()
    for fig in figures:
        plt.close(fig)


if __name__ == "__main__":
    main()
