import matplotlib.pyplot as plt
from validation_setup import create_test_system


def set_dev_devices_operation(system, sr_mode, tr_mode, operational_state):
    """
    Changes SR, TR and OS for all dev devices inside modules.
    """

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

    active_hours = 200
    idle_hours = 200
    sleep_hours = 200

    total_hours = active_hours + idle_hours + sleep_hours

    hours = []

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

    for hour in range(total_hours + 1):

        # Phase 1: high activity
        if hour == 0:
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

        # Phase 2: medium activity
        if hour == active_hours:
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

        # Phase 3: low activity
        if hour == active_hours + idle_hours:
            set_dev_devices_operation(
                system,
                sr_mode="max",
                tr_mode="max",
                operational_state="sleep"
            )

            # Keep sys in idle instead of sleep/off so CE > 0 and PUE remains defined
            set_shared_devices_operation(
                system,
                net_state="sleep",
                sys_state="idle"
            )

        metrics = collect_metrics(system, wSR, wTR, wOS)

        hours.append(hour)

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

    plt.figure(figsize=(10, 5))
    plt.plot(hours, gsi_values)
    plt.axvline(active_hours, linestyle="--", label="Active → Idle")
    plt.axvline(active_hours + idle_hours, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title("GSI response to manual control changes including shared infrastructure")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 2: Key normalized metrics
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
    plt.axvline(active_hours, linestyle="--", label="Active → Idle")
    plt.axvline(active_hours + idle_hours, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("Normalized value")
    plt.title("Normalized metric response to manual control changes")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 3: Raw energy-related metrics
    # ==========================================================

    plt.figure(figsize=(12, 6))
    plt.plot(hours, nec_raw_values, label="NEC raw")
    plt.plot(hours, ce_raw_values, label="CE raw")
    plt.plot(hours, ghg_raw_values, label="GHG raw")
    plt.plot(hours, wci_raw_values, label="WCI raw")
    plt.plot(hours, pue_raw_values, label="PUE raw")
    plt.axvline(active_hours, linestyle="--", label="Active → Idle")
    plt.axvline(active_hours + idle_hours, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("Raw metric value")
    plt.title("Raw energy-related response to shared infrastructure control")
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 4: Storage
    # ==========================================================

    plt.figure(figsize=(10, 5))
    plt.plot(hours, used_storage_values, label="Used storage")
    plt.plot(hours, available_storage_values, label="Available storage")
    plt.axvline(active_hours, linestyle="--", label="Active → Idle")
    plt.axvline(active_hours + idle_hours, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("Storage (bytes)")
    plt.title("Storage response to manual control changes")
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Final report
    # ==========================================================

    print("=== MANUAL CONTROL WITH SHARED INFRASTRUCTURE VALIDATION FINISHED ===")
    print("Final hour:", hours[-1])
    print("Final GSI:", gsi_values[-1])
    print("Final used storage:", used_storage_values[-1])
    print("Final available storage:", available_storage_values[-1])

    print()
    print("Expected behavior:")
    print("- Active phase: highest NEC, GHG, WCI, CE and fastest storage growth.")
    print("- Idle phase: lower energy/cooling impact and slower storage growth.")
    print("- Sleep phase: lowest dev/net activity; sys remains idle to keep CE > 0.")
    print("- GSI should respond more visibly than when only dev devices were controlled.")


if __name__ == "__main__":
    main()