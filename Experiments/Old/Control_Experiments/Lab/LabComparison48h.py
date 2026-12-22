import csv
import statistics
import time
from pathlib import Path

import matplotlib.pyplot as plt

from Experiments.setupLab import baseSystem
from Experiments.Old.Control_Experiments.Lab.DemandControlChange import control
from MPC.control_actions import apply_module_actions
from MPC.mpc_controller import choose_best_action_horizon_1
from MPC.mpc_objective import qos_penalty
from MPC.system_utils import clone_system, direct_icu_ratios


STEPS = 48
DELTA_TIME = 3600

OUTPUT = Path(__file__).resolve().parent / "LabComparison48h_Results"

USE_SAVED_RESULTS = True

SCENARIOS = {
    "Without Control": ("without_control", "blue"),
    "Demand Control": ("demand_control", "green"),
    "MPC H1": ("mpc_h1", "red"),
}


def run_scenario(name):
    system = clone_system(baseSystem)
    history = []

    print(f"\nRunning {name}")

    for step in range(STEPS):
        hour = step * DELTA_TIME / 3600

        if name == "Without Control":
            # Mantener la configuración inicial sin aplicar acciones.
            actions = None
            decision_time = 0.0

        elif name == "Demand Control":
            start = time.perf_counter()

            actions = {
                module_id: {
                    "high": "active_high",
                    "medium": "idle_mid",
                    "low": "sleep",
                }[module.getDemand(hour)]
                for module_id, module in system.modules.items()
            }

            # Política original de DemandControlChange.py.
            control(system, hour % 24)

            decision_time = time.perf_counter() - start

        elif name == "MPC H1":
            start = time.perf_counter()

            decision = choose_best_action_horizon_1(
                system=system,
                deltaTime=DELTA_TIME,
                hour=hour,
                errorEstimate=None,
                capacityPenaltyWeight=100,
                qosPenaltyWeight=50,
            )

            decision_time = time.perf_counter() - start

            if not decision["bestResult"].get("valid", False):
                raise RuntimeError(
                    f"MPC sin solución válida en la hora {hour}: "
                    f"{decision['bestResult']}"
                )

            actions = decision["bestModuleActions"]
            apply_module_actions(system, actions)

        else:
            raise ValueError(f"Escenario desconocido: {name}")


        qos_violation = (
            float("nan")
            if actions is None
            else int(
                qos_penalty(
                    system=system,
                    moduleActions=actions,
                    hour=hour,
                    deltaTime=DELTA_TIME,
                ) > 0
            )
        )


        _, gsi = system.step(DELTA_TIME)
        capacity = direct_icu_ratios(system)

        history.append({
            "hour": (step + 1) * DELTA_TIME / 3600,
            "gsi": gsi,
            "capacity_violation": int(
                any(value > 1 for value in capacity.values())
            ),
            "qos_violation": qos_violation,
            "decision_seconds": decision_time,
            **capacity,
        })

        print(
            f"[{name}] Paso {step + 1:02d}/{STEPS} | "
            f"GSI={gsi:.6f}"
        )

    return history


def save_csv(path, history):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(history[0].keys())
        )
        writer.writeheader()
        writer.writerows(history)


def load_csv(path):
    with path.open(newline="", encoding="utf-8") as file:
        return [
            {key: float(value) for key, value in row.items()}
            for row in csv.DictReader(file)
        ]


def print_summary(results):
    print("\n" + "=" * 79)
    print(f"LAB — COMPARACIÓN DE {STEPS} PASOS SIN PERTURBACIONES")
    print("=" * 79)

    print(
        f"{'Escenario':<20}"
        f"{'GSI medio':>12}"
        f"{'Capacidad*':>14}"
        f"{'QoS*':>10}"
        f"{'Decisión (ms)':>18}"
    )
    print("-" * 79)

    for name, history in results.items():
        mean_gsi = statistics.mean(
            row["gsi"] for row in history
        )

        capacity_count = int(sum(
            row["capacity_violation"] for row in history
        ))

        if name == "Without Control":
            qos_count = "N/A"
            mean_time = "N/A"
        else:
            qos_count = str(int(sum(
                row["qos_violation"] for row in history
            )))
            mean_time = (
                f"{1000 * statistics.mean(
                    row['decision_seconds'] for row in history
                ):.4f}"
            )

        print(
            f"{name:<20}"
            f"{mean_gsi:>12.6f}"
            f"{capacity_count:>14}"
            f"{qos_count:>10}"
            f"{mean_time:>18}"
        )

    baseline_mean = statistics.mean(
        row["gsi"] for row in results["Without Control"]
    )

    if baseline_mean != 0:
        print("\nMejora del GSI medio respecto a Without Control:")

        for name in ("Demand Control", "MPC H1"):
            mean_gsi = statistics.mean(
                row["gsi"] for row in results[name]
            )
            improvement = (
                (mean_gsi - baseline_mean) / baseline_mean
            ) * 100

            print(f"  {name}: {improvement:+.2f}%")

    print("\n* Número de pasos con al menos una violación.")
    print("Capacidad: CPU, memoria, almacenamiento o red con ICU > 1.")
    print("QoS: servicio insuficiente según la tabla del MPC.")
    print("QoS sin control: N/A; configuración fuera del catálogo.")
    print(
        "Tiempo de decisión: excluye el avance del sistema. "
        "En Demand Control incluye la aplicación de su política; "
        "en MPC mide la búsqueda de la acción."
    )


def create_plots(results):
    # ---------------------------------------------------------
    # Gráfica 1: evolución temporal del GSI
    # ---------------------------------------------------------
    plt.figure(figsize=(14, 6))

    for name, history in results.items():
        plt.plot(
            [row["hour"] for row in history],
            [row["gsi"] for row in history],
            color=SCENARIOS[name][1],
            label=name,
            linewidth=1.4,
        )

    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    # plt.savefig(
    #     OUTPUT / "Lab_GSI_TimeSeries.png",
    #     dpi=300,
    #     bbox_inches="tight",
    # )
    plt.show()
    plt.close()

    # ---------------------------------------------------------
    # Gráfica 2: boxplot con mínimo, máximo, media y mediana
    # ---------------------------------------------------------
    data = [
        [row["gsi"] for row in history]
        for history in results.values()
    ]

    plt.figure(figsize=(12, 7))

    plt.boxplot(
        data,
        tick_labels=list(results.keys()),
        showmeans=True,
        whis=(0, 100),
    )

    for position, values in enumerate(data, start=1):
        plt.text(
            position,
            max(values),
            f"Min: {min(values):.6f}\n"
            f"Max: {max(values):.6f}\n"
            f"Mean: {statistics.mean(values):.6f}\n"
            f"Median: {statistics.median(values):.6f}",
            ha="center",
            va="bottom",
            fontsize=9,
        )

    plt.ylabel("GSI")
    plt.margins(y=0.35)
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    # plt.savefig(
    #     OUTPUT / "Lab_GSI_Boxplot.png",
    #     dpi=300,
    #     bbox_inches="tight",
    # )
    plt.show()
    plt.close()


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = {}

    for name, (filename, _) in SCENARIOS.items():
        path = OUTPUT / f"{filename}.csv"

        if USE_SAVED_RESULTS:
            if not path.exists():
                raise FileNotFoundError(
                    f"No existe {path}. "
                    "Ejecuta primero con USE_SAVED_RESULTS = False."
                )

            history = load_csv(path)

            if len(history) != STEPS:
                raise ValueError(
                    f"{path} contiene {len(history)} pasos; "
                    f"se esperaban {STEPS}."
                )
        else:
            history = run_scenario(name)
            save_csv(path, history)

        results[name] = history

    print_summary(results)
    create_plots(results)

    print(f"\nResultados guardados en:\n{OUTPUT}")


if __name__ == "__main__":
    main()
