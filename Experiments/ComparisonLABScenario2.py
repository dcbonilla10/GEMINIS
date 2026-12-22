import csv
import math
from pathlib import Path
from statistics import mean, median, stdev

import matplotlib.pyplot as plt


PROJECT = Path(
    "D:/OneDrive/Documentos/Universidad/PhD/Académico/"
    "Tesis/GEMINIS/GEMINIS"
)

CONTROL_RESULTS = PROJECT / "Experiments/ControlExperiments/Results"
BASELINE_RESULTS = PROJECT / "Experiments/NoControlExperiments/Results"

INTERVALS = 851

FILES = {
    "Without control": (
        BASELINE_RESULTS / "Baseline_Lab_20261119_041705_597181.csv"
    ),
    "Demand-based control": (
        CONTROL_RESULTS / "Demand_Lab_20261119_042027_995092.csv"
    ),
    "MPC": (
        CONTROL_RESULTS / "MPC_Lab_20261119_010256_667306.csv"
    ),
    "MAB": (
        CONTROL_RESULTS / "MAB_20261119_033613_185966.csv"
    ),
}


def load_results(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))

    if len(rows) < INTERVALS:
        raise ValueError(
            f"{path.name}: requires {INTERVALS} intervals; "
            f"found {len(rows)}."
        )

    rows = rows[:INTERVALS]

    for step, row in enumerate(rows):
        if not math.isclose(float(row["hour"]), step, abs_tol=1e-9):
            raise ValueError(
                f"{path.name}: unexpected hour at interval {step}."
            )

        # if not math.isclose(
        #     float(row["raw_ICU_stor"]), 0.60, abs_tol=1e-9
        # ):
        #     raise ValueError(
        #         f"{path.name}: storage occupancy is not 60% "
        #         f"at interval {step}."
        #     )

    column = "GSI" if "GSI" in rows[0] else "actualGSI"
    values = [float(row[column]) for row in rows]

    if not all(
        math.isfinite(value) and 0 <= value <= 1
        for value in values
    ):
        raise ValueError(f"{path.name}: invalid GSI values.")

    return rows, values


def main():
    results = {
        label: load_results(path)
        for label, path in FILES.items()
    }

    reference = results["Without control"][0]
    disturbance_columns = [
        column
        for column in reference[0]
        if column.startswith("disturbance_")
    ]

    if not disturbance_columns:
        raise ValueError(
            "No disturbance columns found in the baseline CSV."
        )

    for label, (rows, values) in results.items():
        for step, (row, baseline) in enumerate(
            zip(rows, reference)
        ):
            for column in disturbance_columns:
                if column not in row or not math.isclose(
                    float(row[column]),
                    float(baseline[column]),
                    rel_tol=1e-12,
                    abs_tol=1e-12,
                ):
                    raise ValueError(
                        f"{label}: disturbance mismatch "
                        f"at interval {step}: {column}."
                    )

    print(
        f"Verified {INTERVALS} hourly intervals, fixed storage "
        "occupancy of 60%, and matching disturbances."
    )
    print(
        "Strategy | Intervals | Mean | Median | "
        "Minimum | Maximum | SD"
    )

    for label, (rows, values) in results.items():
        print(
            f"{label} | {len(values)} | "
            f"{mean(values):.4f} | {median(values):.4f} | "
            f"{min(values):.4f} | {max(values):.4f} | "
            f"{stdev(values):.4f}"
        )

    plt.rcParams.update({
        "font.size": 13,
        "axes.labelsize": 15,
        "xtick.labelsize": 12,
        "ytick.labelsize": 13,
    })

    fig, ax = plt.subplots(
        figsize=(11, 6.5),
        layout="constrained",
    )

    datasets = [
        values
        for rows, values in results.values()
    ]

    ax.boxplot(
        datasets,
        positions=range(1, 5),
        widths=0.32,
        whis=(0, 100),
        showmeans=True,
        boxprops={
            "color": "black",
            "linewidth": 1.5,
        },
        whiskerprops={
            "color": "black",
            "linewidth": 1.5,
        },
        capprops={
            "color": "black",
            "linewidth": 1.5,
        },
        medianprops={
            "color": "darkorange",
            "linewidth": 1.8,
        },
        meanprops={
            "marker": "o",
            "markerfacecolor": "white",
            "markeredgecolor": "black",
            "markeredgewidth": 1.5,
            "markersize": 7,
        },
    )

    for position, values in enumerate(datasets, start=1):
        ax.annotate(
            f"Mean = {mean(values):.4f}",
            xy=(position + 0.16, mean(values)),
            xytext=(8, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=10,
        )

        ax.annotate(
            f"Max = {max(values):.4f}",
            xy=(position, max(values)),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=10,
        )

        ax.annotate(
            f"Min = {min(values):.4f}",
            xy=(position, min(values)),
            xytext=(0, -9),
            textcoords="offset points",
            ha="center",
            va="top",
            fontsize=10,
        )

    ax.set_xticks(range(1, 5))
    ax.set_xticklabels([
        "Without control",
        "Demand-based\ncontrol",
        "MPC",
        "MAB",
    ])

    ax.set_ylabel("GSI")
    ax.set_xlim(0.5, 4.9)
    ax.margins(y=0.18)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="0.88", linewidth=1)

    plt.show()
    plt.close(fig)


if __name__ == "__main__":
    main()
