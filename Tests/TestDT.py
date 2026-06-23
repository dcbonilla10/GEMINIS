from Deployment.DeviceType import DeviceType


def test_valid_dev_device_type():
    sensor = DeviceType(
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

    assert sensor.deviceName == "CO2 Sensor"
    assert sensor.category == "dev"
    assert sensor.data == 32
    assert sensor.SRmin == 2
    assert sensor.SRmax == 600
    assert sensor.TRmin == 2
    assert sensor.TRmax == 1800

    print("Valid dev DeviceType created successfully.")


def test_valid_net_device_type():
    access_point = DeviceType(
        deviceName="IoT Access Point",
        devId="AP-001",
        category="net",

        energyMin=5,
        energyMax=30,

        waterFab=0.05,

        lifespanMin=4,
        lifespanMax=10,
        degradationCoef=2,

        weight=1450,
        recyclability=0.5,

        provCapNet=12_000,
        data=0,

        provCapStor=0,
        provCapMem=20_000,
        provCapCpu=0.02,

        kMem=1,
        kCpu=0.000002,
        SRmin=0,
        SRmax=0,
        TRmin=0,
        TRmax=0
    )

    assert access_point.category == "net"
    assert access_point.provCapNet == 12_000
    assert access_point.SRmin == 0
    assert access_point.TRmin == 0

    print("Valid net DeviceType created successfully.")


def test_valid_sys_device_type():
    server = DeviceType(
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

    assert server.category == "sys"
    assert server.provCapStor == 2_000_000_000
    assert server.provCapMem == 50_000
    assert server.provCapCpu == 0.1

    print("Valid sys DeviceType created successfully.")


def test_invalid_dev_without_sr_tr():
    try:
        DeviceType(
            deviceName="Invalid Sensor",
            devId="BAD-DEV",
            category="dev",

            energyMin=0.1,
            energyMax=0.5,

            waterFab=0.001,

            lifespanMin=2,
            lifespanMax=5,
            degradationCoef=2,

            weight=3,
            recyclability=0.5,

            provCapNet=0,
            data=32,

            provCapStor=0,
            provCapMem=0,
            provCapCpu=0,

            kMem=0,
            kCpu=0,
            SRmin=0,
            SRmax=0,
            TRmin=0,
            TRmax=0
        )

        raise AssertionError("Invalid dev DeviceType was accepted")

    except ValueError:
        print("Invalid dev without SR/TR correctly rejected.")


def test_invalid_net_with_sr_tr():
    try:
        DeviceType(
            deviceName="Invalid AP",
            devId="BAD-NET",
            category="net",

            energyMin=5,
            energyMax=30,

            waterFab=0.05,

            lifespanMin=4,
            lifespanMax=10,
            degradationCoef=2,

            weight=1450,
            recyclability=0.5,

            provCapNet=12_000,
            data=0,

            provCapStor=0,
            provCapMem=20_000,
            provCapCpu=0.02,

            kMem=1,
            kCpu=0.000002,

            SRmin=10,
            SRmax=100,
            TRmin=10,
            TRmax=100
        )

        raise AssertionError("Invalid net DeviceType with SR/TR was accepted")

    except ValueError:
        print("Invalid net with SR/TR correctly rejected.")


def main():
    print("=== VALIDATING DeviceType ===")

    test_valid_dev_device_type()
    test_valid_net_device_type()
    test_valid_sys_device_type()

    test_invalid_dev_without_sr_tr()
    test_invalid_net_with_sr_tr()

    print("=== DeviceType validation finished successfully ===")


if __name__ == "__main__":
    main()