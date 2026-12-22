"""Comparación de 48 horas: configuración inicial (sin control) frente a MPC H1.

Ejecutar desde la raíz del proyecto GEMINIS:
    python LabComparison48h_RawMetrics.py

No cambia el controlador ni el modelo: registra métricas raw después de cada step.
"""
import csv
import math
import statistics
import time
from pathlib import Path

import matplotlib.pyplot as plt

from Experiments.setupLab import baseSystem
from MPC.control_actions import apply_module_actions
from MPC.mpc_controller import choose_best_action_horizon_1
from MPC.mpc_objective import qos_penalty
from MPC.system_utils import clone_system, direct_icu_ratios

STEPS = 851
DELTA_TIME = 3600
USE_SAVED_RESULTS = False
OUTPUT = Path(__file__).resolve().parent / "LabComparison48h_RawMetrics_Results"
SCENARIOS = {
    "Without Control": ("without_control", "blue"),
    "MPC H1": ("mpc_h1", "red"),
}

# NEC y GHG se calculan en el intervalo DELTA_TIME. Los demás son métricas
# instantáneas / tasas, según las definiciones del simulador.
METRICS = (
    ("gsi", "GSI", "adimensional"),
    ("EW", "EW", "unidad de masa/año (según DeviceType.weight)"),
    ("EDE", "EDE", "fracción [0,1]"),
    ("WCI", "WCI", "L/h"),
    ("NEC", "NEC", "Wh/intervalo"),
    ("CE", "CE", "Wh/intervalo"),
    ("PUE", "PUE", "adimensional"),
    ("GHG", "GHG", "gCO2eq/intervalo si factor en gCO2eq/kWh"),
    ("ICU_cpu", "ICU CPU raw", "UC/PC"),
    ("ICU_mem", "ICU MEM raw", "UC/PC"),
    ("ICU_stor", "ICU STOR raw", "UC/PC"),
    ("ICU_net", "ICU NET raw", "UC/PC"),
)


def run_scenario(name):
    system = clone_system(baseSystem)
    history = []
    print(f"\nRunning {name}")

    for step in range(STEPS):
        hour = step * DELTA_TIME / 3600
        actions = None
        decision_seconds = 0.0

        if name == "MPC H1":
            start = time.perf_counter()
            decision = choose_best_action_horizon_1(
                system=system,
                deltaTime=DELTA_TIME,
                hour=hour,
                errorEstimate=None,
                capacityPenaltyWeight=100,
                qosPenaltyWeight=50,
            )
            decision_seconds = time.perf_counter() - start
            if not decision["bestResult"].get("valid", False):
                raise RuntimeError(
                    f"MPC sin solución válida en la hora {hour}: "
                    f"{decision['bestResult']}"
                )
            actions = decision["bestModuleActions"]
            apply_module_actions(system, actions)
        elif name != "Without Control":
            raise ValueError(f"Escenario desconocido: {name}")

        qos_violation = (
            float("nan") if actions is None
            else int(qos_penalty(
                system=system,
                moduleActions=actions,
                hour=hour,
                deltaTime=DELTA_TIME,
            ) > 0)
        )

        # Medir todos los escenarios después del mismo avance de tiempo.
        _, gsi = system.step(DELTA_TIME)
        raw = system.calculateRawState(DELTA_TIME)
        # Los ICU provienen de UC/PC sin normalización gaussiana ni clipping.
        icus = direct_icu_ratios(system)

        row = {
            "hour": (step + 1) * DELTA_TIME / 3600,
            "gsi": gsi,
            "EW": raw["EW"],
            "EDE": raw["EDE"],
            "WCI": raw["WCI"],
            "NEC": raw["NEC"],
            "CE": raw["CE"],
            "PUE": raw["PUE"],
            "GHG": raw["GHG"],
            **{key: icus[key] for key in ("ICU_cpu", "ICU_mem", "ICU_stor", "ICU_net")},
            "capacity_violation": int(any(value > 1 for value in icus.values())),
            "qos_violation": qos_violation,
            "decision_seconds": decision_seconds,
        }
        history.append(row)
        print(f"[{name}] Paso {step + 1:02d}/{STEPS} | GSI={gsi:.6f}")

    return history


def save_csv(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def load_csv(path):
    with path.open(newline="", encoding="utf-8") as file:
        return [
            {key: float(value) for key, value in row.items()}
            for row in csv.DictReader(file)
        ]


def metric_values(history, key):
    values = [row[key] for row in history]
    if not values or any(not math.isfinite(value) for value in values):
        raise ValueError(f"La métrica {key} no contiene datos finitos válidos")
    return values


def create_summary(results):
    """Estadísticas temporales de las métricas raw por escenario."""
    summary = []
    for key, label, unit in METRICS:
        baseline = metric_values(results["Without Control"], key)
        controlled = metric_values(results["MPC H1"], key)
        baseline_mean = statistics.mean(baseline)
        mpc_mean = statistics.mean(controlled)
        difference = mpc_mean - baseline_mean
        change = 100 * difference / baseline_mean if baseline_mean != 0 else float("nan")
        summary.append({
            "metric": label,
            "unit": unit,
            "without_control_mean": baseline_mean,
            "without_control_min": min(baseline),
            "without_control_max": max(baseline),
            "mpc_h1_mean": mpc_mean,
            "mpc_h1_min": min(controlled),
            "mpc_h1_max": max(controlled),
            "mpc_minus_without_mean": difference,
            "relative_change_mean_pct": change,
        })
    return summary


def create_accumulated_summary(results):
    """Sumar solamente magnitudes que representan cantidades por intervalo."""
    accumulated = []
    for key, unit in (("CE", "Wh"), ("NEC", "Wh"), ("GHG", "gCO2eq")):
        baseline_total = sum(metric_values(results["Without Control"], key))
        mpc_total = sum(metric_values(results["MPC H1"], key))
        difference = mpc_total - baseline_total
        change = 100 * difference / baseline_total if baseline_total != 0 else float("nan")
        accumulated.append({
            "metric": key,
            "unit": unit,
            "without_control_total": baseline_total,
            "mpc_h1_total": mpc_total,
            "mpc_minus_without_total": difference,
            "relative_change_total_pct": change,
        })
    return accumulated


def format_pct(value):
    return f"{value:+.2f}%" if math.isfinite(value) else "N/A"


def print_summary(summary, accumulated, results):
    print("\nLAB — MÉTRICAS RAW POR ESCENARIO (MEDIA, MÍNIMO Y MÁXIMO)")
    print("-" * 110)
    print(f"{'Métrica':<13} {'Without Control':^40} {'MPC H1':^40} {'Δ media':>12}")
    print(f"{'':13} {'Media':>12} {'Mín':>12} {'Máx':>12} "
          f"{'Media':>12} {'Mín':>12} {'Máx':>12} {'MPC - Base':>12}")
    print("-" * 110)
    for row in summary:
        print(
            f"{row['metric']:<13}"
            f" {row['without_control_mean']:>12.6g}"
            f" {row['without_control_min']:>12.6g}"
            f" {row['without_control_max']:>12.6g}"
            f" {row['mpc_h1_mean']:>12.6g}"
            f" {row['mpc_h1_min']:>12.6g}"
            f" {row['mpc_h1_max']:>12.6g}"
            f" {row['mpc_minus_without_mean']:>+12.6g}"
        )
    print("\nCAMBIO PORCENTUAL DE LA MEDIA (MPC respecto a Without Control)")
    for row in summary:
        print(f"  {row['metric']:<13} {format_pct(row['relative_change_mean_pct']):>12}")

    print("\nLAB — ACUMULADOS DE LOS 48 INTERVALOS")
    print("-" * 90)
    print(f"{'Métrica':<12}{'Unidad':<12}{'Without Control':>19}{'MPC H1':>19}{'Diferencia':>16}{'Cambio %':>12}")
    print("-" * 90)
    for row in accumulated:
        print(
            f"{row['metric']:<12}{row['unit']:<12}"
            f"{row['without_control_total']:>19.6g}"
            f"{row['mpc_h1_total']:>19.6g}"
            f"{row['mpc_minus_without_total']:>+16.6g}"
            f"{format_pct(row['relative_change_total_pct']):>12}"
        )

    print("\nICU raw: UC/PC, sin normalización gaussiana (0.60 = 60 % de utilización).")
    print("CE/NEC: Wh por intervalo; sus acumulados son Wh en 48 h.")
    print("GHG: emisiones por intervalo; el acumulado es la suma de emisiones.")
    print("No se suman GSI, EW, EDE, WCI, PUE ni ICU porque no son cantidades por intervalo.")
    print("El signo del cambio porcentual no implica por sí solo una mejora de sostenibilidad.")
    for name, history in results.items():
        capacity_steps = sum(row["capacity_violation"] for row in history)
        print(f"{name}: pasos con violación de capacidad = {capacity_steps}")
        if name == "MPC H1":
            qos_steps = sum(row["qos_violation"] for row in history)
            avg_ms = 1000 * statistics.mean(row["decision_seconds"] for row in history)
            print(f"MPC H1: pasos con penalización QoS = {qos_steps}; decisión media = {avg_ms:.3f} ms")


def create_plots(results):
    plt.figure(figsize=(12, 5))
    for name, history in results.items():
        plt.plot(
            [row["hour"] for row in history],
            [row["gsi"] for row in history],
            label=name, color=SCENARIOS[name][1], linewidth=1.4,
        )
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUTPUT / "Lab_GSI_TimeSeries.png", dpi=300)
    plt.close()


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = {}
    for name, (filename, _) in SCENARIOS.items():
        path = OUTPUT / f"{filename}_hourly.csv"
        if USE_SAVED_RESULTS:
            if not path.exists():
                raise FileNotFoundError(f"No existe {path}; ejecuta con USE_SAVED_RESULTS=False")
            history = load_csv(path)
            if len(history) != STEPS:
                raise ValueError(f"{path} tiene {len(history)} pasos; se esperaban {STEPS}")
            for key, _, _ in METRICS:
                if key not in history[0]:
                    raise ValueError(f"Falta la métrica {key} en {path}; vuelve a simular con USE_SAVED_RESULTS=False")
        else:
            history = run_scenario(name)
            save_csv(path, history)
        results[name] = history

    summary = create_summary(results)
    accumulated = create_accumulated_summary(results)
    print_summary(summary, accumulated, results)
    save_csv(OUTPUT / "Lab_RawMetrics_Statistics.csv", summary)
    save_csv(OUTPUT / "Lab_Energy_Emissions_Accumulated.csv", accumulated)
    create_plots(results)
    print(f"\nResultados guardados en: {OUTPUT}")


if __name__ == "__main__":
    main()
