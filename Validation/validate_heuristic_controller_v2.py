# validate_heuristic_controller_v2.py

import matplotlib.pyplot as plt
from validation_setup_v2 import *


def apply_heuristic_policy(system, refs, hour_of_day):
    sensor_group = refs["sensor_group"]
    ap = refs["shared_ap"]
    server = refs["shared_server"]

    if 0 <= hour_of_day < 8:
        sensor_group.setControl(
            SR=sensor_group.deviceType.SRmax,
            TR=sensor_group.deviceType.TRmax,
            operationalState="sleep"
        )
        ap.setOperationalState("sleep")
        server.setOperationalState("idle")
        return "sleep"

    elif 8 <= hour_of_day < 18:
        sensor_group.setControl(
            SR=sensor_group.deviceType.SRmin,
            TR=sensor_group.deviceType.TRmin,
            operationalState="active"
        )
        ap.setOperationalState("active")
        server.setOperationalState("active")
        return "active"

    elif 18 <= hour_of_day < 22:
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
        return "idle"

    elif 22 <= hour_of_day < 24:
        sensor_group.setControl(
            SR=sensor_group.deviceType.SRmax,
            TR=sensor_group.deviceType.TRmax,
            operationalState="sleep"
        )
        ap.setOperationalState("sleep")
        server.setOperationalState("idle")
        return "sleep"

    raise ValueError("hour_of_day must be between 0 and 23")


def main():
    print("=== HEURISTIC CONTROLLER VALIDATION V2 ===")

    system, refs = create_base_system()

    delta_time = 3600
    simulation_days = 14
    simulation_hours = simulation_days * 24

    hours = []
    phases = []
    gsi_values = []
    nec_values = []
    ce_values = []
    traffic_values = []
    storage_values = []
    icu_net_values = []
    icu_mem_values = []
    icu_cpu_values = []

    for hour in range(simulation_hours + 1):
        hour_of_day = hour % 24
        phase = apply_heuristic_policy(system, refs, hour_of_day)

        raw = system.calculateRawState(3600)
        state = system.calculateNormalizedState(3600)
        gsi = system.calculateGSI(state)

        hours.append(hour)
        phases.append(phase)
        gsi_values.append(gsi)
        nec_values.append(raw["NEC"])
        ce_values.append(raw["CE"])
        traffic_values.append(raw["traffic_avg"])
        storage_values.append(system.usedStorage)
        icu_net_values.append(raw["ICU_net"])
        icu_mem_values.append(raw["ICU_mem"])
        icu_cpu_values.append(raw["ICU_cpu"])

        try:
            system.step(delta_time)
        except ValueError as error:
            print(f"Simulation stopped at hour {hour}: {error}")
            break

    assert len(hours) > 24
    assert max(traffic_values) > min(traffic_values)
    assert max(nec_values) > min(nec_values)
    assert storage_values[-1] > storage_values[0]

    plt.figure(figsize=(12, 5))
    plt.plot(hours, gsi_values, label="GSI")
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title(f"GSI under heuristic controller over {simulation_days} days")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, nec_values, label="NEC")
    plt.plot(hours, ce_values, label="CE")
    plt.plot(hours, traffic_values, label="Traffic")
    plt.xlabel("Time (hours)")
    plt.ylabel("Raw value")
    plt.title("Energy and traffic under heuristic controller")
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, icu_net_values, label="ICU_net")
    plt.plot(hours, icu_mem_values, label="ICU_mem")
    plt.plot(hours, icu_cpu_values, label="ICU_cpu")
    plt.xlabel("Time (hours)")
    plt.ylabel("Raw ICU")
    plt.title("Resource utilization under heuristic controller")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, storage_values, label="Used storage")
    plt.xlabel("Time (hours)")
    plt.ylabel("Storage (bytes)")
    plt.title("Storage under heuristic controller")
    plt.grid(True)
    plt.legend()
    plt.show()

    phase_numeric = []
    for phase in phases:
        if phase == "sleep":
            phase_numeric.append(0)
        elif phase == "idle":
            phase_numeric.append(1)
        elif phase == "active":
            phase_numeric.append(2)
        else:
            phase_numeric.append(-1)

    plt.figure(figsize=(12, 3))
    plt.step(hours, phase_numeric, where="post")
    plt.xlabel("Time (hours)")
    plt.ylabel("Control phase")
    plt.title("Heuristic control policy")
    plt.yticks([0, 1, 2], ["sleep", "idle", "active"])
    plt.grid(True)
    plt.show()

    print("Final hour:", hours[-1])
    print("Final GSI:", gsi_values[-1])
    print("Average GSI:", sum(gsi_values) / len(gsi_values))
    print("Minimum GSI:", min(gsi_values))
    print("Maximum GSI:", max(gsi_values))
    print("Final storage:", storage_values[-1])
    print("=== HEURISTIC CONTROLLER VALIDATION PASSED ===")


if __name__ == "__main__":
    main()
