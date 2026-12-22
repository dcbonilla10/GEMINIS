from MPC.control_actions import apply_module_actions
from MPC.mpc_controller import (
    choose_best_action_horizon_1,
    choose_best_action_horizon_N
)
from MPC.system_utils import direct_icu_ratios

def run_mpc_horizon_1_simulation(
    system,
    deltaTime,
    totalHours,
    capacityPenaltyWeight=100,
    qosPenaltyWeight=50
):
    history = []

    for hour in range(totalHours):
        print(hour)
        faltan = totalHours-hour
        print(faltan)

        decision = choose_best_action_horizon_1(
            system=system,
            deltaTime=deltaTime,
            hour=hour,
            capacityPenaltyWeight=capacityPenaltyWeight,
            qosPenaltyWeight=qosPenaltyWeight
        )

        moduleActions = decision["bestModuleActions"]

        apply_module_actions(
            system=system,
            moduleActions=moduleActions
        )

        state, gsi = system.step(deltaTime)

        icus = direct_icu_ratios(system)

        rawState = system.calculateRawState(deltaTime)

        history.append({"hour": hour, "module_actions": moduleActions.copy(), "gsi": gsi,

            "WCI": rawState["WCI"], "NEC": rawState["NEC"], "CE": rawState["CE"], "PUE": rawState["PUE"],
            "GHG": rawState["GHG"], "EW": rawState["EW"], "EDE": rawState["EDE"],

            "WCINorm": state["WCI"], "NECNorm": state["NEC"], "PUENorm": state["PUE"], "GHGNorm": state["GHG"],
            "EWNorm": state["EW"], "EDENorm": state["EDE"], "ICU_netNorm": state["PUE"], "ICU_memNorm": state["GHG"],
            "ICU_cpuNorm": state["EW"], "ICU_storNorm": state["EDE"],

            "traffic_bps": rawState["traffic_bps"], "used_storage": rawState["used_storage"],

            "ICU_net": icus["ICU_net"], "ICU_mem": icus["ICU_mem"], "ICU_cpu": icus["ICU_cpu"],
            "ICU_stor": icus["ICU_stor"],

            "decision_cost": decision["bestResult"]["cost"], "decision_gsi": decision["bestResult"]["gsi"],
            "capacity_penalty": decision["bestResult"]["capacityPenalty"],
            "qos_penalty": decision["bestResult"]["qosPenalty"], })

    return history

def run_mpc_horizon_N_simulation(
    system,
    deltaTime,
    totalHours,
    horizon,
    capacityPenaltyWeight=100,
    qosPenaltyWeight=50,
    discountFactor=1.0
):
    if horizon <= 0:
        raise ValueError("Horizon must be greater than zero")

    history = []

    stepHours = deltaTime / 3600
    totalSteps = int(totalHours / stepHours)

    for step in range(totalSteps):
        hour = step * stepHours

        decision = choose_best_action_horizon_N(
            system=system,
            deltaTime=deltaTime,
            startHour=hour,
            horizon=horizon,
            capacityPenaltyWeight=capacityPenaltyWeight,
            qosPenaltyWeight=qosPenaltyWeight,
            discountFactor=discountFactor
        )

        actionName = decision["bestAction"]

        apply_action_to_system(
            system=system,
            actionName=actionName
        )

        state, gsi = system.step(deltaTime)

        icus = direct_icu_ratios(system)

        rawState = system.calculateRawState(deltaTime)

        history.append({
            "hour": hour,
            "action": actionName,
            "best_sequence": decision["bestSequence"],
            "evaluated_sequences": decision["evaluatedSequences"],

            "gsi": gsi,

            "WCI": rawState["WCI"],
            "NEC": rawState["NEC"],
            "CE": rawState["CE"],
            "PUE": rawState["PUE"],
            "GHG": rawState["GHG"],
            "EW": rawState["EW"],
            "EDE": rawState["EDE"],

            "traffic_bps": rawState["traffic_bps"],
            "used_storage": rawState["used_storage"],

            "ICU_net": icus["ICU_net"],
            "ICU_mem": icus["ICU_mem"],
            "ICU_cpu": icus["ICU_cpu"],
            "ICU_stor": icus["ICU_stor"],

            "decision_cost": decision["bestResult"]["cost"],
            "decision_valid": decision["bestResult"]["valid"],
            "decision_error": decision["bestResult"]["error"],
        })

    return history

def summarize_history(history):
    if len(history) == 0:
        return {}

    avgGSI = sum(row["gsi"] for row in history) / len(history)

    totalNEC = sum(row["NEC"] for row in history)
    totalGHG = sum(row["GHG"] for row in history)

    finalStorage = history[-1]["used_storage"]
    finalEW = history[-1]["EW"]

    # actionCounts = {}
    #
    # for row in history:
    #     action = row["action"]
    #
    #     if action not in actionCounts:
    #         actionCounts[action] = 0
    #
    #     actionCounts[action] += 1

    return {
        "avg_gsi": avgGSI,
        "total_nec": totalNEC,
        "total_ghg": totalGHG,
        "final_storage": finalStorage,
        "final_ew": finalEW#,
     #   "action_counts": actionCounts,
    }


def print_summary(summary):
    print("=== MPC HORIZON 1 SUMMARY ===")
    print("Average GSI:", summary["avg_gsi"])
    print("Total NEC:", summary["total_nec"])
    print("Total GHG:", summary["total_ghg"])
    print("Final storage:", summary["final_storage"])
    print("Final EW:", summary["final_ew"])

    print()
    print("Action counts:")

    for action, count in summary["action_counts"].items():
        print(action, ":", count)

    print("=============================")