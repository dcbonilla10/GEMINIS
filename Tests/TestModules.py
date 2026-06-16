from Deployment.Device import *
from Deployment.Module_Old import *


def main():
    # =========================
    # 1. Crear dispositivos
    # =========================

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

        provCapNet=100_000_000,   # bytes/s or equivalent chosen unit
        data=0,

        provCapStor=0,
        provCapMem=512,
        provCapCpu=2,

        kMem=0.00001,
        kCpu=0.00002,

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

        provCapStor=1_000_000_000_000,  # bytes
        provCapMem=16_000_000_000,      # bytes usable
        provCapCpu=12.8,                # core GHz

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

    # =========================
    # 2. Crear módulo
    # =========================

    co2_module = Module(
        moduleName="CO2 Monitoring Module",
        moduleId="M-CO2"
    )

    co2_module.addDevice(co2_sensor, quantity=5)
    co2_module.addDevice(access_point, quantity=1)
    co2_module.addDevice(server, quantity=1)

    # =========================
    # 3. Parámetros de prueba
    # =========================

    wSR = 1 / 3
    wTR = 1 / 3
    wOS = 1 / 3

    deltaTime = 3600  # 1 hora en segundos

    # =========================
    # 4. Probar resumen
    # =========================

    print("=== MODULE SUMMARY ===")
    co2_module.printSummary()
    print()

    # =========================
    # 5. Probar energía
    # =========================

    print("=== MODULE ENERGY ===")
    print("Total module energy:")
    print(co2_module.calculateModuleEnergy(wSR, wTR, wOS))
    print()

    print("Module NEC contribution:")
    print(co2_module.calculateModuleNEC(wSR, wTR, wOS))
    print()

    print("Module CE contribution:")
    print(co2_module.calculateModuleCE(wSR, wTR, wOS))
    print()

    # =========================
    # 6. Probar agua fabricación
    # =========================

    print("=== FABRICATION WATER ===")
    print(co2_module.calculateModuleFabricationWater())
    print()

    # =========================
    # 7. Probar tráfico
    # =========================

    print("=== TRAFFIC ===")
    print("Module traffic:")
    print(co2_module.calculateModuleTraffic())
    print()

    # =========================
    # 8. Probar datos generados
    # =========================

    print("=== GENERATED DATA ===")
    print("Generated data in 1 hour:")
    print(co2_module.calculateModuleGeneratedData(deltaTime))
    print()

    # =========================
    # 9. Probar EDE
    # =========================

    print("=== EDE COMPONENTS ===")
    numerator = co2_module.calculateModuleEDEWeightNumerator()
    denominator = co2_module.calculateModuleEDEWeightDenominator()

    print("EDE numerator:", numerator)
    print("EDE denominator:", denominator)

    if denominator > 0:
        print("Module EDE:", numerator / denominator)
    print()

    # =========================
    # 10. Probar EW
    # =========================

    print("=== EW ===")
    print("Module EW:")
    print(co2_module.calculateModuleEW())
    print()

    # =========================
    # 11. Probar actualización de vida útil
    # =========================

    print("=== REMAINING LIFETIME UPDATE ===")
    print("CO2 sensor lifetime before:", co2_sensor.remainingLifetime)

    co2_module.updateModuleRemainingLifetime(deltaTime, wSR, wTR, wOS)

    print("CO2 sensor lifetime after:", co2_sensor.remainingLifetime)
    print()

    # =========================
    # 12. Probar capacidades provistas
    # =========================

    print("=== PROVIDED CAPACITIES ===")
    print("PC Net:", co2_module.calculateProvidedNetworkCapacity())
    print("PC Storage:", co2_module.calculateProvidedStorageCapacity())
    print("PC Memory:", co2_module.calculateProvidedMemoryCapacity())
    print("PC CPU:", co2_module.calculateProvidedCPUCapacity())
    print()

    # =========================
    # 13. Probar filtro por categoría
    # =========================

    print("=== DEVICES BY CATEGORY ===")
    dev_devices = co2_module.getDevicesByCategory("dev")
    net_devices = co2_module.getDevicesByCategory("net")
    sys_devices = co2_module.getDevicesByCategory("sys")

    print("Dev devices:", [device.deviceName for device in dev_devices])
    print("Net devices:", [device.deviceName for device in net_devices])
    print("Sys devices:", [device.deviceName for device in sys_devices])
    print()

    # =========================
    # 14. Probar removeDevice
    # =========================

    print("=== REMOVE DEVICE TEST ===")
    co2_module.removeDevice(access_point)
    co2_module.printSummary()


if __name__ == "__main__":
    main()