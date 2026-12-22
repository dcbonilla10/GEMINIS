"""Auditoría QoS del escenario Without Control usando el MISMO catálogo del MPC.

Sin modificar el baseline, contrasta sus SR/TR/OS con las configuraciones que
produce cada acción CONTROL_ACTIONS. Como SERVICE_LEVEL sólo asigna puntuaciones
a nombres de acciones (no a controles arbitrarios), utiliza cotas por dominancia:

  PASS_CERTAIN: baseline domina alguna acción cuyo servicio >= demanda.
  FAIL_CERTAIN: alguna acción con servicio < demanda domina al baseline.
  UNDETERMINED: los ficheros del MPC no permiten decidir con certeza.

Dominancia: mayor estado operacional (active > idle > sleep > off), e intervalos
SR y TR menores o iguales (mayor frecuencia). Esta es una HIPÓTESIS de
monotonicidad, no una validación empírica del QoS.

Colocar en la misma ubicación que LabComparison48h.py y ejecutar desde el
entorno del proyecto; no modifica el sistema inicial ni llama a acciones sobre él.
"""
import csv
from collections import Counter
from pathlib import Path

from Experiments.setupLab import baseSystem
from MPC.control_actions import CONTROL_ACTIONS
from MPC.mpc_objective import SERVICE_LEVEL, REQUIRED_SERVICE
from MPC.system_utils import clone_system, direct_icu_ratios

STEPS = 851
DELTA_TIME = 3600
OUTPUT = Path(__file__).resolve().parent / 'WithoutControl_QoS_851h_MPCReference'
OS_RANK = {'off': 0, 'sleep': 1, 'idle': 2, 'active': 3}
EPS = 1e-9


def devs(module):
    return [d for d in module.getAllModuleDevices() if d.deviceType.category == 'dev']


def actual_profile(device):
    return (device.operationalState, device.currentSR, device.currentTR)


def action_profile(device, action_name):
    """Calcula SR, TR, OS de una acción sin afectar el dispositivo baseline."""
    test = clone_system(device)
    action = CONTROL_ACTIONS[action_name]
    test.setControl(action['alphaSR'], action['alphaTR'], action['operationalState'])
    return actual_profile(test)


def dominates(a, b):
    """a >= b en servicio, bajo la hipótesis explícita de monotonicidad."""
    os_a, sr_a, tr_a = a
    os_b, sr_b, tr_b = b
    if OS_RANK[os_a] < OS_RANK[os_b]:
        return False
    if os_b == 'off':
        return True
    if os_a == 'off':
        return False
    return sr_a <= sr_b + EPS and tr_a <= tr_b + EPS


def module_status(module, required):
    sensors = devs(module)
    if not sensors:
        return {'status': 'UNDETERMINED', 'lower': None, 'upper': None,
                'note': 'No dev devices: cannot evaluate service from SR/TR/OS'}
    lows, highs = [], []
    for action, level in SERVICE_LEVEL.items():
        if action not in CONTROL_ACTIONS:
            raise ValueError(f'SERVICE_LEVEL action absent from CONTROL_ACTIONS: {action}')
        base_better = True
        action_better = True
        for sensor in sensors:
            current = actual_profile(sensor)
            reference = action_profile(sensor, action)
            base_better &= dominates(current, reference)
            action_better &= dominates(reference, current)
        if base_better:
            lows.append((level, action))
        if action_better:
            highs.append((level, action))

    lower = max((value for value, _ in lows), default=None)
    upper = min((value for value, _ in highs), default=None)
    if lower is not None and upper is not None and lower > upper + EPS:
        return {'status': 'UNDETERMINED', 'lower': lower, 'upper': upper,
                'note': 'Inconsistent catalog dominance/service ordering'}
    if lower is not None and lower + EPS >= required:
        state = 'PASS_CERTAIN'
    elif upper is not None and upper < required - EPS:
        state = 'FAIL_CERTAIN'
    else:
        state = 'UNDETERMINED'
    return {'status': state, 'lower': lower, 'upper': upper,
            'note': '', 'lower_action': max(lows, default=(None, None))[1],
            'upper_action': min(highs, default=(None, None))[1]}


def write_csv(path, rows, fields):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    if DELTA_TIME <= 0 or DELTA_TIME % 3600 != 0:
        raise ValueError('DELTA_TIME must be a positive whole number of hours')
    system = clone_system(baseSystem)
    for action in CONTROL_ACTIONS:
        if action not in SERVICE_LEVEL:
            raise ValueError(f'No SERVICE_LEVEL for {action}')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    hours = []
    modules = []
    per_module = Counter()
    step_hours = DELTA_TIME // 3600
    for step in range(STEPS):
        start_hour = step * step_hours
        statuses = []
        for module_id, module in system.modules.items():
            if not hasattr(module, 'getDemand'):
                raise AttributeError(f'Module {module_id!r} lacks getDemand(hour)')
            demands = [module.getDemand(start_hour + offset)
                       for offset in range(step_hours)]
            if any(d not in REQUIRED_SERVICE for d in demands):
                raise ValueError(f'Invalid demand(s) for {module_id}: {demands}')
            required = max(REQUIRED_SERVICE[d] for d in demands)
            analysis = module_status(module, required)
            statuses.append(analysis['status'])
            per_module[(str(module_id), analysis['status'])] += 1
            modules.append({'start_hour': start_hour, 'end_hour': start_hour + step_hours,
                            'module_id': module_id, 'demands': '/'.join(demands),
                            'required_service': required, 'status': analysis['status'],
                            'service_lower_bound': analysis['lower'],
                            'service_upper_bound': analysis['upper'],
                            'lower_reference_action': analysis.get('lower_action', ''),
                            'upper_reference_action': analysis.get('upper_action', ''),
                            'note': analysis['note']})
        _, gsi = system.step(DELTA_TIME)
        icus = direct_icu_ratios(system)
        hours.append({'end_hour': start_hour + step_hours, 'gsi': gsi,
                      'modules_pass': statuses.count('PASS_CERTAIN'),
                      'modules_fail': statuses.count('FAIL_CERTAIN'),
                      'modules_undetermined': statuses.count('UNDETERMINED'),
                      'hour_confirmed_violation': int('FAIL_CERTAIN' in statuses),
                      'hour_all_modules_confirmed_pass': int(bool(statuses) and all(s == 'PASS_CERTAIN' for s in statuses)),
                      'hour_any_undetermined': int('UNDETERMINED' in statuses),
                      'capacity_violation': int(any(v > 1 for v in icus.values()))})
        if (step + 1) % 50 == 0 or step + 1 == STEPS:
            print(f'[{step + 1}/{STEPS}] GSI={gsi:.6f} | '
                  f'fail={hours[-1]["modules_fail"]}, uncertain={hours[-1]["modules_undetermined"]}')

    write_csv(OUTPUT / 'qos_hourly.csv', hours, list(hours[0]))
    write_csv(OUTPUT / 'qos_by_module_hour.csv', modules, list(modules[0]))
    summary = [{'metric': 'steps', 'value': len(hours)},
               {'metric': 'hours_with_confirmed_violation', 'value': sum(r['hour_confirmed_violation'] for r in hours)},
               {'metric': 'hours_with_all_modules_confirmed_pass', 'value': sum(r['hour_all_modules_confirmed_pass'] for r in hours)},
               {'metric': 'hours_with_undetermined_modules', 'value': sum(r['hour_any_undetermined'] for r in hours)},
               {'metric': 'module_hours_confirmed_violation', 'value': sum(r['modules_fail'] for r in hours)},
               {'metric': 'module_hours_undetermined', 'value': sum(r['modules_undetermined'] for r in hours)},
               {'metric': 'hours_with_capacity_violation', 'value': sum(r['capacity_violation'] for r in hours)}]
    for (mid, status), count in sorted(per_module.items()):
        summary.append({'metric': f'module={mid}/{status}', 'value': count})
    write_csv(OUTPUT / 'qos_summary.csv', summary, ['metric', 'value'])
    print('\n=== WITHOUT CONTROL — QoS audit vs MPC service definitions ===')
    for r in summary:
        print(f'{r["metric"]:<52} {r["value"]}')
    print('\nPASS_CERTAIN and FAIL_CERTAIN rely on monotonic service with OS and SR/TR.')
    print('UNDETERMINED is NOT counted as a violation or a pass.')
    print(f'CSVs in {OUTPUT}')


if __name__ == '__main__':
    main()
