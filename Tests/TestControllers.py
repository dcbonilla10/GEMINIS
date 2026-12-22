"""Verify one-step MPC selection and MAB learning/evaluation on the laboratory."""

from copy import deepcopy
from itertools import product
from math import isclose
import pickle

from Experiments.setupLab import baseSystem
from MPC.control_actions import apply_module_actions
from MPC.mpc_controller import choose_best_action_horizon_1
from MAB.epsilon_greedy import EpsilonGreedyBandit
from MAB.mab_actions import arm_to_key, get_valid_arm_keys
from MAB.mab_simulation import run_episode
from TestControlActions import reference


# Independent policy references for the laboratory at hour zero.
PROFILES = {
    "active_high": 1.0, "active_mid": 0.9, "active_low": 0.8,
    "idle_high": 0.65, "idle_mid": 0.5, "idle_low": 0.35, "sleep": 0.1,
}
REQUIRED = {"A": 0.1, "B": 0.5, "C": 0.8, "cam": 0.8}


def main():
    checks = []

    def check(name, expected, observed):
        passed = (isclose(expected, observed, rel_tol=1e-9, abs_tol=1e-12)
                  if isinstance(expected, float) else expected == observed)
        checks.append(passed)
        print(f"{'PASS' if passed else 'FAIL'} | {name} | {expected} | {observed}")

    system = deepcopy(baseSystem)
    before = pickle.dumps(system)
    module_ids = list(REQUIRED)
    candidates = product(*[
        [name for name, service in PROFILES.items() if service >= REQUIRED[module_id]]
        for module_id in module_ids
    ])
    reference_costs = {}
    for profiles in candidates:
        actions = dict(zip(module_ids, profiles))
        candidate = deepcopy(system)
        apply_module_actions(candidate, actions)
        candidate.step(3600)
        raw, _, gsi, _ = reference(candidate, 3600)
        capacity_penalty = 100 * sum(
            max(0, raw[metric] - 1) ** 2
            for metric in ("ICU_cpu", "ICU_mem", "ICU_stor", "ICU_net")
        )
        qos_penalty = 50 * sum(
            max(0, REQUIRED[module_id] - PROFILES[actions[module_id]]) ** 2
            for module_id in module_ids
        )
        reference_costs[arm_to_key(actions)] = 1 - gsi + capacity_penalty + qos_penalty

    result = choose_best_action_horizon_1(system, 3600, 0)
    selected = arm_to_key(result["bestModuleActions"])
    minimum = min(reference_costs.values())
    check("MPC: original system preserved", True, before == pickle.dumps(system))
    # Avoid printing the serialized infrastructure in the report.
    check("MPC: number of evaluated configurations", len(reference_costs),
          result["evaluatedCombinations"])
    check("MPC: selected action is admissible", True, selected in reference_costs)
    check("MPC: selected reference cost", minimum, reference_costs[selected])
    check("MPC: reported cost", minimum, result["bestResult"]["cost"])
    check("MPC: selected result is valid", True, result["bestResult"]["valid"])

    valid_keys = get_valid_arm_keys(deepcopy(baseSystem), 0, 3600)
    agent = EpsilonGreedyBandit(alpha=0.1, seed=42)
    agent.register_arms(valid_keys)
    arm = valid_keys[0]
    other = valid_keys[1]
    agent.Q[arm], agent.N[arm] = 0.4, 5
    untouched = (agent.Q[other], agent.N[other])
    agent.update(arm, 0.8)
    check("MAB: updated arm value", 0.44, agent.Q[arm])
    check("MAB: updated visit count", 6, agent.N[arm])
    check("MAB: unselected arm preserved", untouched, (agent.Q[other], agent.N[other]))

    excluded = arm_to_key({module_id: "sleep" for module_id in module_ids})
    check("MAB: excluded arm violates hour-zero requirements", False, excluded in valid_keys)
    agent.register_arm(excluded)
    agent.Q[excluded] = 1.0
    best = valid_keys[-1]
    agent.Q[best] = 0.9
    selected_arm, value = agent.get_best_arm(valid_keys)
    check("MAB: best admissible arm selected", best, selected_arm)
    check("MAB: selected value", 0.9, value)

    values_before, counts_before = agent.Q.copy(), agent.N.copy()
    evaluation_system = deepcopy(baseSystem)
    types = {
        group.deviceType.deviceName
        for module in evaluation_system.modules.values()
        for group in module.moduleDevices.values()
    } | {group.deviceType.deviceName for group in evaluation_system.sharedDevices.values()}
    history = run_episode(
        evaluation_system, agent, 3600, 1,
        [{name: 1.0 for name in types}], learning=False, verbose=False,
    )
    check("MAB: one evaluation interval completed", 1, len(history))
    check("MAB: values frozen during evaluation", True, values_before == agent.Q)
    check("MAB: counts frozen during evaluation", True, counts_before == agent.N)
    expected_system = deepcopy(baseSystem)
    apply_module_actions(expected_system, dict(best))
    for module_id in dict(best):
        # Compare operational fields against a separately applied expected action.
        expected_system = deepcopy(baseSystem)
        apply_module_actions(expected_system, dict(best))
        for group_id, actual in evaluation_system.modules[module_id].moduleDevices.items():
            expected = expected_system.modules[module_id].moduleDevices[group_id]
            check(f"MAB: applied configuration {module_id}/{group_id}",
                  (expected.operationalState, expected.currentSR, expected.currentTR),
                  (actual.operationalState, actual.currentSR, actual.currentTR))

    print(f"\n{sum(checks)}/{len(checks)} checks passed.")
    print(f"MPC reference minimum cost: {minimum:.12g}")
    return int(not all(checks))


if __name__ == "__main__":
    raise SystemExit(main())

