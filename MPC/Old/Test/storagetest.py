from Experiments.setupLab import createSystem

from control_actions import apply_module_actions
from system_utils import clone_system


# ==========================================================
# Configuration
# ==========================================================

DELTA_TIME = 3600

FIXED_ACTIONS = {
    "A": "sleep",
    "B": "idle_mid",
    "C": "active_low"
}

CAMERA_ACTIONS = [
    "active_high",
    "active_mid",
    "active_low",
    "idle_high",
    "idle_mid",
    "idle_low",
    "sleep"
]


# ==========================================================
# Single camera action test
# ==========================================================

def evaluate_camera_action(
    baseSystem,
    cameraAction
):

    # Every action starts from exactly the same system state
    system = clone_system(baseSystem)

    moduleActions = FIXED_ACTIONS.copy()

    moduleActions["cam"] = cameraAction

    # ------------------------------------------------------
    # State BEFORE control
    # ------------------------------------------------------

    storageBefore = system.usedStorage
    icuStorBefore = system.ICUSto()

    trafficBefore = system.TotalTraffic()

    # ------------------------------------------------------
    # Apply actions
    # ------------------------------------------------------

    apply_module_actions(
        system=system,
        moduleActions=moduleActions
    )

    # ------------------------------------------------------
    # Values AFTER applying controls but BEFORE step
    # ------------------------------------------------------

    trafficAfterControl = system.TotalTraffic()

    # ------------------------------------------------------
    # Advance one real simulation step
    # ------------------------------------------------------

    state, gsi = system.step(
        DELTA_TIME
    )

    # ------------------------------------------------------
    # State AFTER step
    # ------------------------------------------------------

    storageAfter = system.usedStorage
    icuStorAfter = system.ICUSto()

    deltaStorage = (
        storageAfter
        - storageBefore
    )

    return {
        "cameraAction":
            cameraAction,

        "storageBefore":
            storageBefore,

        "storageAfter":
            storageAfter,

        "deltaStorage":
            deltaStorage,

        "icuStorBefore":
            icuStorBefore,

        "icuStorAfter":
            icuStorAfter,

        "trafficBefore":
            trafficBefore,

        "trafficAfterControl":
            trafficAfterControl,

        "gsi":
            gsi,

        "moduleActions":
            moduleActions
    }


# ==========================================================
# Print detailed result
# ==========================================================

def print_result(
    result
):

    print()
    print("==========================================================")
    print(
        f"CAMERA ACTION: "
        f"{result['cameraAction']}"
    )
    print("==========================================================")

    print(
        f"Actions:               "
        f"{result['moduleActions']}"
    )

    print()

    print(
        f"Storage before:        "
        f"{result['storageBefore']:.2f}"
    )

    print(
        f"Storage after:         "
        f"{result['storageAfter']:.2f}"
    )

    print(
        f"Delta storage:         "
        f"{result['deltaStorage']:.2f}"
    )

    print()

    print(
        f"ICUStor before:        "
        f"{result['icuStorBefore']:.9f}"
    )

    print(
        f"ICUStor after:         "
        f"{result['icuStorAfter']:.9f}"
    )

    print()

    print(
        f"Traffic before:        "
        f"{result['trafficBefore']:.2f}"
    )

    print(
        f"Traffic after control: "
        f"{result['trafficAfterControl']:.2f}"
    )

    print()

    print(
        f"GSI after step:        "
        f"{result['gsi']:.9f}"
    )


# ==========================================================
# Comparison table
# ==========================================================

def print_comparison_table(
    results
):

    print()
    print()
    print("====================================================================================================================")
    print("CAMERA STORAGE CONTROL TEST")
    print("====================================================================================================================")

    print(
        f"{'Action':<15}"
        f"{'Delta Storage':<20}"
        f"{'ICUStor Before':<20}"
        f"{'ICUStor After':<20}"
        f"{'Traffic':<20}"
        f"{'GSI':<15}"
    )

    print("-" * 110)

    for result in results:

        print(
            f"{result['cameraAction']:<15}"
            f"{result['deltaStorage']:<20.2f}"
            f"{result['icuStorBefore']:<20.9f}"
            f"{result['icuStorAfter']:<20.9f}"
            f"{result['trafficAfterControl']:<20.2f}"
            f"{result['gsi']:<15.9f}"
        )


# ==========================================================
# Main
# ==========================================================

def main():

    print()
    print("##########################################################")
    print("STORAGE CONTROL TEST")
    print("##########################################################")

    # ------------------------------------------------------
    # Create ONE initial system
    # ------------------------------------------------------

    baseSystem = createSystem(
        DELTA_TIME
    )

    print()
    print(
        f"Initial used storage: "
        f"{baseSystem.usedStorage:.2f}"
    )

    print(
        f"Initial ICUStor: "
        f"{baseSystem.ICUSto():.9f}"
    )

    results = []

    # ------------------------------------------------------
    # Test every camera action
    # ------------------------------------------------------

    for cameraAction in CAMERA_ACTIONS:

        result = evaluate_camera_action(
            baseSystem=baseSystem,
            cameraAction=cameraAction
        )

        results.append(
            result
        )

        print_result(
            result
        )

    # ------------------------------------------------------
    # Final comparison
    # ------------------------------------------------------

    print_comparison_table(
        results
    )


if __name__ == "__main__":
    main()