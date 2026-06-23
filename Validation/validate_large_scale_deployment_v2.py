# validate_large_scale_deployment_v2.py

import matplotlib.pyplot as plt
from validation_setup_v2 import create_large_scale_system


def set_large_phase(system, refs, phase):
    sensor_group = refs["sensor_group"]
    ap = refs["shared_ap"]
    server = refs["shared_server"]

    if phase == "active":
        sensor_group.setControl(
            SR=sensor_group.deviceType.SRmin,
            TR=sensor_group.deviceType.TRmin,
            operationalState="active"
        )
        ap.setOperationalState("active")
        server.setOperationalState("active")

    elif phase == "idle":
        sr = (sensor_group.deviceType.SRmin + sensor_group.deviceType.SRmax) / 2
        tr = (sensor_group.deviceType.TRmin + sensor_group.deviceType.TRmax) / 2
        if tr < sr:
            tr = sr

        sensor_group.setControl(
            SR=sr,
            TR=tr,
            operationalState="idle"
        )
        ap.setOperationalState("idle")
        server.setOperationalState("idle")

    elif phase == "sleep":
        sensor_group.setControl(
            SR=sensor_group.deviceType.SRmax,
            TR=sensor_group.deviceType.TRmax,
            operationalState="sleep"
        )
        ap.setOperationalState("sleep")
        server.setOperationalState("idle")

    else:
        raise ValueError("Invalid phase")


def main():
    print("=== LARGE SCALE DEPLOYMENT VALIDATION V2 ===")

    system, refs = create_large_scale_system(sensor_count=1000)

    phases = ["active", "idle", "sleep"]
    results = {}

    for phase in phases:
        set_large_phase(system, refs, phase)

        raw = system.calculateRawState()
        state = system.calculateNormalizedState()
        gsi = system.calculateGSI(state)

        results[phase] = {
            "raw": raw,
            "state": state,
            "gsi": gsi,
            "NetPC": system.NetPC(),
            "MemPC": system.MemPC(),
            "CpuPC": system.CpuPC(),
            "StoPC": system.StoPC(),
        }

        print(f"\n=== {phase.upper()} ===")
        print("Traffic:", raw["traffic_avg"])
        print("NetPC:", results[phase]["NetPC"])
        print("MemPC:", results[phase]["MemPC"])
        print("CpuPC:", results[phase]["CpuPC"])
        print("ICU_net:", raw["ICU_net"])
        print("ICU_mem:", raw["ICU_mem"])
        print("ICU_cpu:", raw["ICU_cpu"])
        print("GSI:", gsi)

    assert results["active"]["raw"]["traffic_avg"] > results["idle"]["raw"]["traffic_avg"] > results["sleep"]["raw"]["traffic_avg"]
    assert results["active"]["raw"]["NEC"] > results["idle"]["raw"]["NEC"] > results["sleep"]["raw"]["NEC"]
    assert results["active"]["NetPC"] >= results["idle"]["NetPC"] >= results["sleep"]["NetPC"]
    assert results["active"]["MemPC"] >= results["idle"]["MemPC"]
    assert results["active"]["CpuPC"] >= results["idle"]["CpuPC"]

    x = phases
    icu_net = [results[p]["raw"]["ICU_net"] for p in phases]
    icu_mem = [results[p]["raw"]["ICU_mem"] for p in phases]
    icu_cpu = [results[p]["raw"]["ICU_cpu"] for p in phases]

    plt.figure(figsize=(10, 5))
    plt.plot(x, icu_net, marker="o", label="ICU_net")
    plt.plot(x, icu_mem, marker="o", label="ICU_mem")
    plt.plot(x, icu_cpu, marker="o", label="ICU_cpu")
    plt.xlabel("Phase")
    plt.ylabel("Raw ICU")
    plt.title("Resource loads in 1000-sensor scenario")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.show()

    print("\n=== LARGE SCALE DEPLOYMENT VALIDATION PASSED ===")


if __name__ == "__main__":
    main()
