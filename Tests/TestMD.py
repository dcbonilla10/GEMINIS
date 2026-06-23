from Deployment.DeviceType import DeviceType
from Deployment.ModuleDevice import ModuleDevice


def create_device_types():
    sensor_type = DeviceType(
        deviceName="CO2 Sensor",
        devId="SCD30",
        category="dev",

        energyMin=0.05,
        energyMax=0.50,

        waterFab=0.001,

        lifespanMin=2,
        lifespanMax=5,
        degradationCoef=2,

        weight=3.4,
        recyclability=0.6,

        provCapNet=0,
        data=32,

        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,

        kMem=0,
        kCpu=0,

        SRmin=2,
        SRmax=600,
        TRmin=2,
        TRmax=1800
    )

    server_type = DeviceType(
        deviceName="IoT Edge Server",
        devId="EDGE-001",
        category="sys",

        energyMin=80,
        energyMax=230,

        waterFab=1.2,

        lifespanMin=5,
        lifespanMax=10,
        degradationCoef=2,

        weight=9400,
        recyclability=0.7,

        provCapNet=0,
        data=0,

        provCapStor=2_000_000_000,
        provCapMem=50_000,
        provCapCpu=0.1,

        kMem=4,
        kCpu=0.0000078,

        SRmin=0,
        SRmax=0,
        TRmin=0,
        TRmax=0
    )

    return sensor_type, server_type


def test_dev_module_device():
    sensor_type, _ = create_device_types()

    module_device = ModuleDevice(
        deviceType=sensor_type,
        moduleId="A",
        quantity=100,
        currentSR=10,
        currentTR=60,
        operationalState="active"
    )

    assert module_device.deviceType == sensor_type
    assert module_device.moduleId == "A"
    assert module_device.quantity == 100
    assert module_device.currentSR == 10
    assert module_device.currentTR == 60
    assert module_device.operationalState == "active"

    print("Dev ModuleDevice created successfully.")


def test_dev_payload_traffic_generated_data():
    sensor_type, _ = create_device_types()

    module_device = ModuleDevice(
        deviceType=sensor_type,
        moduleId="A",
        quantity=100,
        currentSR=10,
        currentTR=60,
        operationalState="active"
    )

    payload_per_device = module_device.getPayloadPerDevice()
    total_payload = module_device.getTotalPayload()

    traffic_per_device = module_device.calculateTrafficPerDevice()
    total_traffic = module_device.calculateTotalTraffic()

    generated_data = module_device.calculateTotalGeneratedData(deltaTime=3600)

    assert payload_per_device == 32 * (60 / 10)
    assert total_payload == 100 * payload_per_device

    assert traffic_per_device == payload_per_device / 60
    assert total_traffic == 100 * traffic_per_device

    assert generated_data == 100 * 32 * (3600 / 10)

    print("Payload, traffic and generated data validated successfully.")


def test_dev_energy_and_z():
    sensor_type, _ = create_device_types()

    module_device = ModuleDevice(
        deviceType=sensor_type,
        moduleId="A",
        quantity=100,
        currentSR=10,
        currentTR=60,
        operationalState="active"
    )

    z = module_device.getZ(wSR=1/3, wTR=1/3, wOS=1/3)
    energy_per_device = module_device.getEnergy(wSR=1/3, wTR=1/3, wOS=1/3)
    total_energy = module_device.getTotalEnergy(wSR=1/3, wTR=1/3, wOS=1/3)

    assert 0 <= z <= 1
    assert sensor_type.energyMin <= energy_per_device <= sensor_type.energyMax
    assert total_energy == 100 * energy_per_device

    print("Z and energy validated successfully.")


def test_dev_turn_off():
    sensor_type, _ = create_device_types()

    module_device = ModuleDevice(
        deviceType=sensor_type,
        moduleId="A",
        quantity=100,
        currentSR=10,
        currentTR=60,
        operationalState="active"
    )

    module_device.turnOff()

    assert module_device.operationalState == "off"
    assert module_device.getZ(1/3, 1/3, 1/3) == 0
    assert module_device.getEnergy(1/3, 1/3, 1/3) == 0
    assert module_device.calculateTotalTraffic() == 0
    assert module_device.calculateTotalGeneratedData(3600) == 0

    print("Turn off behavior validated successfully.")


def test_sys_module_device():
    _, server_type = create_device_types()

    server = ModuleDevice(
        deviceType=server_type,
        moduleId="shared",
        quantity=1,
        currentSR = 0,
        currentTR = 0,
        operationalState="active"
    )

    assert server.currentSR == 0
    assert server.currentTR == 0
    assert server.NetPC() == 0
    assert server.StoPC() > 0
    assert server.MemPC() > 0
    assert server.CpuPC() > 0

    mem_usage = server.MemUC(totalTraffic=6400)
    cpu_usage = server.CpuUC(totalTraffic=6400)

    assert mem_usage > 0
    assert cpu_usage > 0

    print("Sys ModuleDevice validated successfully.")


def test_invalid_tr_lower_than_sr():
    sensor_type, _ = create_device_types()

    try:
        ModuleDevice(
            deviceType=sensor_type,
            moduleId="A",
            quantity=100,
            currentSR=60,
            currentTR=10,
            operationalState="active"
        )

        raise AssertionError("Invalid TR < SR was accepted")

    except ValueError:
        print("Invalid TR < SR correctly rejected.")


def main():
    print("=== VALIDATING ModuleDevice ===")

    test_dev_module_device()
    test_dev_payload_traffic_generated_data()
    test_dev_energy_and_z()
    test_dev_turn_off()
    test_sys_module_device()
    test_invalid_tr_lower_than_sr()

    print("=== ModuleDevice validation finished successfully ===")


if __name__ == "__main__":
    main()