# validate_1000_sensors_resource_loads.py

import matplotlib.pyplot as plt

from Deployment.Device import Device
from Deployment.Module_Old import Module
from Deployment.System import System


def create_1000_sensor_system():
    """
    Creates a GEMINIS scenario with:
    - 1000 dev sensors
    - 1 shared AP
    - 1 shared edge server

    The resource capacities are provisioned for the IoT workload,
    not equal to the full physical capacity of the infrastructure.
    """

    # ==========================================================
    # DEV device: sensor type
    # ==========================================================

    sensor = Device(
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
        data=64,  # bytes per sensed sample

        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,

        kMem=0,
        kCpu=0,

        SRmin=10,       # active: sample every 10 seconds
        SRmax=600,      # sleep: sample every 10 minutes
        currentSR=10,

        TRmin=10,
        TRmax=1800,
        currentTR=10,

        operationalState="active"
    )

    # ==========================================================
    # NET shared device: AP
    # ==========================================================
    # PC_net is deliberately provisioned for the IoT workload.
    # If TT_active ≈ 6400 bytes/s, PC_net = 12000 bytes/s gives ICU_net ≈ 0.53.

    access_point = Device(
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

        provCapNet=12_000,  # bytes/s provisioned for IoT traffic
        data=0,

        provCapStor=0,
        provCapMem=0,
        provCapCpu=0,

        # For now, memory and CPU usage are mainly attributed to sys.
        # Keep AP coefficients low or zero to isolate server processing.
        kMem=0,
        kCpu=0,

        SRmin=10,
        SRmax=11,
        currentSR=10,

        TRmin=10,
        TRmax=11,
        currentTR=10,

        operationalState="active"
    )

    # ==========================================================
    # SYS shared device: edge server
    # ==========================================================
    # PC_mem and PC_cpu are provisioned for the IoT service, not full server capacity.
    #
    # Expected active traffic:
    #   1000 sensors * 64 bytes / 10 s = 6400 bytes/s
    #
    # Memory:
    #   UC_mem = TT * kMem = 6400 * 4 = 25600 bytes
    #   PC_mem = 50000 bytes
    #   ICU_mem ≈ 0.512
    #
    # CPU:
    #   UC_cpu = TT * kCpu = 6400 * 0.0000078 ≈ 0.04992
    #   PC_cpu = 0.1
    #   ICU_cpu ≈ 0.499

    edge_server = Device(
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

        provCapStor=2_000_000_000,  # 2 GB provisioned storage
        provCapMem=50_000,          # 50 KB memory provisioned for IoT workload
        provCapCpu=0.1,             # 0.1 core·GHz provisioned CPU

        kMem=4,                     # bytes memory per bytes/s traffic
        kCpu=0.0000078,             # core·GHz per bytes/s traffic

        SRmin=10,
        SRmax=11,
        currentSR=10,

        TRmin=10,
        TRmax=11,
        currentTR=10,

        operationalState="active"
    )

    # ==========================================================
    # Module with 1000 sensors
    # ==========================================================

    environmental_module = Module(
        moduleName="Large Environmental Monitoring Module",
        moduleId="M-ENV-1000"
    )

    environmental_module.addDevice(sensor, quantity=1000)

    # ==========================================================
    # System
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

    system = System(
        emissionFactor=0.182,
        coolingWaterFactor=0.0005,
        mu=0.6,
        sigma=0.17,
        weights=weights,
        initialUsedStorage=100_000_000
    )

    system.addModule(environmental_module)
    system.addSharedDevice(access_point, quantity=1)
    system.addSharedDevice(edge_server, quantity=1)

    system.updateMetricBounds()

    return system


def set_dev_devices_operation(system, sr_mode, tr_mode, operational_state):
    for module in system.modules.values():
        for device in module.devices.keys():

            if device.category != "dev":
                continue

            if sr_mode == "min":
                device.currentSR = device.SRmin
            elif sr_mode == "mid":
                device.currentSR = (device.SRmin + device.SRmax) / 2
            elif sr_mode == "max":
                device.currentSR = device.SRmax
            else:
                raise ValueError("Invalid sr_mode")

            if tr_mode == "min":
                device.currentTR = device.TRmin
            elif tr_mode == "mid":
                device.currentTR = (device.TRmin + device.TRmax) / 2
            elif tr_mode == "max":
                device.currentTR = device.TRmax
            else:
                raise ValueError("Invalid tr_mode")

            if device.currentTR < device.currentSR:
                device.currentTR = device.currentSR

            device.operationalState = operational_state


def set_shared_devices_operation(system, net_state, sys_state):
    for device in system.sharedDevices.keys():
        if device.category == "net":
            device.operationalState = net_state
        elif device.category == "sys":
            device.operationalState = sys_state


def apply_policy(system, hour):
    """
    Three-phase validation:
    0–24 h: active
    24–48 h: idle
    48–72 h: sleep

    This lets us validate changes in NET, MEM and CPU load.
    """

    if 0 <= hour < 24:
        set_dev_devices_operation(
            system,
            sr_mode="min",
            tr_mode="min",
            operational_state="active"
        )
        set_shared_devices_operation(
            system,
            net_state="active",
            sys_state="active"
        )
        return "active"

    elif 24 <= hour < 48:
        set_dev_devices_operation(
            system,
            sr_mode="mid",
            tr_mode="mid",
            operational_state="idle"
        )
        set_shared_devices_operation(
            system,
            net_state="idle",
            sys_state="idle"
        )
        return "idle"

    else:
        set_dev_devices_operation(
            system,
            sr_mode="max",
            tr_mode="max",
            operational_state="sleep"
        )
        set_shared_devices_operation(
            system,
            net_state="sleep",
            sys_state="idle"
        )
        return "sleep"


def collect_resource_metrics(system, wSR, wTR, wOS):
    state = system.calculateNormalizedState(wSR, wTR, wOS)

    TT = system.calculateTotalTraffic()

    UCnet = TT
    PCnet = system.calculateProvidedNetworkCapacity()
    ICUnet = system.calculateICUNet()

    UCmem = system.calculateMemoryUsage()
    PCmem = system.calculateProvidedMemoryCapacity()
    ICUmem = system.calculateICUMemory()

    UCcpu = system.calculateCPUUsage()
    PCcpu = system.calculateProvidedCPUCapacity()
    ICUcpu = system.calculateICUCPU()

    return {
        "GSI": system.calculateGSI(wSR, wTR, wOS),

        "TT": TT,

        "UCnet": UCnet,
        "PCnet": PCnet,
        "ICUnet": ICUnet,
        "ICUnet_norm": state["ICU_net"],

        "UCmem": UCmem,
        "PCmem": PCmem,
        "ICUmem": ICUmem,
        "ICUmem_norm": state["ICU_mem"],

        "UCcpu": UCcpu,
        "PCcpu": PCcpu,
        "ICUcpu": ICUcpu,
        "ICUcpu_norm": state["ICU_cpu"],

        "usedStorage": system.usedStorage,
        "availableStorage": system.calculateACStorage()
    }


def main():
    system = create_1000_sensor_system()

    wSR = 1 / 3
    wTR = 1 / 3
    wOS = 1 / 3

    deltaTime = 3600
    simulation_hours = 72

    hours = []
    phases = []

    gsi_values = []

    traffic_values = []

    icu_net_values = []
    icu_mem_values = []
    icu_cpu_values = []

    icu_net_norm_values = []
    icu_mem_norm_values = []
    icu_cpu_norm_values = []

    uc_net_values = []
    uc_mem_values = []
    uc_cpu_values = []

    pc_net_values = []
    pc_mem_values = []
    pc_cpu_values = []

    used_storage_values = []
    available_storage_values = []

    for hour in range(simulation_hours + 1):
        phase = apply_policy(system, hour)

        metrics = collect_resource_metrics(system, wSR, wTR, wOS)

        hours.append(hour)
        phases.append(phase)

        gsi_values.append(metrics["GSI"])

        traffic_values.append(metrics["TT"])

        icu_net_values.append(metrics["ICUnet"])
        icu_mem_values.append(metrics["ICUmem"])
        icu_cpu_values.append(metrics["ICUcpu"])

        icu_net_norm_values.append(metrics["ICUnet_norm"])
        icu_mem_norm_values.append(metrics["ICUmem_norm"])
        icu_cpu_norm_values.append(metrics["ICUcpu_norm"])

        uc_net_values.append(metrics["UCnet"])
        uc_mem_values.append(metrics["UCmem"])
        uc_cpu_values.append(metrics["UCcpu"])

        pc_net_values.append(metrics["PCnet"])
        pc_mem_values.append(metrics["PCmem"])
        pc_cpu_values.append(metrics["PCcpu"])

        used_storage_values.append(metrics["usedStorage"])
        available_storage_values.append(metrics["availableStorage"])

        try:
            system.step(deltaTime, wSR, wTR, wOS)
        except ValueError as error:
            print(f"Simulation stopped at hour {hour}: {error}")
            break

    # ==========================================================
    # Print key values at phase changes
    # ==========================================================

    print("=== 1000 SENSOR RESOURCE LOAD VALIDATION ===")
    print()

    for h in [0, 24, 48, 72]:
        if h < len(hours):
            print(f"Hour {h} | Phase: {phases[h]}")
            print("Traffic TT:", traffic_values[h], "bytes/s")
            print("ICU_net:", icu_net_values[h])
            print("ICU_mem:", icu_mem_values[h])
            print("ICU_cpu:", icu_cpu_values[h])
            print("ICU_net':", icu_net_norm_values[h])
            print("ICU_mem':", icu_mem_norm_values[h])
            print("ICU_cpu':", icu_cpu_norm_values[h])
            print("GSI:", gsi_values[h])
            print()

    # ==========================================================
    # Plot 1: raw ICU
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, icu_net_values, label="ICU_net")
    plt.plot(hours, icu_mem_values, label="ICU_mem")
    plt.plot(hours, icu_cpu_values, label="ICU_cpu")
    plt.axvline(24, linestyle="--", label="Active → Idle")
    plt.axvline(48, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("ICU raw value")
    plt.title("Raw ICU loads with 1000 sensors")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 2: normalized ICU
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, icu_net_norm_values, label="ICU_net'")
    plt.plot(hours, icu_mem_norm_values, label="ICU_mem'")
    plt.plot(hours, icu_cpu_norm_values, label="ICU_cpu'")
    plt.axvline(24, linestyle="--", label="Active → Idle")
    plt.axvline(48, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("Normalized ICU value")
    plt.title("Normalized ICU response with 1000 sensors")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 3: traffic
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, traffic_values, label="Total traffic")
    plt.axvline(24, linestyle="--", label="Active → Idle")
    plt.axvline(48, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("Traffic (bytes/s)")
    plt.title("Total traffic generated by 1000 sensors")
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 4: UC vs PC
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, uc_net_values, label="UC_net")
    plt.plot(hours, pc_net_values, label="PC_net")
    plt.plot(hours, uc_mem_values, label="UC_mem")
    plt.plot(hours, pc_mem_values, label="PC_mem")
    plt.axvline(24, linestyle="--", label="Active → Idle")
    plt.axvline(48, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("NET/MEM units")
    plt.title("UC vs PC for NET and MEM")
    plt.legend()
    plt.grid(True)
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, uc_cpu_values, label="UC_cpu")
    plt.plot(hours, pc_cpu_values, label="PC_cpu")
    plt.axvline(24, linestyle="--", label="Active → Idle")
    plt.axvline(48, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("CPU units")
    plt.title("UC vs PC for CPU")
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Plot 5: GSI
    # ==========================================================

    plt.figure(figsize=(12, 5))
    plt.plot(hours, gsi_values, label="GSI")
    plt.axvline(24, linestyle="--", label="Active → Idle")
    plt.axvline(48, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title("GSI response in 1000-sensor resource load scenario")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True)
    plt.show()

    # ==========================================================
    # Final summary
    # ==========================================================

    print("=== FINAL SUMMARY ===")
    print("Final hour:", hours[-1])
    print("Final GSI:", gsi_values[-1])
    print("Final traffic:", traffic_values[-1], "bytes/s")
    print("Final ICU_net:", icu_net_values[-1])
    print("Final ICU_mem:", icu_mem_values[-1])
    print("Final ICU_cpu:", icu_cpu_values[-1])
    print("Final used storage:", used_storage_values[-1])
    print("Final available storage:", available_storage_values[-1])


if __name__ == "__main__":
    main()