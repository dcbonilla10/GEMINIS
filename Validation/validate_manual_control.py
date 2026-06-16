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

            # Guarantee TR >= SR
            if device.currentTR < device.currentSR:
                device.currentTR = device.currentSR

            device.operationalState = operational_state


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
        "GHG_raw": system.calculateGHG(wSR, wTR, wOS),
        "WCI_raw": system.calculateWCI(wSR, wTR, wOS),
        "PUE_raw": system.calculatePUE(wSR, wTR, wOS),
        "EW_raw": system.calculateEW(),
        "ICU_stor_raw": system.calculateICUStorage(),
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

    # Simulation phases
    active_hours = 200
    idle_hours = 200
    sleep_hours = 200

    total_hours = active_hours + idle_hours + sleep_hours

    hours = []

    gsi_values = []
    nec_values = []
    ghg_values = []
    ew_values = []
    icu_stor_values = []
    used_storage_values = []
    available_storage_values = []

    phase_values = []

    for hour in range(total_hours + 1):

        # Phase 1: active / aggressive configuration
        if hour == 0:
            set_dev_devices_operation(
                system,
                sr_mode="min",
                tr_mode="min",
                operational_state="active"
            )

        # Phase 2: idle / intermediate configuration
        if hour == active_hours:
            set_dev_devices_operation(
                system,
                sr_mode="mid",
                tr_mode="mid",
                operational_state="idle"
            )

        # Phase 3: sleep / conservative configuration
        if hour == active_hours + idle_hours:
            set_dev_devices_operation(
                system,
                sr_mode="max",
                tr_mode="max",
                operational_state="sleep"
            )

        metrics = collect_metrics(system, wSR, wTR, wOS)

        hours.append(hour)
        gsi_values.append(metrics["GSI"])
        nec_values.append(metrics["NEC_norm"])
        ghg_values.append(metrics["GHG_norm"])
        ew_values.append(metrics["EW_norm"])
        icu_stor_values.append(metrics["ICU_stor_norm"])
        used_storage_values.append(metrics["usedStorage"])
        available_storage_values.append(metrics["availableStorage"])

        if hour < active_hours:
            phase_values.append("active")
        elif hour < active_hours + idle_hours:
            phase_values.append("idle")
        else:
            phase_values.append("sleep")

        try:
            system.step(deltaTime, wSR, wTR, wOS)
        except ValueError as error:
            print(f"Simulation stopped at hour {hour}: {error}")
            break

    # =========================
    # Plot 1: GSI
    # =========================

    plt.figure(figsize=(10, 5))
    plt.plot(hours, gsi_values)
    plt.axvline(active_hours, linestyle="--", label="Active → Idle")
    plt.axvline(active_hours + idle_hours, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title("GSI response to manual control changes")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True)
    plt.show()

    # =========================
    # Plot 2: Key normalized metrics
    # =========================

    plt.figure(figsize=(12, 6))
    plt.plot(hours, nec_values, label="NEC'")
    plt.plot(hours, ghg_values, label="GHG'")
    plt.plot(hours, ew_values, label="EW'")
    plt.plot(hours, icu_stor_values, label="ICU_stor'")
    plt.axvline(active_hours, linestyle="--", label="Active → Idle")
    plt.axvline(active_hours + idle_hours, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("Normalized value")
    plt.title("Metric response to manual control changes")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True)
    plt.show()

    # =========================
    # Plot 3: Storage
    # =========================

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

    # =========================
    # Final report
    # =========================

    print("=== MANUAL CONTROL VALIDATION FINISHED ===")
    print("Final hour:", hours[-1])
    print("Final GSI:", gsi_values[-1])
    print("Final used storage:", used_storage_values[-1])
    print("Final available storage:", available_storage_values[-1])

    print()
    print("Expected behavior:")
    print("- During active phase: higher NEC/GHG, faster storage growth, faster degradation.")
    print("- During idle phase: intermediate behavior.")
    print("- During sleep phase: lower NEC/GHG, slower storage growth, slower degradation.")
    print("- GSI should change after each manual control transition.")


if __name__ == "__main__":
    main()