from Deployment.DeviceType import DeviceType
from Deployment.ModuleDevice import ModuleDevice
from Deployment.Module import Module
from Deployment.System import System


def create_device_types():
    sensorA = DeviceType(
        #SMALL SENSOR
        deviceName="SensorA",
        devId="A",
        category="dev",
        energyMin=0.0005,
        energyMax=0.0125,
        waterFab=100,
        lifespanMin=2,
        lifespanMax=5,
        degradationCoef=1.5,
        weight=10,
        recyclability=0.4,
        provCapNet=0,
        data=5,
        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,
        kMem=0,
        kCpu=0,
        SRmin=1,
        SRmax=3600,
        TRmin=1,
        TRmax=3600
    )

    sensorB = DeviceType(
        #MEDIUM SENSOR
        deviceName="SensorB",
        devId="B",
        category="dev",
        energyMin=0.01,
        energyMax=0.2,
        waterFab=300,
        lifespanMin=2,
        lifespanMax=10,
        degradationCoef=1.5,
        weight=100,
        recyclability=0.5,
        provCapNet=0,
        data=16,
        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,
        kMem=0,
        kCpu=0,
        SRmin=5,
        SRmax=600,
        TRmin=5,
        TRmax=3600
    )

    sensorC = DeviceType(
        #BIG SENSOR
        deviceName="SensorC",
        devId="C",
        category="dev",
        energyMin=0.2,
        energyMax=2.0,
        waterFab=600,
        lifespanMin=3,
        lifespanMax=7,
        degradationCoef=1.5,
        weight=200,
        recyclability=0.6,
        provCapNet=0,
        data=50,
        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,
        kMem=0,
        kCpu=0,
        SRmin=1,
        SRmax=3600,
        TRmin=1,
        TRmax=3600
    )

    camera = DeviceType(
        #camera
        deviceName="camera",
        devId="camera",
        category="dev",
        energyMin=0.2,
        energyMax=25,
        waterFab=800,
        lifespanMin=3,
        lifespanMax=10,
        degradationCoef=1.5,
        weight=400,
        recyclability=0.6,
        provCapNet=0,
        data=100*1000,
        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,
        kMem=0,
        kCpu=0,
        SRmin=0.07,
        SRmax=10,
        TRmin=0.07,
        TRmax=600
    )


    apA = DeviceType(
        #Small AP
        deviceName="ApA",
        devId="ApA",
        category="net",
        energyMin=2.0,
        energyMax=15.0,
        waterFab=800,
        lifespanMin=4,
        lifespanMax=10,
        degradationCoef=1.5,
        weight=400,
        recyclability=0.6,
        provCapNet=50_000,  # bytes/s
        data=0,
        provCapStor=0,
        provCapMem=32_000,  # bytes, usable processing/buffer memory abstraction
        provCapCpu=0.05,  # core·GHz abstraction
        kMem=60,  # bytes of memory pressure per byte/s processed
        kCpu=0.18,  # core·GHz per byte/s processed
        SRmin=0,
        SRmax=0,
        TRmin=0,
        TRmax=0
    )

    apB = DeviceType(
        #Big AP
        deviceName="ApB",
        devId="ApB",
        category="net",
        energyMin=8.0,
        energyMax=35.0,
        waterFab=1000,
        lifespanMin=5,
        lifespanMax=12,
        degradationCoef=1.5,
        weight=2000,
        recyclability=0.6,
        provCapNet=500_000,  # bytes/s
        data=0,
        provCapStor=0,
        provCapMem=256_000,  # bytes
        provCapCpu=0.25,  # core·GHz
        kMem=60,
        kCpu=0.18,
        SRmin=0,
        SRmax=0,
        TRmin=0,
        TRmax=0
    )

    servA = DeviceType(
        #Small Server
        deviceName="ServA",
        devId="ServA",
        category="sys",
        energyMin=100.0,
        energyMax=250.0,
        waterFab=4000,
        lifespanMin=4,
        lifespanMax=10,
        degradationCoef=1.5,
        weight=6000,
        recyclability=0.6,
        provCapNet=0,
        data=0,
        provCapStor=64_000_000_000,  # bytes, 64 GB usable storage
        provCapMem=2_000_000_000,  # bytes, 2 GB usable memory abstraction
        provCapCpu=4.0,  # core·GHz abstraction
        kMem=60,  # memory pressure per byte/s processed
        kCpu=0.18,  # core·GHz per byte/s processed
        SRmin=0,
        SRmax=0,
        TRmin=0,
        TRmax=0
    )

    servB = DeviceType(
        #Big Server
        deviceName="SensorB",
        devId="B",
        category="sys",
        energyMin=400.0,
        energyMax=800.0,
        waterFab=8000,
        lifespanMin=5,
        lifespanMax=10,
        degradationCoef=1.5,
        weight=10000,
        recyclability=0.7,
        provCapNet=0,
        data=0,
        provCapStor=2_000_000_000_000,  # bytes, 2 TB usable storage
        provCapMem=32_000_000_000,  # bytes, 32 GB usable memory abstraction
        provCapCpu=32.0,  # core·GHz abstraction
        kMem=60,
        kCpu=0.18,
        SRmin=0,
        SRmax=0,
        TRmin=0,
        TRmax=0
    )

    return sensorA, sensorB, sensorC, camera, apA, apB, servA, servB



def create_base_system():
    sensorA, sensorB, sensorC, camera, apA, apB, servA, servB = create_device_types()

    groupA = ModuleDevice(
        deviceType=sensorA,
        moduleId="A",
        quantity=100,
        currentSR=10,
        currentTR=60,
        operationalState="active"
    )

    groupB = ModuleDevice(
        deviceType=sensorB,
        moduleId="B",
        quantity=45,
        currentSR=5,
        currentTR=35,
        operationalState="active"
    )

    groupC = ModuleDevice(
        deviceType=sensorC,
        moduleId="C",
        quantity=20,
        currentSR=10,
        currentTR=60,
        operationalState="active"
    )

    groupCam = ModuleDevice(
        deviceType=camera,
        moduleId="cam",
        quantity=10,
        currentSR=0.1,
        currentTR=1,
        operationalState="active"
    )

    module_a = Module(moduleName="Module A", moduleId="A")
    module_b = Module(moduleName="Module B", moduleId="B")
    module_c = Module(moduleName="Module C", moduleId="C")
    module_cam = Module(moduleName="Cam Module", moduleId="cam")

    module_a.addModuleDevice(groupA, moduleDeviceId="A")
    module_b.addModuleDevice(groupB, moduleDeviceId="B")
    module_c.addModuleDevice(groupC, moduleDeviceId="C")
    module_cam.addModuleDevice(groupCam, moduleDeviceId="cam")

    shared_apA = ModuleDevice(
        deviceType=apA,
        moduleId="shared",
        quantity=1,
        currentSR=0,
        currentTR=0,
        operationalState="active"
    )
    shared_apB = ModuleDevice(
        deviceType=apB,
        moduleId="shared",
        quantity=1,
        currentSR=0,
        currentTR=0,
        operationalState="active"
    )

    shared_servA = ModuleDevice(
        deviceType=servA,
        moduleId="shared",
        quantity=3,
        currentSR=0,
        currentTR=0,
        operationalState="active"
    )

    shared_servB = ModuleDevice(
        deviceType=servB,
        moduleId="shared",
        quantity=1,
        currentSR=30,
        currentTR=300,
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
        wOS=1 / 3,
        wSR=1 / 3,
        wTR=1 / 3
    )

    system.addModule(module_a)
    system.addModule(module_b)
    system.addModule(module_c)
    system.addModule(module_cam)
    system.addSharedDevice(shared_apA, sharedDeviceId="shared_apA")
    system.addSharedDevice(shared_apB, sharedDeviceId="shared_apB")
    system.addSharedDevice(shared_servA, sharedDeviceId="shared_servA")
    system.addSharedDevice(shared_servB, sharedDeviceId="shared_servB")
    system.updateMetricBounds(3600)

    return system, {
        "module_a": module_a,
        "module_b": module_b,
        "module_c": module_c,
        "module_cam": module_cam,
        "groupA": groupA,
        "groupB": groupB,
        "groupC": groupC,
        "groupCam": groupCam,
        "shared_apA": shared_apA,
        "shared_apB": shared_apB,
        "shared_serverA": shared_servA,
        "shared_serverB": shared_servB,
        "device_types": {
            "A": sensorA,
            "B": sensorB,
            "C": sensorC,
            "D": camera,
            "apA": apA,
            "apB": apB,
            "serverA": servA,
            "serverB": servB,
        }
    }


def create_large_scale_system(sensor_count=1000):
    sensor_type = DeviceType(
        deviceName="Environmental Sensor",
        devId="ENV-SENSOR-001",
        category="dev",
        energyMin=0.02,
        energyMax=0.20,
        waterFab=0.0005,
        lifespanMin=2,
        lifespanMax=5,
        degradationCoef=2,
        weight=3.0,
        recyclability=0.6,
        provCapNet=0,
        data=64,
        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,
        kMem=0,
        kCpu=0,
        SRmin=10,
        SRmax=600,
        TRmin=10,
        TRmax=1800
    )

    ap_type = DeviceType(
        deviceName="IoT Access Point",
        devId="AP-IOT-001",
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
        moduleId="LARGE",
        quantity=sensor_count,
        currentSR=10,
        currentTR=10,
        operationalState="active"
    )

    large_module = Module(
        moduleName="Large Environmental Monitoring Module",
        moduleId="LARGE"
    )
    large_module.addModuleDevice(sensor_group, moduleDeviceId="environmental_sensors")

    shared_ap = ModuleDevice(deviceType=ap_type, moduleId="shared", quantity=1, currentSR=0, currentTR=0, operationalState="active")
    shared_server = ModuleDevice(deviceType=server_type, moduleId="shared", quantity=1, currentSR=0, currentTR=0, operationalState="active")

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
        initialUsedStorage=100_000_000,
        wOS=1 / 3,
        wSR=1 / 3,
        wTR=1 / 3
    )

    system.addModule(large_module)
    system.addSharedDevice(shared_ap, sharedDeviceId="shared_ap")
    system.addSharedDevice(shared_server, sharedDeviceId="shared_server")
    system.updateMetricBounds(3600)

    return system, {
        "large_module": large_module,
        "sensor_group": sensor_group,
        "shared_ap": shared_ap,
        "shared_server": shared_server,
        "device_types": {
            "sensor": sensor_type,
            "ap": ap_type,
            "server": server_type,
        }
    }


if __name__ == "__main__":
    system, refs = create_base_system()
    system.printSummary()
