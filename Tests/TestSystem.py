from Deployment.Device import Device
from Deployment.Module import Module
from Deployment.System import System


def main():
    # ==========================================================
    # 1. Create devices
    # ==========================================================

    co2_sensor = Device(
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
        currentSR=10,

        TRmin=10,
        TRmax=1800,
        currentTR=60,

        operationalState="active"
    )

    temp_sensor = Device(
        deviceName="Temperature Sensor",
        devId="DHT22",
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

        provCapNet=100_000_000,   # bytes/s, chosen model unit
        data=0,

        provCapStor=0,
        provCapMem=512_000_000,   # usable memory if needed
        provCapCpu=2.0,

        kMem=0.00001,
        kCpu=0.00002,

        # Fixed-like values. If your Device class still forbids SRmin == SRmax,
        # use 10 and 11 instead.
        SRmin=10,
        SRmax=11,
        currentSR=10,

        TRmin=10,
        TRmax=11,
        currentTR=10,

        operationalState="active"
    )

    server = Device(
        deviceName="Server",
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

        provCapStor=1_000_000_000_000,   # bytes
        provCapMem=16_000_000_000,       # usable bytes
        provCapCpu=12.8,                 # core GHz

        kMem=0.00002,
        kCpu=0.00005,

        SRmin=10,
        SRmax=11,
        currentSR=10,

        TRmin=10,
        TRmax=11,
        currentTR=10,

        operationalState="active"
    )

    # ==========================================================
    # 2. Create modules
    # ==========================================================

    co2_module = Module(
        moduleName="CO2 Monitoring Module",
        moduleId="M-CO2"
    )

    co2_module.addDevice(co2_sensor, quantity=5)
    co2_module.addDevice(access_point, quantity=1)
    co2_module.addDevice(server, quantity=1)

    temp_module = Module(
        moduleName="Temperature Monitoring Module",
        moduleId="M-TEMP"
    )

    temp_module.addDevice(temp_sensor, quantity=10)
    temp_module.addDevice(access_point, quantity=1)
    temp_module.addDevice(server, quantity=1)

    # ==========================================================
    # 3. Create system
    # ==========================================================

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

    geminis_system = System(

        emissionFactor=0.182,
        coolingWaterFactor=0.5,

        mu=0.6,
        sigma=0.17,

        WCImin=0,
        WCImax=20,

        NECmin=0,
        NECmax=500,

        PUEmax=5,

        GHGmin=0,
        GHGmax=100,

        EWmin=0,
        EWmax=5000,

        weights=weights,

        initialUsedStorage=100_000_000  # 100 MB already used
    )

    geminis_system.addModule(co2_module)
    geminis_system.addModule(temp_module)

    # ==========================================================
    # 4. General parameters
    # ==========================================================

    wSR = 1 / 3
    wTR = 1 / 3
    wOS = 1 / 3

    deltaTime = 3600  # 1 hour in seconds

    # ==========================================================
    # 5. Print summary
    # ==========================================================

    print("=== SYSTEM SUMMARY ===")
    geminis_system.printSummary()
    print()

    # ==========================================================
    # 6. Test raw metrics
    # ==========================================================

    print("=== RAW METRICS ===")

    NEC = geminis_system.calculateNEC(wSR, wTR, wOS)
    CE = geminis_system.calculateCE(wSR, wTR, wOS)
    PUE = geminis_system.calculatePUE(wSR, wTR, wOS)
    GHG = geminis_system.calculateGHG(wSR, wTR, wOS)
    WCI = geminis_system.calculateWCI(wSR, wTR, wOS)
    EW = geminis_system.calculateEW()
    EDE = geminis_system.calculateEDE()

    print("NEC:", NEC)
    print("CE:", CE)
    print("PUE:", PUE)
    print("GHG:", GHG)
    print("WCI:", WCI)
    print("EW:", EW)
    print("EDE:", EDE)
    print()

    # ==========================================================
    # 7. Test ICU metrics
    # ==========================================================

    print("=== ICU METRICS ===")

    total_traffic = geminis_system.calculateTotalTraffic()
    pc_net = geminis_system.calculateProvidedNetworkCapacity()
    icu_net = geminis_system.calculateICUNet()

    pc_stor = geminis_system.calculateProvidedStorageCapacity()
    icu_stor = geminis_system.calculateICUStorage()

    mem_usage = geminis_system.calculateMemoryUsage()
    pc_mem = geminis_system.calculateProvidedMemoryCapacity()
    icu_mem = geminis_system.calculateICUMemory()

    cpu_usage = geminis_system.calculateCPUUsage()
    pc_cpu = geminis_system.calculateProvidedCPUCapacity()
    icu_cpu = geminis_system.calculateICUCPU()

    print("Total traffic:", total_traffic)
    print("PC net:", pc_net)
    print("ICU net:", icu_net)
    print()

    print("Used storage:", geminis_system.usedStorage)
    print("PC storage:", pc_stor)
    print("ICU storage:", icu_stor)
    print()

    print("Memory usage:", mem_usage)
    print("PC memory:", pc_mem)
    print("ICU memory:", icu_mem)
    print()

    print("CPU usage:", cpu_usage)
    print("PC CPU:", pc_cpu)
    print("ICU CPU:", icu_cpu)
    print()

    # ==========================================================
    # 8. Test normalized state and GSI
    # ==========================================================

    print("=== NORMALIZED STATE ===")

    state = geminis_system.calculateNormalizedState(wSR, wTR, wOS)

    for metric, value in state.items():
        print(metric, ":", value)

    print()

    print("=== GSI ===")
    gsi = geminis_system.calculateGSI(wSR, wTR, wOS)
    print("GSI:", gsi)
    print()

    # ==========================================================
    # 9. Test dynamic step
    # ==========================================================

    print("=== SYSTEM STEP TEST ===")

    print("Storage before step:", geminis_system.usedStorage)
    print("CO2 sensor lifetime before:", co2_sensor.remainingLifetime)
    print("Temp sensor lifetime before:", temp_sensor.remainingLifetime)

    new_state, new_gsi = geminis_system.step(deltaTime, wSR, wTR, wOS)

    print("Storage after 1 hour:", geminis_system.usedStorage)
    print("CO2 sensor lifetime after:", co2_sensor.remainingLifetime)
    print("Temp sensor lifetime after:", temp_sensor.remainingLifetime)
    print()

    print("New normalized state:")
    for metric, value in new_state.items():
        print(metric, ":", value)

    print("New GSI:", new_gsi)
    print()

    # ==========================================================
    # 10. Test removing module
    # ==========================================================

    print("=== REMOVE MODULE TEST ===")
    geminis_system.removeModule("M-TEMP")
    geminis_system.printSummary()

    print()
    print("GSI after removing temp module:")
    print(geminis_system.calculateGSI(wSR, wTR, wOS))


if __name__ == "__main__":
    main()