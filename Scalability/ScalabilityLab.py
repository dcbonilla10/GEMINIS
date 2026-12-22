from copy import deepcopy
import matplotlib.pyplot as plt

from Experiments.setupLab import baseSystem
from Scalability.ScalabilityAssessment import scalability_analysis


def replicate_module(originalModule, newModuleId):
    newModule = deepcopy(originalModule)

    newModule.moduleId = newModuleId
    newModule.moduleName = f"{originalModule.moduleName} replica"

    for group in newModule.moduleDevices.values():
        group.moduleId = newModuleId
        group.remainingLifetime = group.deviceType.lifespanMax

    return newModule


def plot_pareto_front(results):
    feasible = [scenario for scenario in results["scenarios"] if scenario["feasible"]]

    pareto = results["paretoFront"]

    fig, ax = plt.subplots(figsize=(8, 5), layout="constrained", )

    ax.scatter([scenario["numberOfModules"] for scenario in feasible], [scenario["GSI"] for scenario in feasible],
        color="0.6", s=55, label="Feasible configurations", zorder=2, )

    ax.plot([scenario["numberOfModules"] for scenario in pareto], [scenario["GSI"] for scenario in pareto], color="C0",
        marker="o", linewidth=1.5, label="Pareto front", zorder=3, )

    for scenario in pareto:
        label = (", ".join(scenario["selectedModules"]) or "No additional modules")

        ax.annotate(label, xy=(scenario["numberOfModules"], scenario["GSI"],), xytext=(0, 12),
            textcoords="offset points", ha="center", fontsize=10, )

    maximumModules = max(scenario["numberOfModules"] for scenario in results["scenarios"])

    ax.set_xticks(range(maximumModules + 1))
    ax.set_xlim(-0.5, maximumModules + 0.5)
    ax.set_xlabel("Number of admitted modules")
    ax.set_ylabel("GSI")
    ax.ticklabel_format(axis="y", style="plain", useOffset=False, )

    ax.margins(y=0.25)
    ax.grid(axis="y", alpha=0.3)
    ax.legend()

    plt.show()
    plt.close(fig)


def main():
    system = deepcopy(baseSystem)

    candidateModules = [replicate_module(system.getModule("A"), "A_new"),
        replicate_module(system.getModule("B"), "B_new"), replicate_module(system.getModule("C"), "C_new"),
        replicate_module(system.getModule("cam"), "cam_new"), ]

    results = scalability_analysis(system=system, candidateModules=candidateModules, deltaTime=3600, )

    print("\nALL SCENARIOS")
    print("Modules | Count | Feasible | GSI / Error")

    for scenario in results["scenarios"]:
        selected = ", ".join(scenario["selectedModules"]) or "None"

        if scenario["feasible"]:
            detail = f'{scenario["GSI"]:.6f}'
        else:
            detail = "; ".join(scenario["errors"])

        print(f'{selected} | '
              f'{scenario["numberOfModules"]} | '
              f'{scenario["feasible"]} | '
              f'{detail}')

    print("\nPARETO FRONT")
    print("Modules | Count | GSI")

    for scenario in results["paretoFront"]:
        selected = ", ".join(scenario["selectedModules"]) or "None"

        print(f'{selected} | '
              f'{scenario["numberOfModules"]} | '
              f'{scenario["GSI"]:.6f}')

    print("\nOriginal system modules:")
    print(list(system.modules))
    plot_pareto_front(results)


if __name__ == "__main__":
    main()
