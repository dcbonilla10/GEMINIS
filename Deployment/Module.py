from Deployment.ModuleDevice import ModuleDevice

class Module:

    def __init__(self, moduleName, moduleId):
        self.moduleName = moduleName
        self.moduleId = moduleId
        self.moduleDevices = {}

    def addModuleDevice(self, moduleDevice, moduleDeviceId):
        if moduleDevice.moduleId != self.moduleId:
            raise ValueError(
                "ModuleDevice moduleId does not match this Module moduleId"
            )
        if moduleDeviceId in self.moduleDevices:
            #raise ValueError("ModuleDevice already exists in this module")
            self.moduleDevices[moduleDeviceId].quantity += moduleDevice.quantity
        else:
            self.moduleDevices[moduleDeviceId] = moduleDevice

    def getModuleDevice(self, moduleDeviceId):
        if moduleDeviceId not in self.moduleDevices:
            raise ValueError("ModuleDevice does not exist in this module")
        return self.moduleDevices[moduleDeviceId]

    def getAllModuleDevices(self):
        return list(self.moduleDevices.values())

    def getModuleDevicesByCategory(self, category):

        return [
            moduleDevice
            for moduleDevice in self.moduleDevices.values()
            if moduleDevice.deviceType.category == category
        ]

    def getDevModuleDevices(self):
        return self.getModuleDevicesByCategory("dev")

    def getNetModuleDevices(self):
        return self.getModuleDevicesByCategory("net")

    def getSysModuleDevices(self):
        return self.getModuleDevicesByCategory("sys")

    def NEC(self, wSR, wTR, wOS, deltaTime):

        NEC = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category in {"dev", "net"}:
                NEC += moduleDevice.getTotalEnergy(wSR, wTR, wOS, deltaTime)

        return NEC

    def CE(self, wSR, wTR, wOS, deltaTime):

        CE = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "sys":
                CE += moduleDevice.getTotalEnergy(wSR, wTR, wOS, deltaTime)

        return CE


    def wFab(self):

        totalWater = 0

        # for moduleDevice in self.moduleDevices.values():
        #     if moduleDevice.remainingLifetime == 0:
        #         raise ValueError(
        #             f"Device has no remaining lifetime. "
        #             f"Lifetime: {moduleDevice.remainingLifetime} "
        #         )
        #     else:
        #         totalWater += (
        #             moduleDevice.quantity
        #             * (moduleDevice.deviceType.waterFab / (moduleDevice.remainingLifetime*365*24))
        #         )
        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.remainingLifetime == 0:
                moduleDevice.remainingLifetime = moduleDevice.deviceType.lifespanMax
                print("Device replaced.")

            totalWater += (
                moduleDevice.quantity
                * (moduleDevice.deviceType.waterFab / (moduleDevice.remainingLifetime*365*24))
            )

        return totalWater


    def traffic(self):

        totalTraffic = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "dev":
                totalTraffic += moduleDevice.calculateTotalTraffic()

        return totalTraffic

    # def calculateModulePeakTraffic(self, transmissionWindow, simultaneityFactor=1.0):
    #
    #     totalPeakTraffic = 0
    #
    #     for moduleDevice in self.moduleDevices.values():
    #         if moduleDevice.deviceType.category == "dev":
    #             totalPeakTraffic += moduleDevice.calculateTotalPeakTraffic(
    #                 transmissionWindow,
    #                 simultaneityFactor
    #             )
    #
    #     return totalPeakTraffic

    def generatedData(self, deltaTime):

        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        totalData = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "dev":
                totalData += moduleDevice.calculateTotalGeneratedData(deltaTime)

        return totalData


    def NetPC(self):

        totalCapacity = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "net":
                totalCapacity += moduleDevice.NetPC()

        return totalCapacity

    def StoPC(self):
        totalCapacity = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "sys":
                totalCapacity += moduleDevice.StoPC()

        return totalCapacity

    def MemPC(self):


        totalCapacity = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category in {"sys", "net"}:
                totalCapacity += moduleDevice.MemPC()

        return totalCapacity

    def CpuPC(self):


        totalCapacity = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category in {"sys", "net"}:
                totalCapacity += moduleDevice.CpuPC()

        return totalCapacity

    def MemUC(self, totalTraffic):#, bufferTime=1):


        if totalTraffic < 0:
            raise ValueError("Total traffic cannot be negative")
        #
        # if bufferTime < 0:
        #     raise ValueError("Buffer time cannot be negative")

        totalMemoryUsage = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category in {"net", "sys"}:
                totalMemoryUsage += moduleDevice.MemUC(
                    totalTraffic#,
                    #bufferTime
                )

        return totalMemoryUsage

    def CpuUC(self, totalTraffic):


        if totalTraffic < 0:
            raise ValueError("Total traffic cannot be negative")

        totalCPUUsage = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category in {"net", "sys"}:
                totalCPUUsage += moduleDevice.CpuUC(totalTraffic)

        return totalCPUUsage


    def EW(self):

        totalEW = 0

        for moduleDevice in self.moduleDevices.values():
            totalEW += moduleDevice.EW()

        return totalEW

    def EDENum(self):

        numerator = 0

        for moduleDevice in self.moduleDevices.values():
            numerator += moduleDevice.EDENum()

        return numerator

    def EDEDen(self):


        denominator = 0

        for moduleDevice in self.moduleDevices.values():
            denominator += moduleDevice.EDEDen()

        return denominator


    def updateModuleRemainingLifetime(self, deltaTime, wSR, wTR, wOS):

        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        for moduleDevice in self.moduleDevices.values():
            moduleDevice.updateRemainingLifetime(deltaTime, wSR, wTR, wOS)

    # ==========================================================
    # Control helpers
    # ==========================================================

    def setAllDevControls(self, SR=None, TR=None, operationalState=None):

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "dev":
                moduleDevice.setControl(
                    SR=SR,
                    TR=TR,
                    operationalState=operationalState
                )

    def setAllNetStates(self, operationalState):

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "net":
                moduleDevice.setOperationalState(operationalState)

    def setAllSysStates(self, operationalState):

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "sys":
                moduleDevice.setOperationalState(operationalState)

    # ==========================================================
    # Bounds helpers
    # ==========================================================

    def calculateEnergyBound(self, useMax, deltaTime, categories=None, ):

        totalEnergy = 0

        if categories is not None:
            categories = set(categories)

        for moduleDevice in self.moduleDevices.values():

            category = moduleDevice.deviceType.category

            if categories is not None and category not in categories:
                continue

            if useMax:
                totalEnergy += (
                    moduleDevice.quantity
                    * (moduleDevice.deviceType.energyMax*(deltaTime/3600))
                )
            else:
                totalEnergy += (
                    moduleDevice.quantity
                    * (moduleDevice.deviceType.energyMin*(deltaTime/3600))
                )

        return totalEnergy

    def calculateNECBound(self, deltaTime, useMax):

        return self.calculateEnergyBound(
            useMax=useMax,
            categories={"dev", "net"}, deltaTime=deltaTime
        )

    def calculateCEBound(self, deltaTime, useMax):

        return self.calculateEnergyBound(
            useMax=useMax,
            categories={"sys"}, deltaTime=deltaTime
        )

    def calculateEWBound(self, useMax):

        totalEW = 0

        for moduleDevice in self.moduleDevices.values():

            if useMax:
                lifespan = moduleDevice.deviceType.lifespanMin
            else:
                lifespan = moduleDevice.deviceType.lifespanMax

            totalEW += (
                moduleDevice.quantity
                * moduleDevice.deviceType.weight
                / lifespan
            )

        return totalEW

    # ==========================================================
    # Summary
    # ==========================================================

    def printSummary(self):
        print("=== MODULE SUMMARY ===")
        print("Module name:", self.moduleName)
        print("Module ID:", self.moduleId)
        print("Number of ModuleDevices:", len(self.moduleDevices))
        print()

        for moduleDeviceId, moduleDevice in self.moduleDevices.items():
            print("ModuleDevice ID:", moduleDeviceId)
            moduleDevice.printSummary()
            print()