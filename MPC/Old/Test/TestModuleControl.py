# from Experiments.setup import createSystem
# from control_actions import apply_action_to_module
# import random
#
# def main():
#
#     deltaTime = 3600
#     system = createSystem(deltaTime)
#     for module in system.modules.values():
#         for moduleDevice in module.getAllModuleDevices():
#             print(moduleDevice.operationalState)
#             if moduleDevice.deviceType.category == "dev":
#                 print(moduleDevice.currentSR)
#                 print(moduleDevice.currentTR)
#
#     print("============================")
#     for hour in [2, 10, 18]:
#         print("Hour:", hour)
#         for module in system.modules.values():
#             print(module.getDemand(hour))
#
#     print("============================")
#
#
#     for key in system.modules.keys():
#         if random.randint(1,3) == 1:
#             apply_action_to_module(system, key,"active_mid")
#         elif random.randint(1,3) == 2:
#             apply_action_to_module(system, key,"idle_high")
#         else:
#             apply_action_to_module(system, key,"sleep")
#
#
#     for module in system.modules.values():
#         print(module.moduleId)
#         for moduleDevice in module.getAllModuleDevices():
#             print(moduleDevice.operationalState)
#             if moduleDevice.deviceType.category == "dev":
#                 print(moduleDevice.currentSR)
#                 print(moduleDevice.currentTR)
#
#
# if __name__ == "__main__":
#     main()
#
#
#
# from Experiments.setup import createSystem
# from mpc_objective import qos_penalty
#
#
# def main():
#
#     deltaTime = 3600
#     system = createSystem(deltaTime)
#
#     moduleActions = {
#         "A": "sleep",
#         "B": "idle_mid",
#         "C": "active_high",
#         "cam": "active_high"
#     }
#
#     for hour in [3, 8, 12, 18, 23]:
#
#         penalty = qos_penalty(
#             system=system,
#             moduleActions=moduleActions,
#             hour=hour,
#             penaltyWeight=50
#         )
#
#         print(f"\nHour: {hour}")
#
#         for moduleId, actionName in moduleActions.items():
#
#             module = system.getModule(moduleId)
#
#             print(
#                 f"Module {moduleId} | "
#                 f"Demand: {module.getDemand(hour)} | "
#                 f"Action: {actionName}"
#             )
#
#         print("QoS penalty:", penalty)
#
#
# if __name__ == "__main__":
#     main()
from Experiments.setupLab import createSystem
from control_actions import apply_action_to_module
from mpc_objective import stage_cost
#
#
# def main():
#
#     deltaTime = 3600
#     system = createSystem(deltaTime)
#
#     moduleActions = {
#         "A": "active_high",
#         "B": "idle_mid",
#         "C": "sleep",
#         "cam": "idle_high"
#     }
#
#     for moduleId, actionName in moduleActions.items():
#         apply_action_to_module(
#             system,
#             moduleId,
#             actionName
#         )
#
#     system.step(deltaTime)
#
#     result = stage_cost(
#         system=system,
#         deltaTime=deltaTime,
#         moduleActions=moduleActions,
#         hour=10
#     )
#
#     print(result)
#
#
# if __name__ == "__main__":
#     main()

# from Experiments.setup import createSystem
# from mpc_controller import choose_best_action_horizon_1
#
#
# def main():
#
#     deltaTime = 3600
#     system = createSystem(deltaTime)
#
#     decision = choose_best_action_horizon_1(
#         system=system,
#         deltaTime=deltaTime,
#         hour=10
#     )
#
#     print("Best module actions:")
#     print(decision["bestModuleActions"])
#
#     print()
#
#     print("Best result:")
#     print(decision["bestResult"])
#
#     print()
#
#     print(
#         "Evaluated combinations:",
#         len(decision["allResults"])
#     )
#
#
# if __name__ == "__main__":
#     main()

from Experiments.setupLab import createSystem

from control_actions import apply_action_to_module
from mpc_objective import stage_cost
from system_utils import direct_icu_ratios


def main():

    deltaTime = 3600
    hour = 12

    fixedActions = {
        "A": "active_low",
        "B": "active_low",
        "C": "sleep"
    }

    camActions = [
        "active_high",
        "active_mid",
        "active_low",
        "idle_high",
        "idle_mid",
        "idle_low",
        "sleep"
    ]

    print("==========================================================")
    print("CAM ACTION COMPARISON")
    print(f"Hour: {hour}")
    print("==========================================================")

    for camAction in camActions:

        # ------------------------------------------------------
        # Create a fresh system for each experiment
        # ------------------------------------------------------

        system = createSystem(deltaTime)

        moduleActions = fixedActions.copy()
        moduleActions["cam"] = camAction

        # ------------------------------------------------------
        # Apply all module actions
        # ------------------------------------------------------

        for moduleId, actionName in moduleActions.items():

            apply_action_to_module(
                system=system,
                moduleId=moduleId,
                actionName=actionName
            )

        # ------------------------------------------------------
        # Advance system one step
        # ------------------------------------------------------

        system.step(deltaTime)

        # ------------------------------------------------------
        # Evaluate objective
        # ------------------------------------------------------

        result = stage_cost(
            system=system,
            deltaTime=deltaTime,
            moduleActions=moduleActions,
            hour=hour,
            capacityPenaltyWeight=100,
            qosPenaltyWeight=50
        )

        # ------------------------------------------------------
        # Get raw metrics
        # ------------------------------------------------------

        rawState = system.calculateRawState(deltaTime)
        icus = direct_icu_ratios(system)

        camModule = system.getModule("cam")

        # ------------------------------------------------------
        # Print result
        # ------------------------------------------------------

        print()
        print("----------------------------------------------------------")
        print(f"CAM ACTION: {camAction}")
        print("----------------------------------------------------------")

        print(f"CAM demand:          {camModule.getDemand(hour)}")

        print()
        print(f"GSI:                 {result['gsi']}")
        print(f"Cost:                {result['cost']}")
        print(f"QoS penalty:         {result['qosPenalty']}")
        print(f"Capacity penalty:    {result['capacityPenalty']}")

        print()
        print(f"ICU net:             {icus['ICU_net']}")
        print(f"ICU mem:             {icus['ICU_mem']}")
        print(f"ICU cpu:             {icus['ICU_cpu']}")
        print(f"ICU stor:            {icus['ICU_stor']}")

        print()
        print(f"Traffic:             {rawState['traffic_bps']} bps")
        print(f"NEC:                 {rawState['NEC']}")
        print(f"CE:                  {rawState['CE']}")
        print(f"GHG:                 {rawState['GHG']}")
        print(f"EW:                  {rawState['EW']}")

    print()
    print("==========================================================")
    print("END")
    print("==========================================================")


if __name__ == "__main__":
    main()