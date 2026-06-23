# validate_system.py

from Deployment.DeviceType import DeviceType
from Deployment.ModuleDevice import ModuleDevice
from Deployment.Module import Module
from Deployment.System import System


def create_test_system():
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

    ap_type = DeviceType(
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

    sensor_group = ModuleDevice(
        deviceType=sensor_type,
        moduleId="A",
        quantity=1000,
        currentSR=10,
        currentTR=60,
        operationalState="active"
    )

    module = Module(
        moduleName="CO2 Monitoring Module",
        moduleId="A"
    )

    module.addModuleDevice(sensor_group, moduleDeviceId="co2_sensors")

    shared_ap = ModuleDevice(
        deviceType=ap_type,
        moduleId="shared",
        quantity=1,
        currentSR=0,
        currentTR=0,
        operationalState="active"
    )

    shared_server = ModuleDevice(
        deviceType=server_type,
        moduleId="shared",
        quantity=1,
        currentSR=0,
        currentTR=0,
        operationalState="active"
    )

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
        initialUsedStorage=0,
        wOS=1/3,
        wSR=1/3,
        wTR=1/3
    )

    system.addModule(module)
    system.addSharedDevice(shared_ap, sharedDeviceId="shared_ap")
    system.addSharedDevice(shared_server, sharedDeviceId="shared_server")

    system.updateMetricBounds()

    return system, module, sensor_group, shared_ap, shared_server


def test_system_creation_and_bounds():
    system, _, _, _, _ = create_test_system()

    assert len(system.modules) == 1
    assert len(system.sharedDevices) == 2

    assert system.NECmax > system.NECmin
    assert system.CEmax > system.CEmin
    assert system.GHGmax > system.GHGmin
    assert system.WCImax > system.WCImin
    assert system.EWmax > system.EWmin
    assert system.PUEmax > 1

    print("System creation and metric bounds validated successfully.")


def test_system_raw_metrics():
    system, _, _, _, _ = create_test_system()

    raw = system.calculateRawState()

    assert raw["NEC"] > 0
    assert raw["CE"] > 0
    assert raw["PUE"] > 1
    assert raw["GHG"] > 0
    assert raw["WCI"] > 0
    assert raw["EW"] > 0
    assert 0 <= raw["EDE"] <= 1

    assert raw["traffic_avg"] > 0
    assert raw["ICU_net"] >= 0
    assert raw["ICU_mem"] >= 0
    assert raw["ICU_cpu"] >= 0
    assert raw["ICU_stor"] >= 0

    print("System raw metrics validated successfully.")


def test_system_normalized_state_and_gsi():
    system, _, _, _, _ = create_test_system()

    state = system.calculateNormalizedState()
    gsi = system.calculateGSI(state)

    required_metrics = {
        "WCI",
        "NEC",
        "PUE",
        "GHG",
        "EW",
        "EDE",
        "ICU_cpu",
        "ICU_mem",
        "ICU_stor",
        "ICU_net"
    }

    assert set(state.keys()) == required_metrics

    for metric, value in state.items():
        assert 0 <= value <= 1, f"{metric} is outside [0, 1]: {value}"

    assert 0 <= gsi <= 1

    print("System normalized state and GSI validated successfully.")


def test_system_step():
    system, _, sensor_group, _, _ = create_test_system()

    initial_storage = system.usedStorage
    initial_rl = sensor_group.remainingLifetime

    state, gsi = system.step(deltaTime=3600)

    assert system.usedStorage > initial_storage
    assert sensor_group.remainingLifetime < initial_rl

    assert 0 <= gsi <= 1

    for metric, value in state.items():
        assert 0 <= value <= 1, f"{metric} is outside [0, 1]: {value}"

    print("System step dynamics validated successfully.")


def test_system_control_effect():
    system, module, _, shared_ap, shared_server = create_test_system()

    raw_active = system.calculateRawState()
    gsi_active = system.calculateGSI(system.calculateNormalizedState())

    module.setAllDevControls(
        SR=600,
        TR=1800,
        operationalState="sleep"
    )

    shared_ap.setOperationalState("sleep")
    shared_server.setOperationalState("idle")

    raw_sleep = system.calculateRawState()
    gsi_sleep = system.calculateGSI(system.calculateNormalizedState())

    assert raw_sleep["NEC"] < raw_active["NEC"]
    assert raw_sleep["CE"] <= raw_active["CE"]
    assert raw_sleep["traffic_avg"] < raw_active["traffic_avg"]

    assert 0 <= gsi_active <= 1
    assert 0 <= gsi_sleep <= 1

    print("System control effect validated successfully.")
    print("GSI active:", gsi_active)
    print("GSI sleep:", gsi_sleep)


def test_storage_constraint():
    system, module, _, _, _ = create_test_system()

    system.usedStorage = system.StoPC() - 100

    try:
        system.step(deltaTime=3600)

        raise AssertionError("Storage constraint was not triggered")

    except ValueError:
        print("Storage constraint correctly triggered.")


def main():
    print("=== VALIDATING System ===")

    test_system_creation_and_bounds()
    test_system_raw_metrics()
    test_system_normalized_state_and_gsi()
    test_system_step()
    test_system_control_effect()
    test_storage_constraint()

    print("=== System validation finished successfully ===")


if __name__ == "__main__":
    main()