from Deployment.Device import Device
from Deployment.Module_Old import Module
from Deployment.System import System
import matplotlib.pyplot as plt



def main():
    # ==========================================================
    # 1. Create devices
    # ==========================================================

    sensorA = Device(
        deviceName="Sensor A",
        devId="A",
        category="dev",

        energyMin=0.05,
        energyMax=0.50,

        waterFab=0.001,

        lifespanMin=5,
        lifespanMax=15,
        degradationCoef=2,

        weight=3.4,
        recyclability=0.35,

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

        TRmin=2,
        TRmax=1800,
        currentTR=60,

        operationalState="active"
    )

    sensorB = Device(
        deviceName="Sensor B",
        devId="B",
        category="dev",

        energyMin=0.01,
        energyMax=0.10,

        waterFab=0.0005,

        lifespanMin=2,
        lifespanMax=6,
        degradationCoef=2,

        weight=2.5,
        recyclability=0.4,

        provCapNet=0,
        data=16,

        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,

        kMem=0,
        kCpu=0,

        SRmin=1,
        SRmax=900,
        currentSR=60,

        TRmin=1,
        TRmax=1800,
        currentTR=120,

        operationalState="active"
    )

    access_point = Device(
        deviceName="Access Point",
        devId="AP1",
        category="net",

        energyMin=5,
        energyMax=30,

        waterFab=0.05,

        lifespanMin=4,
        lifespanMax=10,
        degradationCoef=2,

        weight=1450,
        recyclability=0.35,

        provCapNet=1_000,  # bytes/s, chosen model unit
        data=0,

        provCapStor=0,
        provCapMem=512_000,  # usable memory if needed
        provCapCpu=2.0,

        kMem=0.40,
        kCpu=0.01,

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
        devId="SERVER1",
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

        provCapStor=1_000_000_000,  # bytes
        provCapMem=1000,  # usable bytes
        provCapCpu=12.8,  # core GHz

        kMem=0.4,
        kCpu=0.01,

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

    moduleA = Module(
        moduleName="Module A",
        moduleId="MA"
    )

    moduleA.addDevice(sensorA, quantity=150)

    moduleB = Module(
        moduleName="Module B",
        moduleId="MB"
    )

    moduleB.addDevice(sensorB, quantity=300)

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

        weights=weights,

        initialUsedStorage=100_000_000  # 100 MB already used
    )

    geminis_system.addModule(moduleA)
    geminis_system.addModule(moduleB)
    geminis_system.addSharedDevice(access_point,quantity=1)
    geminis_system.addSharedDevice(server,quantity=1)
    geminis_system.updateMetricBounds()


    # ==========================================================
    # 4. General parameters
    # ==========================================================

    wSR = 1/3
    wTR = 1/3
    wOS = 1/3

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
    print("sensorA lifetime before:", sensorA.remainingLifetime)
    #print("sensorB lifetime before:", sensorB.remainingLifetime)

    new_state, new_gsi = geminis_system.step(deltaTime, wSR, wTR, wOS)

    print("Storage after step:", geminis_system.usedStorage)
    print("sensorA lifetime after:", sensorA.remainingLifetime)
    #print("sensorB lifetime after:", sensorB.remainingLifetime)
    print()

    print("New normalized state:")
    for metric, value in new_state.items():
        print(metric, ":", value)

    print("New GSI:", new_gsi)
    print()

    print("===hours simulation===")

    hours = []
    gsi_values = []

    wci_values = []
    nec_values = []
    pue_values = []
    ghg_values = []
    ew_values = []
    ede_values = []
    icu_cpu_values = []
    icu_mem_values = []
    icu_stor_values = []
    icu_net_values = []

    for i in range(250):
        new_state, new_gsi = geminis_system.step(deltaTime, wSR, wTR, wOS)

        hours.append(i + 1)
        gsi_values.append(new_gsi)

        wci_values.append(new_state["WCI"])
        nec_values.append(new_state["NEC"])
        pue_values.append(new_state["PUE"])
        ghg_values.append(new_state["GHG"])
        ew_values.append(new_state["EW"])
        ede_values.append(new_state["EDE"])
        icu_cpu_values.append(new_state["ICU_cpu"])
        icu_mem_values.append(new_state["ICU_mem"])
        icu_stor_values.append(new_state["ICU_stor"])
        icu_net_values.append(new_state["ICU_net"])

    plt.figure(figsize=(10, 5))
    plt.plot(hours, gsi_values, label="GSI")
    plt.plot(hours, icu_stor_values, label="ICU_stor'")
    plt.plot(hours, ew_values, label="EW'")
    plt.xlabel("Time (hours)")
    plt.ylabel("Normalized value")
    plt.title("GSI components over time")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True)
    plt.show()

if __name__ == "__main__":
    main()