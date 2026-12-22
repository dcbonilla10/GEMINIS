import copy
import time
import statistics
import csv
from pathlib import Path
from datetime import datetime
from statistics import mean
import matplotlib.pyplot as plt

from MPC.Disturbances import generate_energy_disturbances_by_device_type
from MPC.control_actions import apply_module_actions
from MAB.mab_actions import get_valid_arm_keys, key_to_arm
from MAB.epsilon_greedy import EpsilonGreedyBandit
from Experiments.setupBuilding import system as baseSystem

# ==========================================================
# Common device types
# ==========================================================

DEVICE_TYPE_NAMES = ["SensorA", "SensorB", "SensorC", "camera", "ApA", "ApB", "ServA", "ServB"]

# Storage policy and initial occupancy are defined in the imported infrastructure.


# ==========================================================
# Execute one MAB episode
# ==========================================================

def run_episode(system, bandit, deltaTime, totalHours, disturbances, learning=True, verbose=False, history=None, csvFile=None):
    if history is None:
        history = []
    writer = None

    stepHours = (deltaTime / 3600)

    totalSteps = int(totalHours / stepHours)

    for step in range(totalSteps):
        print(f"Running step", {step}, "from", {totalSteps})
        hour = (step * stepHours)

        # ==================================================
        # 1. Get QoS-valid actions
        # ==================================================

        decisionStart = time.perf_counter()
        validArmKeys = (get_valid_arm_keys(system=system, hour=hour, deltaTime=deltaTime))

        if not validArmKeys:
            raise ValueError(f"No valid MAB arms "
                             f"available at hour {hour}")

        # ==================================================
        # 2. Select action
        # ==================================================

        if learning:
            print("learning arm")
            (selectedArmKey, selectionType) = (bandit.select_arm(validArmKeys))

        else:

            # ----------------------------------------------
            # Evaluation:
            # no exploration, select best learned arm only
            # ----------------------------------------------
            print("exploting arm")
            (selectedArmKey, estimatedReward) = (bandit.get_best_arm(validArmKeys))

            selectionType = ("evaluation")

        decisionTime = time.perf_counter() - decisionStart
        selectedArm = (key_to_arm(selectedArmKey))

        estimatedRewardBefore = (bandit.get_value(selectedArmKey))

        timesSelectedBefore = (bandit.get_count(selectedArmKey))

        # ==================================================
        # 3. Apply selected action
        # ==================================================

        apply_module_actions(system=system, moduleActions=selectedArm)

        # ==================================================
        # 4. Execute disturbed plant
        # ==================================================

        energyMultipliers = (disturbances[step])

        (state, actualGSI) = (
            system.stepWithEnergyDisturbance(deltaTime=deltaTime, energyMultipliers=energyMultipliers))

        reward = (actualGSI)

        # ==================================================
        # 5. Learn only during training
        # ==================================================

        if learning:

            updateInfo = (bandit.update(armKey=selectedArmKey, reward=reward))

            estimatedRewardAfter = (updateInfo["newValue"])

            timesSelectedAfter = (updateInfo["count"])

        else:

            estimatedRewardAfter = (estimatedRewardBefore)

            timesSelectedAfter = (timesSelectedBefore)

        # ==================================================
        # 6. Current system status
        # ==================================================

        icuStor = (system.ICUSto())

        usedStorage = (system.usedStorage)

        # ==================================================
        # 7. Save history
        # ==================================================

        history.append({"step": step,
                        "hour": hour,
                        "selectedArmKey": selectedArmKey,
                        "selectedArm": selectedArm.copy(),
                        "selectionType": selectionType,
                        "reward": reward,
                        "actualGSI": actualGSI,
                        "estimatedRewardBefore": estimatedRewardBefore,
                        "estimatedRewardAfter": estimatedRewardAfter,
                        "timesSelectedBefore": timesSelectedBefore,
                        "timesSelectedAfter": timesSelectedAfter,
                        "validArmCount": len(validArmKeys),
                        "icuStor": icuStor,
                        "usedStorage": usedStorage,
                        "energyMultipliers": energyMultipliers.copy()})

        raw = system.calculateRawState(deltaTime, energyMultipliers)
        row = history[-1]
        row["decisionTime"] = decisionTime
        row.update({f"raw_{name}": value for name, value in raw.items()})
        row.update({f"normalized_{name}": value for name, value in state.items()})
        if csvFile is not None:
            flat = {key: value for key, value in row.items()
                    if key not in ("selectedArmKey", "selectedArm", "energyMultipliers")}
            flat.update({f"action_{name}": value for name, value in selectedArm.items()})
            flat.update({f"disturbance_{name}": value for name, value in energyMultipliers.items()})
            if writer is None:
                writer = csv.DictWriter(csvFile, fieldnames=list(flat))
                writer.writeheader()
            writer.writerow(flat)
            csvFile.flush()

        # ==================================================
        # 8. Optional output
        # ==================================================

        if verbose:
            print()
            print("----------------------------------------------------------")
            print(f"[MAB] Hour {hour:.1f}")
            print("----------------------------------------------------------")
            print(f"Selection type:        "
                  f"{selectionType}")
            print(f"Valid arms:            "
                  f"{len(validArmKeys)}")
            print(f"Selected arm:          "
                  f"{selectedArm}")
            print()
            print(f"Observed GSI / reward: "
                  f"{reward:.6f}")
            print(f"Q before:              "
                  f"{estimatedRewardBefore:.6f}")
            print(f"Q after:               "
                  f"{estimatedRewardAfter:.6f}")
            print(f"Times selected:         "
                  f"{timesSelectedAfter}")
            print()
            print(f"ICUStor:                "
                  f"{icuStor:.6f}")
            print(f"Storage:                "
                  f"{usedStorage:.2f}")
    return history


# ==========================================================
# Train MAB
# ==========================================================

def train_mab(deltaTime, episodes=500, hoursPerEpisode=24, epsilon=0.10, alpha=0.10, baseSeed=42):
    bandit = (EpsilonGreedyBandit(epsilon=epsilon, alpha=alpha, seed=baseSeed))
    stepHours = (deltaTime / 3600)
    totalSteps = int(hoursPerEpisode / stepHours)
    trainingHistory = []
    startTime = (time.perf_counter())

    for episode in range(episodes):
        print(f"Episode:", {episode}, "from", {episodes})
        # ==================================================
        # New system every episode
        # ==================================================

        system = copy.deepcopy(baseSystem)

        # ==================================================
        # Different disturbance realization every episode
        # ==================================================

        episodeSeed = (baseSeed + episode)

        disturbances = generate_energy_disturbances_by_device_type(deviceTypeNames=DEVICE_TYPE_NAMES, totalSteps=totalSteps,
                maxVariation=0.10, persistence=0.80, seed=episodeSeed)

        episodeHistory = run_episode(system=system, bandit=bandit, deltaTime=deltaTime, totalHours=hoursPerEpisode,
            disturbances=disturbances, learning=True, verbose=False)

        trainingHistory.extend(episodeHistory)

        # ==================================================
        # Progress output
        # ==================================================

        episodeRewards = [row["reward"] for row in episodeHistory]

        meanEpisodeReward = (statistics.mean(episodeRewards))

        if (episode == 0 or (episode + 1) % 10 == 0 or episode == episodes - 1):
            visitedArms = sum(1 for count in bandit.N.values() if count > 0)

            print(f"Episode "
                  f"{episode + 1:>3}/"
                  f"{episodes} | "
                  f"Mean GSI = "
                  f"{meanEpisodeReward:.6f} | "
                  f"Visited arms = "
                  f"{visitedArms}")

    elapsedTime = (time.perf_counter() - startTime)

    return (bandit, trainingHistory, elapsedTime)


# ==========================================================
# Evaluate trained MAB
# ==========================================================

def evaluate_mab(bandit, deltaTime, totalHours=1217, seed=42, verbose=False, csvFile=None):
    system = copy.deepcopy(baseSystem)
    totalSteps = int(totalHours / (deltaTime / 3600))
    simulation_steps = 43800
    if totalSteps > simulation_steps:
        raise ValueError("Evaluation exceeds the configured disturbance sequence")
    disturbances = generate_energy_disturbances_by_device_type(
        deviceTypeNames=DEVICE_TYPE_NAMES, totalSteps=simulation_steps,
        maxVariation=0.10, persistence=0.80, seed=seed)
    history = []
    valuesBefore, countsBefore = bandit.Q.copy(), bandit.N.copy()
    startTime = time.perf_counter()
    reason = "Configured horizon completed"
    try:
        run_episode(system=system, bandit=bandit, deltaTime=deltaTime,
                    totalHours=totalHours, disturbances=disturbances,
                    learning=False, verbose=verbose, history=history, csvFile=csvFile)
    except (ValueError, ZeroDivisionError) as error:
        reason = f"Stopped after {len(history)} completed intervals: {error}"
        print(reason)
    elapsedTime = time.perf_counter() - startTime
    times = [row["decisionTime"] for row in history]
    summary = {
        "completed_intervals": len(history),
        "admissible_arms_considered": sum(row["validArmCount"] for row in history),
        "global_actions_in_completed_intervals": len(history),
        "module_actions_in_completed_intervals": sum(len(row["selectedArm"]) for row in history),
        "changed_module_profiles_after_first_action": sum(
            sum(row["selectedArm"][name] != previous["selectedArm"][name]
                for name in row["selectedArm"])
            for previous, row in zip(history, history[1:])),
        "total_decision_time_s": sum(times),
        "mean_decision_ms": statistics.mean(times) * 1000 if times else 0,
        "max_decision_ms": max(times, default=0) * 1000,
        "total_evaluation_time_s": elapsedTime,
        "learned_values_preserved": bandit.Q == valuesBefore and bandit.N == countsBefore,
        "termination_reason": reason}
    return history, elapsedTime, summary


# ==========================================================
# Training summary
# ==========================================================

def print_training_summary(bandit, trainingHistory, elapsedTime, topArms=10):
    rewards = [row["reward"] for row in trainingHistory]

    initialExplorationCount = sum(1 for row in trainingHistory if row["selectionType"] == "initial_exploration")

    epsilonExplorationCount = sum(1 for row in trainingHistory if row["selectionType"] == "exploration")

    exploitationCount = sum(1 for row in trainingHistory if row["selectionType"] == "exploitation")

    visitedArms = sum(1 for count in bandit.N.values() if count > 0)

    print()
    print("==========================================================")

    print("MAB TRAINING SUMMARY")

    print("==========================================================")

    print()

    print(f"Training interactions:   "
          f"{len(trainingHistory)}")

    print(f"Mean training GSI:       "
          f"{statistics.mean(rewards):.6f}")

    print(f"Visited arms:            "
          f"{visitedArms}")

    print()

    print(f"Initial exploration:     "
          f"{initialExplorationCount}")

    print(f"Epsilon exploration:     "
          f"{epsilonExplorationCount}")

    print(f"Exploitation selections: "
          f"{exploitationCount}")

    print()

    print(f"Training time:           "
          f"{elapsedTime:.2f} s")

    # ======================================================
    # Top learned arms
    # ======================================================

    statisticsList = (bandit.get_arm_statistics())

    visitedStatistics = [stat for stat in statisticsList if stat["count"] > 0]

    print()
    print("==========================================================")

    print("TOP LEARNED ARMS")

    print("==========================================================")

    for rank, stat in enumerate(visitedStatistics[:topArms], start=1):
        arm = (key_to_arm(stat["armKey"]))

        print()

        print(f"Rank {rank}")

        print(f"Arm:              "
              f"{arm}")

        print(f"Estimated reward: "
              f"{stat['estimatedReward']:.6f}")

        print(f"Times selected:   "
              f"{stat['count']}")


# ==========================================================
# Evaluation summary
# ==========================================================

def print_evaluation_summary(history, elapsedTime):
    rewards = [row["reward"] for row in history]

    print()
    print("==========================================================")

    print("MAB EVALUATION SUMMARY")

    print("==========================================================")

    print()

    print(f"Evaluation steps:        "
          f"{len(history)}")

    print(f"Mean GSI:                "
          f"{statistics.mean(rewards):.6f}")

    print(f"Median GSI:              "
          f"{statistics.median(rewards):.6f}")

    print(f"Minimum GSI:             "
          f"{min(rewards):.6f}")

    print(f"Maximum GSI:             "
          f"{max(rewards):.6f}")

    if len(rewards) > 1:

        stdGSI = (statistics.stdev(rewards))

    else:

        stdGSI = 0.0

    print(f"GSI standard deviation: "
          f"{stdGSI:.6f}")

    print()

    print(f"Execution time:          "
          f"{elapsedTime:.4f} s")

    print()

    print("SELECTED ACTIONS")

    print("----------------------------------------------------------")

    for row in history:
        print(f"Hour "
              f"{row['hour']:>4.1f} | "
              f"GSI = "
              f"{row['actualGSI']:.6f} | "
              f"{row['selectedArm']}")


# ==========================================================
# Main
# ==========================================================

def plot_results(rows):
    plt.rcParams.update({"font.size": 12, "axes.titlesize": 13, "axes.labelsize": 12})
    if not rows:
        return
    hours = [float(row["hour"]) for row in rows]
    gsi = [float(row["actualGSI"]) for row in rows]
    fig, axes = plt.subplots(3, 1, figsize=(8.5, 8.5), layout="constrained")
    axes[0].plot(hours, gsi)
    axes[0].set(title="GSI evolution", ylabel="GSI", ylim=(0, 1))
    axes[1].plot(hours, [100 * float(row["raw_ICU_stor"]) for row in rows], color="C3")
    axes[1].set(title="Storage utilization", ylabel="Occupied capacity (%)", xlabel="Time (h)")
    detail = [row for row in rows if float(row["hour"]) < 48]
    axes[2].plot([float(row["hour"]) for row in detail], [float(row["raw_NEC"]) for row in detail])
    axes[2].set(title="Network energy consumption: first 48 h", ylabel="NEC (Wh)", xlabel="Time (h)")
    for ax in axes:
        ax.grid(axis="y", alpha=0.25)
    plt.show()
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 6), layout="constrained")
    ax.boxplot([gsi], widths=0.20, whis=(0, 100), showmeans=True,
               medianprops={"color": "darkorange"},
               meanprops={"marker": "o", "markerfacecolor": "white", "markeredgecolor": "black"})
    for label, value, offset in [("Mean", mean(gsi), (30, 0)),
                                 ("Min", min(gsi), (15, -12)), ("Max", max(gsi), (15, 12))]:
        ax.annotate(f"{label} = {value:.4f}", (1, value), xytext=offset,
                    textcoords="offset points", va="center")
    ax.set_xticks([1])
    ax.set_xticklabels(["MAB"])
    ax.set_ylabel("GSI")
    ax.set_xlim(0.6, 1.6)
    ax.margins(y=0.15)
    ax.grid(axis="y", alpha=0.25)
    plt.show()
    plt.close(fig)


def main():
    # ======================================================
    # Configuration
    # ======================================================

    deltaTime = 3600

    # ------------------------------------------------------
    # Training
    # ------------------------------------------------------

    episodes = 1

    hoursPerEpisode = 1

    epsilon = 0.10

    alpha = 0.10

    trainingSeed = 1000

    # ------------------------------------------------------
    # Evaluation
    #
    # Use the same seed later used for MPC comparison.
    # ------------------------------------------------------

    # Set 1217 for the retention run or 1200 for the fixed-occupancy run.
    # Configure storage in your infrastructure separately.
    evaluationHours = 1

    evaluationSeed = 42

    # ======================================================
    # Train
    # ======================================================

    print()
    print("##########################################################")

    print("TRAINING MULTI-ARMED BANDIT")

    print("##########################################################")

    (bandit, trainingHistory, trainingTime) = (
        train_mab(deltaTime=deltaTime, episodes=episodes, hoursPerEpisode=hoursPerEpisode, epsilon=epsilon, alpha=alpha,
            baseSeed=trainingSeed))

    print_training_summary(bandit=bandit, trainingHistory=trainingHistory, elapsedTime=trainingTime, topArms=10)

    # ======================================================
    # Evaluate
    # ======================================================

    print()
    print("##########################################################")

    print("EVALUATING TRAINED MULTI-ARMED BANDIT")

    print("##########################################################")

    resultsDirectory = Path(__file__).resolve().parent / "Results"
    resultsDirectory.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    prefix = resultsDirectory / f"MAB_{stamp}"
    with prefix.with_suffix(".csv").open("x", newline="", encoding="utf-8") as csvFile:
        evaluationHistory, evaluationTime, summary = evaluate_mab(
            bandit=bandit, deltaTime=deltaTime, totalHours=evaluationHours,
            seed=evaluationSeed, verbose=False, csvFile=csvFile)
    summary.update({"training_episodes": episodes, "hours_per_episode": hoursPerEpisode,
                    "epsilon": epsilon, "alpha": alpha, "training_seed": trainingSeed,
                    "evaluation_seed": evaluationSeed, "evaluation_hours": evaluationHours,
                    "training_interactions": len(trainingHistory),
                    "training_time_s": trainingTime,
                    "total_execution_s": trainingTime + evaluationTime})
    with prefix.with_name(prefix.name + "_summary.csv").open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary))
        writer.writeheader()
        writer.writerow(summary)
    print("\nExecution statistics")
    for name, value in summary.items():
        print(f"{name}: {value}")
    print(f"Results: {prefix}.csv")
    if evaluationHistory:
        print_evaluation_summary(history=evaluationHistory, elapsedTime=evaluationTime)
        plot_results(evaluationHistory)


if __name__ == "__main__":
    main()
