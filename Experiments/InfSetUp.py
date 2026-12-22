from Deployment.DeviceType import DeviceType
from Deployment.ModuleDevice import ModuleDevice
from Deployment.Module import Module
from Deployment.System import System

sensorA = DeviceType(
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
    # MEDIUM SENSOR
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
    # BIG SENSOR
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
    # camera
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
    data=100 * 1000,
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
    provCapNet=150000000, # 100 Mbps
    data=0,
    provCapStor=0,
    provCapMem=1000,  # bytes, usable processing
    provCapCpu=0.05,  # core·GHz abstraction
    kMem=60,  # bytes of memory pressure per byte/s processed
    kCpu=0.000000384,  # core·GHz per byte/s processed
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
    provCapNet=1000000000,  # 1Gbps
    data=0,
    provCapStor=0,
    provCapMem=256000,  # bytes
    provCapCpu=0.25,  # core·GHz
    kMem=60,
    kCpu=0.000000384,
    SRmin=0,
    SRmax=0,
    TRmin=0,
    TRmax=0
)

servA = DeviceType(
    # Small Server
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
    provCapMem=2_000_000,  # bytes, 2 GB usable memory abstraction
    provCapCpu=4.0,  # core·GHz abstraction
    kMem=60,  # memory pressure per byte/s processed
    kCpu=0.000000384,  # core·GHz per byte/s processed
    SRmin=0,
    SRmax=0,
    TRmin=0,
    TRmax=0
)


servB = DeviceType(
    #Big Server
    deviceName="ServB",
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
    provCapMem=8_000_000_000,  # bytes, 32 GB usable memory abstraction
    provCapCpu=32.0,  # core·GHz abstraction
    kMem=60,
    kCpu=0.000000384,
    SRmin=0,
    SRmax=0,
    TRmin=0,
    TRmax=0
)

moduleDevices = []
modules = []

def createModuleDevice(device, moduleId, quantity, SR, TR, operationalState, moduleDeviceId, trafficShare=1.0):
    moduleDevice = ModuleDevice(device, moduleId, quantity, SR, TR, operationalState, moduleDeviceId, trafficShare)
    moduleDevices.append(moduleDevice)

def createModule(moduleName, moduleId, dp, networkMode="shared"):
    module = Module(moduleName, moduleId, dp, networkMode)
    modules.append(module)


def createSystem(deltaTime, emissionFactor, coolingWaterFactor, mu, sigma, weights, initialUsedStorage, wOS, wSR, wTR):

    system = System(emissionFactor, coolingWaterFactor, mu, sigma, weights, initialUsedStorage, wOS, wSR, wTR)

    for module in modules:
        for moduleDevice in moduleDevices:
            if moduleDevice.moduleId == module.moduleId:
                module.addModuleDevice(moduleDevice)
        module.validateInfrastructure()
        system.addModule(module)

    for moduleDevice in moduleDevices:
        if moduleDevice.moduleId =="shared":
            system.addSharedDevice(moduleDevice, moduleDevice.moduleDeviceId)

    system.updateMetricBounds(deltaTime)

    return system

def resetInfrastructure():

    moduleDevices.clear()
    modules.clear()

