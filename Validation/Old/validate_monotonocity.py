from validation_setup import create_test_system


def get_first_dev_device(system):
    for module in system.modules.values():
        for device in module.devices.keys():
            if device.category == "dev":
                return device
    raise ValueError("No dev device found")


def main():
    system = create_test_system()

    wSR = 1 / 3
    wTR = 1 / 3
    wOS = 1 / 3
    deltaTime = 3600

    device = get_first_dev_device(system)

    print("=== MONOTONICITY VALIDATION ===")
    print("Testing device:", device.deviceName)
    print()

    # Test SR effect
    device.operationalState = "active"
    device.currentTR = 600

    device.currentSR = device.SRmax
    low_sampling_traffic = device.calculateTraffic()
    low_sampling_data = device.calculateGeneratedData(deltaTime)
    low_sampling_energy = device.calculateEnergy(wSR, wTR, wOS)

    device.currentSR = device.SRmin
    device.currentTR = max(device.currentTR, device.currentSR)
    high_sampling_traffic = device.calculateTraffic()
    high_sampling_data = device.calculateGeneratedData(deltaTime)
    high_sampling_energy = device.calculateEnergy(wSR, wTR, wOS)

    print("SR TEST")
    print("Traffic with slow sampling:", low_sampling_traffic)
    print("Traffic with fast sampling:", high_sampling_traffic)
    print("Generated data with slow sampling:", low_sampling_data)
    print("Generated data with fast sampling:", high_sampling_data)
    print("Energy with slow sampling:", low_sampling_energy)
    print("Energy with fast sampling:", high_sampling_energy)
    print()

    assert high_sampling_traffic >= low_sampling_traffic
    assert high_sampling_data >= low_sampling_data
    assert high_sampling_energy >= low_sampling_energy

    # Test OS effect
    device.currentSR = 10
    device.currentTR = 60

    os_results = {}

    for state in ["active", "idle", "sleep", "off"]:
        device.operationalState = state
        os_results[state] = {
            "z": device.calculateZ(wSR, wTR, wOS),
            "energy": device.calculateEnergy(wSR, wTR, wOS),
            "traffic": device.calculateTraffic(),
            "generated_data": device.calculateGeneratedData(deltaTime)
        }

    print("OS TEST")
    for state, result in os_results.items():
        print(state, result)

    assert os_results["active"]["energy"] >= os_results["idle"]["energy"]
    assert os_results["idle"]["energy"] >= os_results["sleep"]["energy"]
    assert os_results["off"]["traffic"] == 0
    assert os_results["off"]["generated_data"] == 0

    print()
    print("Monotonicity validation passed.")


if __name__ == "__main__":
    main()