import argparse
from copy import deepcopy
from pathlib import Path

import matplotlib.pyplot as plt

from Experiments.setupLab import baseSystem, deltaTime


STATES = ("active", "idle", "sleep")
PANELS = (
    ("NEC", "NEC (Wh)"),
    ("CE", "CE (Wh)"),
    ("GHG", "GHG"),
    ("GSI", "GSI"),
)


def simulate(steps_per_state):
    system = deepcopy(baseSystem)
    series = {metric: [] for metric, _ in PANELS}
    for state in STATES:
        system.allDevicesOperationalState(state)
        for _ in range(steps_per_state):
            _, gsi = system.step(deltaTime)
            raw = system.calculateRawState(deltaTime)
            for metric in ("NEC", "CE", "GHG"):
                series[metric].append(raw[metric])
            series["GSI"].append(gsi)
    return series


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps-per-state", type=int, default=6)
    parser.add_argument("--output-dir", type=Path, default=Path("Experiments/Plots"))
    args = parser.parse_args()
    if args.steps_per_state < 1:
        parser.error("--steps-per-state must be at least 1")

    series = simulate(args.steps_per_state)
    step_hours = deltaTime / 3600
    phase_hours = args.steps_per_state * step_hours
    edges = [step * step_hours for step in range(len(series["GSI"]) + 1)]
    fig, axes = plt.subplots(4, 1, sharex=True, figsize=(7.2, 6.2),
                             layout="constrained")
    for axis, (metric, label) in zip(axes, PANELS):
        axis.stairs(series[metric], edges, baseline=None, color="#245982", linewidth=1.8)
        for transition in (phase_hours, 2 * phase_hours):
            axis.axvline(transition, color="#666666", linestyle="--", linewidth=0.9)
        axis.set_ylabel(label)
        axis.grid(axis="y", alpha=0.22)
        axis.set_xlim(edges[0], edges[-1])

    for index, state in enumerate(STATES):
        axes[0].text((index + 0.5) * phase_hours, 1.04, state.capitalize(),
                     transform=axes[0].get_xaxis_transform(), ha="center")
    axes[-1].set_xlabel("Simulation time (h)")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for extension in ("pdf", "png"):
        path = args.output_dir / f"Lab_Active_Idle_Sleep.{extension}"
        fig.savefig(path, dpi=300)
        print(path.resolve())
    plt.close(fig)


if __name__ == "__main__":
    main()

