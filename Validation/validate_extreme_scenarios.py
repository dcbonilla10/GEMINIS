from validation_setup import create_test_system


def set_devices_to_minimum_operation(system):
    for module in system.modules.values():
        for device in module.devices.keys():
            device.currentSR = device.SRmax
            device.currentTR = device.TRmax
            device.operationalState = "sleep"


def set_devices_to_maximum_operation(system):
    for module in system.modules.values():
        for device in module.devices.keys():
            device.currentSR = device.SRmin
            device.currentTR = max(device.TRmin, device.currentSR)
            device.operationalState = "active"


def set_devices_to_intermediate_operation(system):
    for module in system.modules.values():
        for device in module.devices.keys():
            device.currentSR = (device.SRmin + device.SRmax) / 2
            device.currentTR = max((device.TRmin + device.TRmax) / 2, device.currentSR)
            device.operationalState = "idle"


def print_metrics(system, label, wSR, wTR, wOS):
    state = system.calculateNormalizedState(wSR, wTR, wOS)
    gsi = system.calculateGSI(wSR, wTR, wOS)

    print(f"=== {label} ===")
    print("NEC:", system.calculateNEC(wSR, wTR, wOS))
    print("GHG:", system.calculateGHG(wSR, wTR, wOS))
    print("WCI:", system.calculateWCI(wSR, wTR, wOS))
    print("PUE:", system.calculatePUE(wSR, wTR, wOS))
    print("ICU_net:", system.calculateICUNet())
    print("ICU_stor:", system.calculateICUStorage())
    print("ICU_mem:", system.calculateICUMemory())
    print("ICU_cpu:", system.calculateICUCPU())
    print("Normalized state:", state)
    print("GSI:", gsi)
    print()


def main():
    wSR = 1 / 3
    wTR = 1 / 3
    wOS = 1 / 3

    system_min = create_test_system()
    set_devices_to_minimum_operation(system_min)
    print_metrics(system_min, "MINIMUM OPERATION", wSR, wTR, wOS)

    system_mid = create_test_system()
    set_devices_to_intermediate_operation(system_mid)
    print_metrics(system_mid, "INTERMEDIATE OPERATION", wSR, wTR, wOS)

    system_max = create_test_system()
    set_devices_to_maximum_operation(system_max)
    print_metrics(system_max, "MAXIMUM OPERATION", wSR, wTR, wOS)


if __name__ == "__main__":
    main()