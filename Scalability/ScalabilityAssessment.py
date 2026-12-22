from copy import deepcopy
from itertools import combinations
from math import isfinite


def evaluate_scenario(system, deltaTime):
    capacityChecks = {"CPU": (system.CpuUC(), system.CpuPC()), "Memory": (system.MemUC(), system.MemPC()),
        "Storage": (system.usedStorage, system.StoPC()), }
    errors = []
    for resource, (used, provided) in capacityChecks.items():
        if (not isfinite(used) or not isfinite(provided) or used < 0 or provided < 0):
            errors.append(f"Invalid {resource} capacity values")
        elif used > provided:
            errors.append(f"{resource} capacity exceeded: used={used}, provided={provided}")
    networkUtilization = system.ICUNet()
    if not isfinite(networkUtilization) or networkUtilization < 0:
        errors.append("Invalid network utilization")
    elif networkUtilization > 1:
        errors.append(f"Network capacity exceeded: utilization={networkUtilization}")
    if errors:
        return {"feasible": False, "errors": errors, "raw": None, "normalized": None, "GSI": None}
    raw = system.calculateRawState(deltaTime=deltaTime)
    normalized = system.calculateNormalizedState(deltaTime=deltaTime)
    gsi = system.calculateGSI(normalized)
    return {"feasible": True, "errors": [], "raw": raw, "normalized": normalized, "GSI": gsi}


def get_pareto_front(scenarios):
    feasibleScenarios = [s for s in scenarios if s["feasible"]]
    paretoFront = []
    for scenario in feasibleScenarios:
        dominated = False
        for other in feasibleScenarios:
            atLeastAsGood = (
                        other["GSI"] >= scenario["GSI"] and other["numberOfModules"] >= scenario["numberOfModules"])
            strictlyBetter = (other["GSI"] > scenario["GSI"] or other["numberOfModules"] > scenario["numberOfModules"])
            if atLeastAsGood and strictlyBetter:
                dominated = True
                break
        if not dominated:
            paretoFront.append(scenario)
    return sorted(paretoFront, key=lambda s: (s["numberOfModules"], -s["GSI"]))


def scalability_analysis(system, candidateModules, deltaTime=3600):
    if not isfinite(deltaTime) or deltaTime <= 0:
        raise ValueError("deltaTime must be finite and positive")
    candidateModules = list(candidateModules)
    candidateIds = [module.moduleId for module in candidateModules]
    if len(candidateIds) != len(set(candidateIds)):
        raise ValueError("Candidate modules must have unique module IDs")
    if set(candidateIds).intersection(system.modules):
        raise ValueError("Candidate module IDs must differ from deployed module IDs")
    systemSnapshot = deepcopy(system)
    candidateModules = deepcopy(candidateModules)
    scenarios = []
    for numberOfModules in range(len(candidateModules) + 1):
        for selectedModules in combinations(candidateModules, numberOfModules):
            scenarioSystem = deepcopy(systemSnapshot)
            for module in selectedModules:
                scenarioSystem.addModule(deepcopy(module))
            try:
                evaluation = evaluate_scenario(scenarioSystem, deltaTime)
            except (ValueError, ZeroDivisionError) as error:
                evaluation = {"feasible": False, "errors": [str(error)], "raw": None, "normalized": None, "GSI": None}
            scenarios.append(
                {"selectedModules": [module.moduleId for module in selectedModules], "numberOfModules": numberOfModules,
                    "system": scenarioSystem, **evaluation, })
    return {"scenarios": scenarios, "paretoFront": get_pareto_front(scenarios)}


def create_deployment_branches(system, candidateModules, paretoFront, deltaTime, decisionHour):
    decisionSnapshot = deepcopy(system)
    candidatesById = {module.moduleId: module for module in candidateModules}
    branches = []
    for alternative in paretoFront:
        selectedIds = list(alternative["selectedModules"])
        branchSystem = deepcopy(decisionSnapshot)
        try:
            for moduleId in selectedIds:
                branchSystem.addModule(deepcopy(candidatesById[moduleId]))
            evaluation = evaluate_scenario(branchSystem, deltaTime)
        except (ValueError, ZeroDivisionError) as error:
            evaluation = {"feasible": False, "errors": [str(error)], "raw": None, "normalized": None, "GSI": None}
        branches.append(
            {"selectedModules": selectedIds, "numberOfModules": len(selectedIds), "decisionHour": decisionHour,
                "system": branchSystem if evaluation["feasible"] else None, **evaluation, })
    return branches
