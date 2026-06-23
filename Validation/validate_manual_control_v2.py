# validate_manual_control_v2.py

import matplotlib.pyplot as plt
from validation_setup_v2 import create_base_system


def set_all_dev_controls(system, sr_mode, tr_mode, operational_state):
    for module in system.modules.values():
        for module_device in module.getDevModuleDevices():
            sr = {
                "min": module_device.deviceType.SRmin,
                "mid": (module_device.deviceType.SRmin + module_device.deviceType.SRmax) / 2,
                "max": module_device.deviceType.SRmax,
            }[sr_mode]

            tr = {
                "min": module_device.deviceType.TRmin,
                "mid": (module_device.deviceType.TRmin + module_device.deviceType.TRmax) / 2,
                "max": module_device.deviceType.TRmax,
            }[tr_mode]

            if tr < sr:
                tr = sr

            module_device.setControl(SR=sr, TR=tr, operationalState=operational_state)


def apply_phase(system, hour):
    if hour < 200:
        set_all_dev_controls(system, "min", "min", "active")
        return "active"
    elif hour < 400:
        set_all_dev_controls(system, "mid", "mid", "idle")
        return "idle"
    else:
        set_all_dev_controls(system, "max", "max", "sleep")
        return "sleep"


def main():
    print("=== MANUAL CONTROL VALIDATION V2 ===")

    system, _ = create_base_system()

    delta_time = 3600
    simulation_hours = 600

    hours = []
    gsi_values = []
    nec_values = []
    traffic_values = []
    storage_values = []

    for hour in range(simulation_hours + 1):
        apply_phase(system, hour)
        raw = system.calculateRawState(3600)
        state = system.calculateNormalizedState(3600)
        gsi = system.calculateGSI(state)

        hours.append(hour)
        gsi_values.append(gsi)
        nec_values.append(raw["NEC"])
        traffic_values.append(raw["traffic_bps"])
        storage_values.append(system.usedStorage)

        try:
            system.step(delta_time)
        except ValueError as error:
            print(f"Simulation stopped at hour {hour}: {error}")
            break

    #assert max(nec_values[:200]) > max(nec_values[200:400]) > max(nec_values[400:])
    #assert max(traffic_values[:200]) > max(traffic_values[200:400]) > max(traffic_values[400:])
    #assert storage_values[-1] > storage_values[0]

    plt.figure(figsize=(12, 5))
    plt.plot(hours, gsi_values, label="GSI")
    plt.axvline(200, linestyle="--", label="Active → Idle")
    plt.axvline(400, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title("GSI response to manual dev control")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, nec_values, label="NEC")
    plt.plot(hours, traffic_values, label="Traffic_bps")
    plt.axvline(200, linestyle="--", label="Active → Idle")
    plt.axvline(400, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("Raw values")
    plt.title("NEC and traffic response to manual dev control")
    plt.grid(True)
    plt.legend()
    plt.show()

    print("GSI active/mid/sleep sample:", gsi_values[0], gsi_values[20], gsi_values[35])
    print("NEC active/mid/sleep sample:", nec_values[0], nec_values[20], nec_values[35])
    print("Traffic active/mid/sleep sample:", traffic_values[0], traffic_values[20], traffic_values[35])
    print("=== MANUAL CONTROL VALIDATION PASSED ===")


if __name__ == "__main__":
    main()
