import matplotlib.pyplot as plt
from validation_setup import create_test_system


def set_dev_devices_operation(system, sr_mode, tr_mode, operational_state):

    for module in system.modules.values():
        for device in module.devices.keys():

            if device.category != "dev":
                continue

            if sr_mode == "min":
                device.currentSR = device.SRmin
            elif sr_mode == "mid":
                device.currentSR = (device.SRmin + device.SRmax) / 2
            elif sr_mode == "max":
                device.currentSR = device.SRmax
            else:
                raise ValueError("Invalid sr_mode")

            if tr_mode == "min":
                device.currentTR = device.TRmin
            elif tr_mode == "mid":
                device.currentTR = (device.TRmin + device.TRmax) / 2
            elif tr_mode == "max":
                device.currentTR = device.TRmax
            else:
                raise ValueError("Invalid tr_mode")

            if device.currentTR < device.currentSR:
                device.currentTR = device.currentSR

            device.operationalState = operational_state


def set_shared_devices_operation(system, net_state, sys_state):

    for device in system.sharedDevices.keys():

        if device.category == "net":
            device.operationalState = net_state

        elif device.category == "sys":
            device.operationalState = sys_state


def apply_heuristic_policy(system, hour_of_day):

    if 0 <= hour_of_day < 8:
        # Night / low activity
        set_dev_devices_operation(
            system,
            sr_mode="max",
            tr_mode="max",
            operational_state="sleep"
        )

        set_shared_devices_operation(
            system,
            net_state="sleep",
            sys_state="idle"
        )

        return "sleep"

    elif 8 <= hour_of_day < 18:
        # Day / active operation
        set_dev_devices_operation(
            system,
            sr_mode="min",
            tr_mode="min",
            operational_state="active"
        )

        set_shared_devices_operation(
            system,
            net_state="active",
            sys_state="active"
        )

        return "active"

    elif 18 <= hour_of_day < 22:
        # Evening / intermediate operation
        set_dev_devices_operation(
            system,
            sr_mode="mid",
            tr_mode="mid",
            operational_state="idle"
        )

        set_shared_devices_operation(
            system,
            net_state="idle",
            sys_state="idle"
        )

        return "idle"

    elif 22 <= hour_of_day < 24:
        # Night again
        set_dev_devices_operation(
            system,
            sr_mode="max",
            tr_mode="max",
            operational_state="sleep"
        )

        set_shared_devices_operation(
            system,
            net_state="sleep",
            sys_state="idle"
        )

        return "sleep"

    else:
        raise ValueError("hour_of_day must be between 0 and 23")


def collect_metrics(system, wSR, wTR, wOS):

    state = system.calculateNormalizedState(wSR, wTR, wOS)
    gsi = system.calculateGSI(wSR, wTR, wOS)

    metrics = {
        "GSI": gsi,

        "WCI_norm": state["WCI"],
        "NEC_norm": state["NEC"],
        "PUE_norm": state["PUE"],
        "GHG_norm": state["GHG"],
        "EW_norm": state["EW"],
        "EDE_norm": state["EDE"],
        "ICU_cpu_norm": state["ICU_cpu"],
        "ICU_mem_norm": state["ICU_mem"],
        "ICU_stor_norm": state["ICU_stor"],
        "ICU_net_norm": state["ICU_net"],

        "NEC_raw": system.calculateNEC(wSR, wTR, wOS),
        "CE_raw": system.calculateCE(wSR, wTR, wOS),
        "GHG_raw": system.calculateGHG(wSR, wTR, wOS),
        "WCI_raw": system.calculateWCI(wSR, wTR, wOS),
        "PUE_raw": system.calculatePUE(wSR, wTR, wOS),
        "EW_raw": system.calculateEW(),

        "ICU_net_raw": system.calculateICUNet(),
        "ICU_stor_raw": system.calculateICUStorage(),
        "ICU_mem_raw": system.calculateICUMemory(),
        "ICU_cpu_raw": system.calculateICUCPU(),

        "usedStorage": system.usedStorage,
        "availableStorage": system.calculateACStorage(),
    }

    return metrics


def main():
    system = create_test_system()

    wSR = 1 / 3
    wTR = 1 / 3
    wOS = 1 / 3

    deltaTime = 3600  # 1 hour in seconds

    simulation_days = 14
    simulation_hours = simulation_days * 24

    hours = []
    hour_of_day_values = []
    phase_values = []

    gsi_values = []

    nec_norm_values = []
    ghg_norm_values = []
    wci_norm_values = []
    pue_norm_values = []
    ew_norm_values = []
    icu_stor_norm_values = []
    icu_net_norm_values = []
    icu_mem_norm_values = []
    icu_cpu_norm_values = []

    nec_raw_values = []
    ce_raw_values = []
    ghg_raw_values = []
    wci_raw_values = []
    pue_raw_values = []

    used_storage_values = []
    available_storage_values = []

    for hour in range(simulation_hours + 1):

        hour_of_day = hour % 24
        phase = apply_heuristic_policy(system, hour_of_day)

        metrics = collect_metrics(system, wSR, wTR, wOS)

        hours.append(hour)
        hour_of_day_values.append(hour_of_day)
        phase_values.append(phase)

        gsi_values.append(metrics["GSI"])

        nec_norm_values.append(metrics["NEC_norm"])
        ghg_norm_values.append(metrics["GHG_norm"])
        wci_norm_values.append(metrics["WCI_norm"])
        pue_norm_values.append(metrics["PUE_norm"])
        ew_norm_values.append(metrics["EW_norm"])
        icu_stor_norm_values.append(metrics["ICU_stor_norm"])
        icu_net_norm_values.append(metrics["ICU_net_norm"])
        icu_mem_norm_values.append(metrics["ICU_mem_norm"])
        icu_cpu_norm_values.append(metrics["ICU_cpu_norm"])

        nec_raw_values.append(metrics["NEC_raw"])
        ce_raw_values.append(metrics["CE_raw"])
        ghg_raw_values.append(metrics["GHG_raw"])
        wci_raw_values.append(metrics["WCI_raw"])
        pue_raw_values.append(metrics["PUE_raw"])

        used_storage_values.append(metrics["usedStorage"])
        available_storage_values.append(metrics["availableStorage"])

        try:
            system.step(deltaTime, wSR, wTR, wOS)
        except ValueError as error:
            print(f"Simulation stopped at hour {hour}: {error}")
            break

    # ==========================================================
    # Plot 1: GSI
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, gsi_values)
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title(f"GSI under heuristic controller over {simulation_days} days")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 2: normalized metrics
    # ==========================================================

    plt.figure(figsize=(12, 6))
    plt.plot(hours, nec_norm_values, label="NEC'")
    plt.plot(hours, ghg_norm_values, label="GHG'")
    plt.plot(hours, wci_norm_values, label="WCI'")
    plt.plot(hours, pue_norm_values, label="PUE'")
    plt.plot(hours, ew_norm_values, label="EW'")
    plt.plot(hours, icu_stor_norm_values, label="ICU_stor'")
    plt.plot(hours, icu_net_norm_values, label="ICU_net'")
    plt.plot(hours, icu_mem_norm_values, label="ICU_mem'")
    plt.plot(hours, icu_cpu_norm_values, label="ICU_cpu'")
    plt.xlabel("Time (hours)")
    plt.ylabel("Normalized value")
    plt.title("Normalized metric response under heuristic controller")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 3: raw energy metrics
    # ==========================================================

    plt.figure(figsize=(12, 6))
    plt.plot(hours, nec_raw_values, label="NEC raw")
    plt.plot(hours, ce_raw_values, label="CE raw")
    plt.plot(hours, ghg_raw_values, label="GHG raw")
    plt.plot(hours, wci_raw_values, label="WCI raw")
    plt.plot(hours, pue_raw_values, label="PUE raw")
    plt.xlabel("Time (hours)")
    plt.ylabel("Raw metric value")
    plt.title("Raw energy-related metrics under heuristic controller")
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 4: storage
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, used_storage_values, label="Used storage")
    plt.plot(hours, available_storage_values, label="Available storage")
    plt.xlabel("Time (hours)")
    plt.ylabel("Storage (bytes)")
    plt.title("Storage evolution under heuristic controller")
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 5: phase over time
    # ==========================================================

    phase_numeric = []

    for phase in phase_values:
        if phase == "sleep":
            phase_numeric.append(0)
        elif phase == "idle":
            phase_numeric.append(1)
        elif phase == "active":
            phase_numeric.append(2)
        else:
            phase_numeric.append(-1)

    plt.figure(figsize=(12, 3))
    plt.step(hours, phase_numeric, where="post")
    plt.xlabel("Time (hours)")
    plt.ylabel("Control phase")
    plt.title("Heuristic control policy over time")
    plt.yticks([0, 1, 2], ["sleep", "idle", "active"])
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Final report
    # ==========================================================

    print("=== HEURISTIC CONTROLLER VALIDATION FINISHED ===")
    print("Simulation days:", simulation_days)
    print("Final hour:", hours[-1])
    print("Final GSI:", gsi_values[-1])
    print("Average GSI:", sum(gsi_values) / len(gsi_values))
    print("Minimum GSI:", min(gsi_values))
    print("Maximum GSI:", max(gsi_values))
    print("Final used storage:", used_storage_values[-1])
    print("Final available storage:", available_storage_values[-1])

    print()
    print("Expected behavior:")
    print("- GSI should oscillate daily according to active/idle/sleep phases.")
    print("- NEC, GHG, WCI and PUE should respond immediately to phase changes.")
    print("- Storage should grow faster during active hours and slower during idle/sleep hours.")
    print("- EW should gradually decrease over time because remaining lifetime degrades.")


if __name__ == "__main__":
    main()