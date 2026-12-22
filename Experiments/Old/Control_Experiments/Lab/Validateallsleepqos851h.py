"""Prueba de sensibilidad del auditor QoS: todos los módulos en sleep desde t=0.

Usa exactamente las tablas SERVICE_LEVEL/REQUIRED_SERVICE del MPC y conserva
las demandas por módulo definidas en Experiments.setupLab.baseSystem.
No aplica controles durante la simulación después de t=0.
"""
import csv
from collections import Counter
from pathlib import Path

from Experiments.setupLab import baseSystem
from MPC.control_actions import apply_module_actions
from MPC.mpc_objective import SERVICE_LEVEL, REQUIRED_SERVICE, qos_penalty
from MPC.system_utils import clone_system, direct_icu_ratios

STEPS = 851
DELTA_TIME = 3600
ACTION = 'sleep'
OUTPUT = Path(__file__).resolve().parent / 'AllSleep_QoS_851h'
EPS = 1e-9


def write_csv(path, rows):
    if not rows:
        return
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    if DELTA_TIME <= 0 or DELTA_TIME % 3600 != 0:
        raise ValueError('DELTA_TIME must be a positive whole number of hours')
    if ACTION not in SERVICE_LEVEL:
        raise ValueError(f'Action {ACTION!r} has no SERVICE_LEVEL')

    system = clone_system(baseSystem)
    module_actions = {module_id: ACTION for module_id in system.modules}
    if not module_actions:
        raise ValueError('No modules found in baseSystem')

    # Se configura sleep UNA SOLA VEZ, antes del primer intervalo.
    apply_module_actions(system, module_actions)
    print('Initial actions:', module_actions)
    print('Sleep service:', SERVICE_LEVEL[ACTION])

    step_hours = DELTA_TIME // 3600
    hourly_rows, module_rows = [], []
    per_module = Counter()
    OUTPUT.mkdir(parents=True, exist_ok=True)

    for step in range(STEPS):
        start_hour = step * step_hours
        fails = 0

        # Mismo criterio exacto del MPC: demanda por módulo en cada hora
        # del intervalo y servicio asociado a la acción sleep.
        for module_id, module in system.modules.items():
            for offset in range(step_hours):
                hour = start_hour + offset
                demand = module.getDemand(hour)
                if demand not in REQUIRED_SERVICE:
                    raise ValueError(f'Unknown demand {demand!r} for module {module_id!r}')

                required = REQUIRED_SERVICE[demand]
                delivered = SERVICE_LEVEL[ACTION]
                violation = max(0.0, required - delivered)
                failed = violation > EPS
                fails += int(failed)
                per_module[(str(module_id), 'FAIL' if failed else 'PASS')] += 1

                module_rows.append({
                    'hour': hour, 'module_id': module_id,
                    'demand': demand, 'action': ACTION,
                    'required_service': required,
                    'delivered_service': delivered,
                    'service_deficit': violation,
                    'qos_violation': int(failed)
                })

        # Comprobación adicional: el evaluador oficial debe coincidir.
        official_penalty = qos_penalty(
            system=system,
            moduleActions=module_actions,
            hour=start_hour,
            deltaTime=DELTA_TIME,
            penaltyWeight=50,
        )
        expected_penalty = 50 * sum(
            row['service_deficit'] ** 2
            for row in module_rows[-len(system.modules) * step_hours:]
        )
        if abs(official_penalty - expected_penalty) > 1e-7:
            raise AssertionError('Mismatch between audit and MPC qos_penalty')

        # Dinámica del escenario: nunca se cambia la acción después de t=0.
        _, gsi = system.step(DELTA_TIME)
        icus = direct_icu_ratios(system)
        hourly_rows.append({
            'start_hour': start_hour,
            'end_hour': start_hour + step_hours,
            'gsi': gsi,
            'modules_with_qos_violation': fails,
            'hour_with_qos_violation': int(fails > 0),
            'qos_penalty': official_penalty,
            'capacity_violation': int(any(v > 1 for v in icus.values()))
        })
        if (step + 1) % 50 == 0 or step + 1 == STEPS:
            print(f'[{step + 1}/{STEPS}] GSI={gsi:.6f} | '
                  f'QoS failures={fails} | QoS penalty={official_penalty:.3f}')

    summary = [
        {'metric': 'steps', 'value': STEPS},
        {'metric': 'hours_with_qos_violation',
         'value': sum(row['hour_with_qos_violation'] for row in hourly_rows)},
        {'metric': 'module_hours_with_qos_violation',
         'value': sum(row['qos_violation'] for row in module_rows)},
        {'metric': 'hours_without_qos_violation',
         'value': sum(not row['hour_with_qos_violation'] for row in hourly_rows)},
        {'metric': 'hours_with_capacity_violation',
         'value': sum(row['capacity_violation'] for row in hourly_rows)},
        {'metric': 'mean_gsi',
         'value': sum(row['gsi'] for row in hourly_rows) / STEPS},
    ]
    for (module_id, status), count in sorted(per_module.items()):
        summary.append({'metric': f'module={module_id}/{status}', 'value': count})

    write_csv(OUTPUT / 'qos_hourly.csv', hourly_rows)
    write_csv(OUTPUT / 'qos_by_module_hour.csv', module_rows)
    write_csv(OUTPUT / 'qos_summary.csv', summary)

    print('\n=== ALL SLEEP FROM t=0 — QoS AUDIT ===')
    for row in summary:
        print(f"{row['metric']:<48} {row['value']}")
    print('\nCriterion: SERVICE_LEVEL[sleep] >= REQUIRED_SERVICE[module.getDemand(hour)]')
    print(f'Files: {OUTPUT}')


if __name__ == '__main__':
    main()
