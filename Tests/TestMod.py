# validate_module.py

from Deployment.DeviceType import DeviceType
from Deployment.ModuleDevice import ModuleDevice
from Deployment.Module import Module


def create_module():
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

    sensor_group = ModuleDevice(
        deviceType=sensor_type,
        moduleId="A",
        quantity=100,
        currentSR=10,
        currentTR=60,
        operationalState="active"
    )

    module = Module(
        moduleName="CO2 Monitoring Module",
        moduleId="A"
    )

    module.addModuleDevice(sensor_group, moduleDeviceId="co2_sensors")

    return module, sensor_group


def test_module_creation():
    module, sensor_group = create_module()

    assert module.moduleId == "A"
    assert len(module.getAllModuleDevices()) == 1
    assert module.getModuleDevice("co2_sensors") == sensor_group

    print("Module creation validated successfully.")


def test_module_energy():
    module, _ = create_module()

    nec = module.NEC(wSR=1/3, wTR=1/3, wOS=1/3)
    ce = module.CE(wSR=1/3, wTR=1/3, wOS=1/3)

    assert nec > 0
    assert ce == 0

    print("Module NEC/CE validated successfully.")


def test_module_traffic_and_data():
    module, _ = create_module()

    traffic = module.traffic()
    generated_data = module.generatedData(deltaTime=3600)

    assert traffic > 0
    assert generated_data > 0

    print("Module traffic and generated data validated successfully.")


def test_module_wfab_ew_ede():
    module, _ = create_module()

    wfab = module.wFab()
    ew = module.EW()
    ede_num = module.EDENum()
    ede_den = module.EDEDen()

    assert wfab > 0
    assert ew > 0
    assert ede_num > 0
    assert ede_den > 0
    assert ede_num <= ede_den

    print("Module water, EW and EDE validated successfully.")


def test_module_bounds():
    module, _ = create_module()

    nec_min = module.calculateNECBound(useMax=False)
    nec_max = module.calculateNECBound(useMax=True)

    ce_min = module.calculateCEBound(useMax=False)
    ce_max = module.calculateCEBound(useMax=True)

    ew_min = module.calculateEWBound(useMax=False)
    ew_max = module.calculateEWBound(useMax=True)

    assert nec_max > nec_min
    assert ce_min == 0
    assert ce_max == 0
    assert ew_max > ew_min

    print("Module bounds validated successfully.")


def test_module_lifetime_update():
    module, sensor_group = create_module()

    initial_rl = sensor_group.remainingLifetime

    module.updateModuleRemainingLifetime(
        deltaTime=3600,
        wSR=1/3,
        wTR=1/3,
        wOS=1/3
    )

    assert sensor_group.remainingLifetime < initial_rl

    print("Module lifetime update validated successfully.")


def test_module_controls():
    module, sensor_group = create_module()

    module.setAllDevControls(
        SR=600,
        TR=1800,
        operationalState="sleep"
    )

    assert sensor_group.currentSR == 600
    assert sensor_group.currentTR == 1800
    assert sensor_group.operationalState == "sleep"

    print("Module control helpers validated successfully.")


def main():
    print("=== VALIDATING Module ===")

    test_module_creation()
    test_module_energy()
    test_module_traffic_and_data()
    test_module_wfab_ew_ede()
    test_module_bounds()
    test_module_lifetime_update()
    test_module_controls()

    print("=== Module validation finished successfully ===")


if __name__ == "__main__":
    main()