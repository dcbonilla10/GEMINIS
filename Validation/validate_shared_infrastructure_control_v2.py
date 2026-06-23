# validate_shared_infrastructure_control_v2.py

import matplotlib.pyplot as plt
from validation_setup_v2 import create_base_system


def set_all_dev_controls(system, sr_mode, tr_mode, operational_state):
    for module in system.modules.values():
        for module_device in module.getDevModuleDevices():
            sr = {
                "min": module_device.deviceType.SRmin,
                "mid": (module_device.deviceType.SRmin + module_device.deviceType.SRmax) / 2,
                "max": module_device.deviceType.SRmax,
            }[sr_mode]

            tr = {
                "min": module_device.deviceType.TRmin,
                "mid": (module_device.deviceType.TRmin + module_device.deviceType.TRmax) / 2,
                "max": module_device.deviceType.TRmax,
            }[tr_mode]

            if tr < sr:
                tr = sr

            module_device.setControl(SR=sr, TR=tr, operationalState=operational_state)


def set_shared_states(system, net_state, sys_state):
    for shared_device in system.sharedDevices.values():
        if shared_device.deviceType.category == "net":
            shared_device.setOperationalState(net_state)
        elif shared_device.deviceType.category == "sys":
            shared_device.setOperationalState(sys_state)


def apply_phase(system, hour):
    if hour < 200:
        set_all_dev_controls(system, "min", "min", "active")
        set_shared_states(system, "active", "active")
        return "active"
    elif hour < 400:
        set_all_dev_controls(system, "mid", "mid", "idle")
        set_shared_states(system, "idle", "idle")
        return "idle"
    else:
        set_all_dev_controls(system, "max", "max", "sleep")
        set_shared_states(system, "sleep", "idle")
        return "sleep"


def main():
    print("=== SHARED INFRASTRUCTURE CONTROL VALIDATION V2 ===")

    system, _ = create_base_system()

    delta_time = 3600
    simulation_hours = 600

    hours = []
    gsi_values = []
    nec_values = []
    ce_values = []
    net_pc_values = []
    mem_pc_values = []
    cpu_pc_values = []
    sto_pc_values = []
    icu_net_values = []
    icu_mem_values = []
    icu_cpu_values = []

    for hour in range(simulation_hours + 1):
        apply_phase(system, hour)
        raw = system.calculateRawState(3600)
        state = system.calculateNormalizedState(3600)
        gsi = system.calculateGSI(state)

        hours.append(hour)
        gsi_values.append(gsi)
        nec_values.append(raw["NEC"])
        ce_values.append(raw["CE"])
        net_pc_values.append(system.NetPC())
        mem_pc_values.append(system.MemPC())
        cpu_pc_values.append(system.CpuPC())
        sto_pc_values.append(system.StoPC())
        icu_net_values.append(raw["ICU_net"])
        icu_mem_values.append(raw["ICU_mem"])
        icu_cpu_values.append(raw["ICU_cpu"])

        try:
            system.step(delta_time)
        except ValueError as error:
            print(f"Simulation stopped at hour {hour}: {error}")
            break

 #   assert net_pc_values[0] >= net_pc_values[20] >= net_pc_values[35]
 #   assert cpu_pc_values[0] >= cpu_pc_values[20]
 #   assert mem_pc_values[0] >= mem_pc_values[20]
 #   assert ce_values[0] > ce_values[20]
 #   assert nec_values[0] > nec_values[20] > nec_values[35]

    plt.figure(figsize=(12, 5))
    plt.plot(hours, gsi_values, label="GSI")
    plt.axvline(200, linestyle="--", label="Active → Idle")
    plt.axvline(400, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title("GSI response to shared infrastructure control")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, nec_values, label="NEC")
    plt.plot(hours, ce_values, label="CE")
    plt.axvline(200, linestyle="--", label="Active → Idle")
    plt.axvline(400, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("Power")
    plt.title("Energy response to shared infrastructure control")
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, net_pc_values, label="NetPC")
    plt.plot(hours, mem_pc_values, label="MemPC")
    plt.plot(hours, sto_pc_values, label="StoPC")
    plt.axvline(200, linestyle="--", label="Active → Idle")
    plt.axvline(400, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("Capacity")
    plt.title("Effective capacity response to OS changes")
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, cpu_pc_values, label="CpuPC")
    plt.axvline(200, linestyle="--", label="Active → Idle")
    plt.axvline(400, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("CPU capacity")
    plt.title("CPU effective capacity response to OS changes")
    plt.grid(True)
    plt.legend()
    plt.show()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, icu_net_values, label="ICU_net")
    plt.plot(hours, icu_mem_values, label="ICU_mem")
    plt.plot(hours, icu_cpu_values, label="ICU_cpu")
    plt.axvline(200, linestyle="--", label="Active → Idle")
    plt.axvline(400, linestyle="--", label="Idle → Sleep")
    plt.xlabel("Time (hours)")
    plt.ylabel("ICU raw")
    plt.title("ICU response to shared infrastructure control")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.show()

   # print("NetPC active/idle/sleep:", net_pc_values[0], net_pc_values[250], net_pc_values[450])
   # print("MemPC active/idle/sleep:", mem_pc_values[0], mem_pc_values[250], mem_pc_values[450])
   # print("CpuPC active/idle/sleep:", cpu_pc_values[0], cpu_pc_values[250], cpu_pc_values[450])
   # print("StoPC active/idle/sleep:", sto_pc_values[0], sto_pc_values[250], sto_pc_values[450])
   # print("=== SHARED INFRASTRUCTURE CONTROL VALIDATION PASSED ===")


if __name__ == "__main__":
    main()
