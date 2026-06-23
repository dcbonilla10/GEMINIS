# validate_monotonicity_v2.py

from validation_setup_v2 import create_base_system


def main():
    print("=== MONOTONICITY VALIDATION V2 ===")

    system, refs = create_base_system()

    groupA = refs["groupA"]
    apA = refs["shared_apA"]
    servA = refs["shared_servA"]

    groupA.setControl(SR=groupA.deviceType.SRmin, TR=groupA.deviceType.TRmin, operationalState="active")
    fast_traffic = groupA.calculateTotalTraffic()
    fast_data = groupA.calculateTotalGeneratedData(3600)
    print("Traffic: ", fast_traffic)
    print("Data: ", fast_data)

    groupA.setControl(SR=groupA.deviceType.SRmax, TR=groupA.deviceType.TRmax, operationalState="active")
    slow_traffic = groupA.calculateTotalTraffic()
    slow_data = groupA.calculateTotalGeneratedData(3600)

    assert fast_traffic > slow_traffic
    assert fast_data > slow_data

    groupA.setControl(SR=10, TR=60, operationalState="active")
    energy_active = groupA.getTotalEnergy(system.wSR, system.wTR, system.wOS, 3600)

    groupA.setOperationalState("idle")
    energy_idle = groupA.getTotalEnergy(system.wSR, system.wTR, system.wOS, 3600)

    groupA.setOperationalState("sleep")
    energy_sleep = groupA.getTotalEnergy(system.wSR, system.wTR, system.wOS, 3600)

    groupA.setOperationalState("off")
    energy_off = groupA.getTotalEnergy(system.wSR, system.wTR, system.wOS, 3600)

    assert energy_active > energy_idle > energy_sleep > energy_off
    assert energy_off == 0
    assert groupA.calculateTotalTraffic() == 0
    assert groupA.calculateTotalGeneratedData(3600) == 0

    apA.setOperationalState("active")
    net_active = system.NetPC()
    apA.setOperationalState("idle")
    net_idle = system.NetPC()
    apA.setOperationalState("sleep")
    net_sleep = system.NetPC()
    apA.setOperationalState("off")
    net_off = system.NetPC()


    assert net_active == net_idle == net_sleep == net_off
    assert net_off != 0

    servA.setOperationalState("active")
    cpu_active = system.CpuPC()
    mem_active = system.MemPC()
    stor_active = system.StoPC()

    servA.setOperationalState("idle")
    cpu_idle = system.CpuPC()
    mem_idle = system.MemPC()
    stor_idle = system.StoPC()

    servA.setOperationalState("sleep")
    cpu_sleep = system.CpuPC()
    mem_sleep = system.MemPC()
    stor_sleep = system.StoPC()

    assert cpu_active >= cpu_idle >= cpu_sleep
    assert mem_active >= mem_idle >= mem_sleep
    assert stor_active >= stor_idle >= stor_sleep

    print("Fast/slow traffic:", fast_traffic, slow_traffic)
    print("Fast/slow data:", fast_data, slow_data)
    print("Energy active/idle/sleep/off:", energy_active, energy_idle, energy_sleep, energy_off)
    print("NetPC active/idle/sleep/off:", net_active, net_idle, net_sleep, net_off)
    print("CpuPC active/idle/sleep:", cpu_active, cpu_idle, cpu_sleep)
    print("MemPC active/idle/sleep:", mem_active, mem_idle, mem_sleep)
    print("StoPC active/idle/sleep:", stor_active, stor_idle, stor_sleep)
    print("=== MONOTONICITY VALIDATION PASSED ===")


if __name__ == "__main__":
    main()
