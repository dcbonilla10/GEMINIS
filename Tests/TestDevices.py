from Deployment.Device import *

def main():
    sensor = Device(
        deviceName="Sensor",
        devId="1",
        category="dev",

        energyMin=0.05,
        energyMax=0.50,

        waterFab=0.001,

        lifespanMin=2,
        lifespanMax=5,
        degradationCoef=2,

        weight=3.4,
        recyclability=0.3,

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
        TRmax=3600,
        currentTR=60,

        operationalState="active"
    )

    # 2. Pesos para intensidad operacional
    wSR = 1/3
    wTR = 1/3
    wOS = 1/3

    print("=== DEVICE CREATED ===")
    print("Name:", sensor.deviceName)
    print("ID:", sensor.devId)
    print("Category:", sensor.category)
    print("Operational state:", sensor.operationalState)
    print()

    # 3. Probar calculateZ
    z = sensor.calculateZ(wSR, wTR, wOS)
    print("=== OPERATIONAL INTENSITY ===")
    print("z =", z)
    print()

    # 4. Probar calculateEnergy
    energy = sensor.calculateEnergy(wSR, wTR, wOS)
    print("=== ENERGY ===")
    print("Current energy =", energy)
    print()

    # 5. Probar calculatePayload
    payload = sensor.calculatePayload()
    print("=== PAYLOAD ===")
    print("Payload =", payload, "bytes per transmission")
    print()

    # 6. Probar calculateTraffic
    traffic = sensor.calculateTraffic()
    print("=== TRAFFIC ===")
    print("Traffic =", traffic, "bytes/second")
    print()

    # 7. Probar calculateGeneratedData
    deltaTime = 3600  # una hora en segundos
    generated_data = sensor.calculateGeneratedData(deltaTime)
    print("=== GENERATED DATA ===")
    print("Generated data in 1 hour =", generated_data, "bytes")
    print()

    # 8. Probar updateRemainingLifetime
    print("=== REMAINING LIFETIME ===")
    print("Before update:", sensor.remainingLifetime, "years")

    updated_lifetime = sensor.updateRemainingLifetime(
        deltaTime=deltaTime,
        wSR=wSR,
        wTR=wTR,
        wOS=wOS
    )

    print("After 1 hour:", updated_lifetime, "years")
    print()

    # 9. Probar comportamiento en off
    print("=== OFF STATE TEST ===")
    sensor.turnOff()

    print("Operational state:", sensor.operationalState)
    print("Traffic when off:", sensor.calculateTraffic())
    print("Generated data when off:", sensor.calculateGeneratedData(deltaTime))

    z_off = sensor.calculateZ(wSR, wTR, wOS)
    energy_off = sensor.calculateEnergy(wSR, wTR, wOS)

    print("z when off:", z_off)
    print("Energy when off:", energy_off)
    print()

    # 10. Probar error esperado: TR < SR
    print("=== INVALID DEVICE TEST ===")
    try:
        invalid_sensor = Device(
            deviceName="Invalid Sensor",
            devId="INVALID-001",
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
            currentSR=60,

            TRmin=2,
            TRmax=1800,
            currentTR=10,   # inválido porque TR < SR

            operationalState="active"
        )

    except ValueError as error:
        print("Expected error captured:", error)


if __name__ == "__main__":
    main()