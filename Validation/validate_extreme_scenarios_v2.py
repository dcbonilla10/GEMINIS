# validate_extreme_scenarios_v2.py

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


def set_shared_states(system, net_state, sys_state):
    for shared_device in system.sharedDevices.values():
        if shared_device.deviceType.category == "net":
            shared_device.setOperationalState(net_state)
        elif shared_device.deviceType.category == "sys":
            shared_device.setOperationalState(sys_state)


def collect(system, label):
    raw = system.calculateRawState(3600)
    state = system.calculateNormalizedState(3600)
    gsi = system.calculateGSI(state)

    print(f"\n=== {label} ===")
    print("Raw:", raw)
    print("Normalized:", state)
    print("GSI:", gsi)

    return raw, state, gsi


def main():
    print("=== EXTREME SCENARIOS VALIDATION V2 ===")

    system, _ = create_base_system()

    set_all_dev_controls(system, "min", "min", "active")
    set_shared_states(system, "active", "active")
    raw_high, state_high, gsi_high = collect(system, "HIGH INTENSITY")

    set_all_dev_controls(system, "mid", "mid", "idle")
    set_shared_states(system, "idle", "idle")
    raw_mid, state_mid, gsi_mid = collect(system, "MID INTENSITY")

    set_all_dev_controls(system, "max", "max", "sleep")
    set_shared_states(system, "sleep", "idle")
    raw_low, state_low, gsi_low = collect(system, "LOW INTENSITY")

    assert raw_high["NEC"] > raw_mid["NEC"] > raw_low["NEC"]
    assert raw_high["traffic_bps"] > raw_mid["traffic_bps"] > raw_low["traffic_bps"]
    assert raw_high["CE"] >= raw_mid["CE"] >= raw_low["CE"]

    for state in [state_high, state_mid, state_low]:
        for metric, value in state.items():
            assert 0 <= value <= 1, f"{metric} outside [0, 1]: {value}"

    for gsi in [gsi_high, gsi_mid, gsi_low]:
        assert 0 <= gsi <= 1

    print("\n=== EXTREME SCENARIOS VALIDATION PASSED ===")


if __name__ == "__main__":
    main()
