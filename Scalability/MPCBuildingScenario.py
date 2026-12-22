from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import matplotlib.pyplot as plt

from Experiments.setupBuilding import system as baseSystem
from MPC.control_actions import apply_module_actions
from MPC.mpc_controller import choose_best_action_horizon_1_spatial_beam
from Scalability.ScalabilityAssessment import scalability_analysis, create_deployment_branches
from Scalability.ScalabilityLab import replicate_module, plot_pareto_front


def print_pareto_front(results):
    print("\nPARETO FRONT")
    for scenario in results["paretoFront"]:
        print(f'{scenario["selectedModules"]} | '
              f'Modules: {scenario["numberOfModules"]} | '
              f'GSI: {scenario["GSI"]:.6f}')


def run_deployment_branches(branches, deltaTime, simulation_steps):
    for branch in branches:
        selected = ", ".join(branch["selectedModules"]) or "No additional modules"

        if not branch["feasible"]:
            print(f"\nBranch rejected: {selected}")
            continue

        branchSystem = deepcopy(branch["system"])
        decisionHour = branch["decisionHour"]
        firstStepValue = decisionHour * 3600 / deltaTime
        firstStep = round(firstStepValue)

        if abs(firstStepValue - firstStep) > 1e-9:
            raise ValueError("Decision hour must coincide with a simulation-step boundary")

        branchHours = []
        branchGSI = []
        branchRaw = []
        branchNormalized = []
        terminationReason = "Configured horizon completed"

        print(f"\nRUNNING BRANCH: {selected}")
        print(f"Starting hour: {decisionHour:.1f}")

        # Record the decision state and then advance, just as in the baseline.
        for step in range(firstStep, simulation_steps + 1):
            hour = step * deltaTime / 3600
            print(step)

            try:
                raw = branchSystem.calculateRawState(deltaTime)
                state = branchSystem.calculateNormalizedState(deltaTime)
                gsi = branchSystem.calculateGSI(state)

            except (ValueError, ZeroDivisionError) as error:
                terminationReason = f"Assessment failed at hour {hour}: {error}"
                print(terminationReason)
                break

            branchHours.append(hour)
            branchGSI.append(gsi)
            branchRaw.append(raw)
            branchNormalized.append(state)

            if step == simulation_steps:
                break

            try:
                advance_with_mpc(
                    system=branchSystem,
                    deltaTime=deltaTime,
                    hour=hour,
                )
            except (ValueError, ZeroDivisionError) as error:
                terminationReason = (f"Simulation stopped during interval "
                                     f"{hour}–{hour + deltaTime / 3600}: {error}")
                print(terminationReason)
                break

        branch["hours"] = branchHours
        branch["gsi_values"] = branchGSI
        branch["raw_values"] = branchRaw
        branch["normalized_values"] = branchNormalized
        branch["completedIntervals"] = max(0, len(branchHours) - 1)
        branch["finalHour"] = branchHours[-1] if branchHours else decisionHour
        branch["terminationReason"] = terminationReason

        print(f'Completed branch intervals: {branch["completedIntervals"]}')
        print(f'Last recorded hour: {branch["finalHour"]:.1f}')
        print(f"Termination: {terminationReason}")

    return branches


def plot_gsi_branches(hours, gsi_values, branches, decisionHour):
    fig, ax = plt.subplots(figsize=(10, 5.5), layout="constrained")

    ax.plot(hours, gsi_values, label="No additional modules", linewidth=1.5)

    for branch in branches or []:
        # The empty alternative reproduces the baseline already plotted.
        if not branch["feasible"] or not branch["selectedModules"]:
            continue
        if not branch.get("hours"):
            continue
        ax.plot(branch["hours"], branch["gsi_values"], label=", ".join(branch["selectedModules"]), linewidth=1.3, )

    if branches:
        ax.set_title(f"Deployment alternatives from hour {decisionHour:g}")
    ax.set_xlabel("Time (h)")
    ax.set_ylabel("GSI")
    ax.ticklabel_format(axis="y", style="plain", useOffset=False)
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    plt.show()
    plt.close(fig)

def plot_branch_vs_baseline(hours, gsi_values, branches):
    baselineByHour = dict(zip(hours, gsi_values))

    acceptedBranches = [
        branch
        for branch in branches or []
        if branch["feasible"]
        and branch["selectedModules"]
        and branch.get("hours")
    ]

    if not acceptedBranches:
        print("No deployment branches available to compare.")
        return

    fig, axes = plt.subplots(
        len(acceptedBranches),
        1,
        figsize=(10, 3.5 * len(acceptedBranches)),
        squeeze=False,
        layout="constrained",
    )

    for ax, branch in zip(axes[:, 0], acceptedBranches):
        # Compare only times recorded by both executions.
        pairedValues = [
            (hour, branchGSI, baselineByHour[hour])
            for hour, branchGSI in zip(
                branch["hours"],
                branch["gsi_values"],
            )
            if hour in baselineByHour
        ]

        if not pairedValues:
            ax.set_visible(False)
            continue

        comparisonHours, branchGSI, baselineGSI = zip(
            *pairedValues
        )

        ax.plot(
            comparisonHours,
            baselineGSI,
            color="black",
            linewidth=1.4,
            linestyle="-",
            label="No additional modules",
        )

        ax.plot(
            comparisonHours,
            branchGSI,
            color="C0",
            linewidth=1.4,
            linestyle="-",
            label="Deployment branch",
        )

        ax.set_title(
            ", ".join(branch["selectedModules"])
        )
        ax.set_xlabel("Time (h)")
        ax.set_ylabel("GSI")

        ax.ticklabel_format(
            axis="y",
            style="plain",
            useOffset=False,
        )

        ax.grid(axis="y", alpha=0.3)
        ax.legend()

    plt.show()
    plt.close(fig)

def plot_gsi_difference(hours, gsi_values, branches):
    baselineByHour = dict(zip(hours, gsi_values))

    fig, ax = plt.subplots(
        figsize=(10, 5.5),
        layout="constrained",
    )

    ax.axhline(
        0,
        color="black",
        linewidth=1.2,
        label="MPC without deployment",
    )

    for branch in branches or []:
        if (
            not branch["feasible"]
            or not branch["selectedModules"]
            or not branch.get("hours")
        ):
            continue

        comparisonHours = []
        differences = []

        for hour, branchGSI in zip(
            branch["hours"],
            branch["gsi_values"],
        ):
            if hour in baselineByHour:
                comparisonHours.append(hour)
                differences.append(
                    branchGSI - baselineByHour[hour]
                )

        if not comparisonHours:
            continue

        ax.plot(
            comparisonHours,
            differences,
            linewidth=1.4,
            linestyle="-",
            label=", ".join(branch["selectedModules"]),
        )

    ax.set_xlabel("Time (h)")
    ax.set_ylabel(r"$\Delta GSI$ (branch − baseline)")

    ax.ticklabel_format(
        axis="y",
        style="sci",
        scilimits=(0, 0),
        useOffset=False,
    )

    ax.grid(axis="y", alpha=0.3)
    ax.legend()

    plt.show()
    plt.close(fig)

def advance_with_mpc(system, deltaTime, hour):
    decision = choose_best_action_horizon_1_spatial_beam(
        system=system,
        deltaTime=deltaTime,
        hour=hour,
        beamWidth=10,
    )

    if not decision["bestResult"]["valid"]:
        raise ValueError(
            "MPC did not find a valid operational configuration"
        )

    apply_module_actions(
        system=system,
        moduleActions=decision["bestModuleActions"],
    )

    return system.step(deltaTime)

def main():
    deltaTime = 3600
    simulation_steps = 1200

    system = deepcopy(baseSystem)

    candidateModules = [replicate_module(system.getModule("ENV3"), "ENV4"),
        replicate_module(system.getModule("OCC"), "OCC_New"), replicate_module(system.getModule("HVAC2"), "HVAC3"),
        replicate_module(system.getModule("CAM2"), "CAM3"), ]

    scalabilityHour = 400
    decisionHour = 450

    scalabilityFuture = None
    scalabilityResults = None
    scalabilityReported = False
    snapshotHour = None
    deploymentBranches = None
    actualDecisionHour = None

    hours = []
    gsi_values = []

    with ThreadPoolExecutor(max_workers=1) as executor:
        for step in range(simulation_steps+1):
            print(step)
            hour = step * deltaTime / 3600

            try:
                raw = system.calculateRawState(deltaTime)
                state = system.calculateNormalizedState(deltaTime)
                gsi = system.calculateGSI(state)

            except (ValueError, ZeroDivisionError) as error:
                print(f"Assessment failed at hour {hour}: {error}")
                break

            if step == 0:
                print(f"Network capacity: {system.NetPC()}")
                print(f"Total traffic: {system.TotalTraffic()}")

            hours.append(hour)
            gsi_values.append(gsi)

            # The state at this hour is consistent: the next step has not begun.
            if scalabilityFuture is None and hour >= scalabilityHour:
                snapshotHour = hour
                systemSnapshot = deepcopy(system)
                candidateSnapshot = deepcopy(candidateModules)

                scalabilityFuture = executor.submit(scalability_analysis, system=systemSnapshot,
                    candidateModules=candidateSnapshot, deltaTime=deltaTime, )
                print(f"Scalability analysis requested at hour {snapshotHour:.1f}")

            if scalabilityFuture is not None and not scalabilityReported and scalabilityFuture.done():
                scalabilityReported = True
                try:
                    scalabilityResults = scalabilityFuture.result()
                    print(f"Scalability analysis completed. "
                          f"Snapshot hour: {snapshotHour:.1f}. "
                          f"Current simulation hour: {hour:.1f}.")
                    print_pareto_front(scalabilityResults)
                except Exception as error:
                    print(f"Scalability analysis failed: {error}")

            if deploymentBranches is None and scalabilityResults is not None and hour >= decisionHour:
                actualDecisionHour = hour
                deploymentBranches = create_deployment_branches(system=system, candidateModules=candidateModules,
                    paretoFront=scalabilityResults["paretoFront"], deltaTime=deltaTime,
                    decisionHour=actualDecisionHour, )
                print(f"\nDEPLOYMENT BRANCHES AT HOUR {actualDecisionHour:.1f}")
                for branch in deploymentBranches:
                    selected = ", ".join(branch["selectedModules"]) or "No additional modules"
                    if branch["feasible"]:
                        print(f'{selected} | Accepted | GSI: {branch["GSI"]:.6f}')
                    else:
                        print(f'{selected} | Rejected | {"; ".join(branch["errors"])}')
                print("Original system modules:", list(system.modules))

            if step == simulation_steps:
                print(f"Simulation completed at hour {hour}")
                break

            try:
                advance_with_mpc(system=system, deltaTime=deltaTime, hour=hour, )
            except (ValueError, ZeroDivisionError) as error:
                print(f"Simulation stopped during interval "
                      f"{hour}–{hour + deltaTime / 3600}: {error}")
                break

    if scalabilityFuture is not None and not scalabilityReported:
        try:
            scalabilityResults = scalabilityFuture.result()
            print(f"Scalability result collected after simulation ended. Snapshot hour: {snapshotHour:.1f}.")
            print_pareto_front(scalabilityResults)
        except Exception as error:
            print(f"Scalability analysis failed: {error}")

    if deploymentBranches is not None:
        run_deployment_branches(branches=deploymentBranches, deltaTime=deltaTime, simulation_steps=simulation_steps, )
    else:
        print("No deployment branches were created during the simulation.")

    plot_branch_vs_baseline(
        hours,
        gsi_values,
        deploymentBranches,
    )

    plot_gsi_difference(hours,gsi_values,deploymentBranches)

    reference = dict(zip(hours, gsi_values))
    for branch in deploymentBranches or []:
        if branch["feasible"] and not branch["selectedModules"]:
            if branch.get("hours") != [h for h in hours if h >= branch["decisionHour"]]:
                raise AssertionError("Reference branch and baseline have different recorded hours")
            if any(value != reference[h] for h, value in zip(branch["hours"], branch["gsi_values"])):
                raise AssertionError("Reference branch does not reproduce baseline GSI")
            print("PASS | No-deployment branch reproduces baseline GSI")

    plt.rcParams.update({"font.size": 12, "axes.labelsize": 13, "legend.fontsize": 10})
    if hours:
        plot_gsi_branches(hours, gsi_values, deploymentBranches, actualDecisionHour)
    if scalabilityResults is not None:
        plot_pareto_front(scalabilityResults)

    return hours, gsi_values


if __name__ == "__main__":
    main()
