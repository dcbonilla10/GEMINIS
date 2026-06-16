from Deployment.Device import Device
from Deployment.Module_Old import Module
from Deployment.System import System


def create_test_system():
    # =========================
    # Devices
    # =========================

    co2_sensor = Device(
        deviceName="CO2 Sensor",
        devId="SCD30-001",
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
        currentSR=10,
        TRmin=10,
        TRmax=1800,
        currentTR=60,
        operationalState="active"
    )

    temp_sensor = Device(
        deviceName="Temperature Sensor",
        devId="DHT22-001",
        category="dev",
        energyMin=0.01,
        energyMax=0.10,
        waterFab=0.0005,
        lifespanMin=2,
        lifespanMax=6,
        degradationCoef=2,
        weight=2.5,
        recyclability=0.5,
        provCapNet=0,
        data=16,
        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,
        kMem=0,
        kCpu=0,
        SRmin=5,
        SRmax=900,
        currentSR=30,
        TRmin=30,
        TRmax=1800,
        currentTR=300,
        operationalState="active"
    )

    access_point = Device(
        deviceName="Access Point",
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
        provCapNet=100,      # bytes/s provisioned for IoT
        data=0,
        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,
        kMem=1,
        kCpu=2,
        SRmin=10,
        SRmax=11,
        currentSR=10,
        TRmin=10,
        TRmax=11,
        currentTR=10,
        operationalState="active"
    )

    server = Device(
        deviceName="Edge Server",
        devId="SERVER-001",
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
        provCapStor=500_000_000,     # 500 MB provisioned storage
        provCapMem=100,      # 100 MB usable memory for IoT workload
        provCapCpu=2.0,              # provisioned CPU capacity
        kMem=2,
        kCpu=5,
        SRmin=10,
        SRmax=11,
        currentSR=10,
        TRmin=10,
        TRmax=11,
        currentTR=10,
        operationalState="active"
    )

    # =========================
    # Modules
    # =========================

    co2_module = Module(
        moduleName="CO2 Monitoring Module",
        moduleId="M-CO2"
    )
    co2_module.addDevice(co2_sensor, quantity=5)

    temp_module = Module(
        moduleName="Temperature Monitoring Module",
        moduleId="M-TEMP"
    )
    temp_module.addDevice(temp_sensor, quantity=10)

    # =========================
    # System
    # =========================

    weights = {
        "WCI": 0.10,
        "NEC": 0.10,
        "PUE": 0.10,
        "GHG": 0.10,
        "EW": 0.10,
        "EDE": 0.10,
        "ICU_cpu": 0.10,
        "ICU_mem": 0.10,
        "ICU_stor": 0.10,
        "ICU_net": 0.10
    }

    system = System(
        emissionFactor=0.182,
        coolingWaterFactor=0.0005,
        mu=0.6,
        sigma=0.17,
        weights=weights,
        initialUsedStorage=10_000_000
    )

    system.addModule(co2_module)
    system.addModule(temp_module)

    system.addSharedDevice(access_point, quantity=1)
    system.addSharedDevice(server, quantity=1)

    system.updateMetricBounds()

    return system