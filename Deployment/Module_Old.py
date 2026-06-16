class Module:
    def __init__(self, moduleName, moduleId):
        if not moduleName:
            raise ValueError("Module name cannot be empty")

        if not moduleId:
            raise ValueError("Module ID cannot be empty")

        self.moduleName = moduleName
        self.moduleId = moduleId
        self.devices = {}

    def addDevice(self, moduleDevice, quantity, SR, TR, OS):
        if quantity <= 0:
            raise ValueError("Device quantity must be positive")

        if moduleDevice in self.devices:
            self.devices[moduleDevice] += quantity
        else:
            self.devices[moduleDevice] = quantity

    def removeDevice(self, device):
        if device not in self.devices:
            raise ValueError("Device not found in module")
        del self.devices[device]

    def getDeviceQuantity(self, device):
        return self.devices.get(device, 0)

    def calculateModuleEnergy(self, wSR, wTR, wOS):
        totalEnergy = 0

        for device, quantity in self.devices.items():
            deviceEnergy = device.calculateEnergy(wSR, wTR, wOS)
            totalEnergy += quantity * deviceEnergy

        return totalEnergy

    def calculateModuleNEC(self, wSR, wTR, wOS):
        totalNEC = 0

        for device, quantity in self.devices.items():
            if device.category in {"dev", "net"}:
                deviceEnergy = device.calculateEnergy(wSR, wTR, wOS)
                totalNEC += quantity * deviceEnergy

        return totalNEC

    def calculateModuleCE(self, wSR, wTR, wOS):
        totalCE = 0

        for device, quantity in self.devices.items():
            if device.category == "sys":
                deviceEnergy = device.calculateEnergy(wSR, wTR, wOS)
                totalCE += quantity * deviceEnergy

        return totalCE

    def calculateModuleFabricationWater(self):
        totalWater = 0

        for device, quantity in self.devices.items():
            totalWater += quantity * device.waterFab

        return totalWater

    def calculateModuleTraffic(self):
        totalTraffic = 0

        for device, quantity in self.devices.items():
            if device.category == "dev":
                totalTraffic += quantity * device.calculateTraffic()

        return totalTraffic

    def calculateModuleGeneratedData(self, deltaTime):
        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        totalGeneratedData = 0

        for device, quantity in self.devices.items():
            if device.category == "dev":
                totalGeneratedData += quantity * device.calculateGeneratedData(deltaTime)

        return totalGeneratedData

    def calculateModuleEDEWeightNumerator(self):
        total = 0

        for device, quantity in self.devices.items():
            total += quantity * device.weight * device.recyclability

        return total

    def calculateModuleEDEWeightDenominator(self):
        total = 0

        for device, quantity in self.devices.items():
            total += quantity * device.weight

        return total

    def calculateModuleEW(self):
        totalEW = 0

        for device, quantity in self.devices.items():
            if device.remainingLifetime <= 0:
                raise ValueError(
                    f"Device {device.deviceName} has zero remaining lifetime"
                )

            totalEW += quantity * (device.weight / device.remainingLifetime)

        return totalEW

    def updateModuleRemainingLifetime(self, deltaTime, wSR, wTR, wOS):

        for device in self.devices.keys():
            device.updateRemainingLifetime(deltaTime, wSR, wTR, wOS)

    def calculateProvidedNetworkCapacity(self):
        totalPCNet = 0

        for device, quantity in self.devices.items():
            if device.category == "net":
                totalPCNet += quantity * device.provCapNet

        return totalPCNet

    def calculateProvidedStorageCapacity(self):

        totalPCStor = 0

        for device, quantity in self.devices.items():
            if device.category == "sys":
                totalPCStor += quantity * device.provStor

        return totalPCStor

    def calculateProvidedMemoryCapacity(self):
        totalPCMem = 0

        for device, quantity in self.devices.items():
            if device.category == "sys":
                totalPCMem += quantity * device.provMem

        return totalPCMem

    def calculateProvidedCPUCapacity(self):
        totalPCCpu = 0

        for device, quantity in self.devices.items():
            if device.category == "sys":
                totalPCCpu += quantity * device.provCpu

        return totalPCCpu

    def getDevicesByCategory(self, category):
        if category not in {"dev", "net", "sys"}:
            raise ValueError("Invalid device category")

        filteredDevices = {}

        for device, quantity in self.devices.items():
            if device.category == category:
                filteredDevices[device] = quantity

        return filteredDevices

    def printSummary(self):
        print(f"Module: {self.moduleName}")
        print(f"ID: {self.moduleId}")
        print("Devices:")

        for device, quantity in self.devices.items():
            print(
                f"  - {device.deviceName} "
                f"({device.category}) x {quantity}"
            )