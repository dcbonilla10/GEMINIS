class Module:
    VALID_DEMAND_LEVELS = {"low", "medium", "high"}
    VALID_NETWORK_MODES = {"shared", "dedicated", "hybrid"}

    def __init__(self, moduleName, moduleId, demandProfile, networkMode):
        self.moduleName = moduleName
        self.moduleId = moduleId
        self.moduleDevices = {}
        self.demandProfile = demandProfile
        self.hasDedicatedNetInfra = False
        self.hasDedicatedSysInfra = False
        if networkMode not in self.VALID_NETWORK_MODES:
            raise ValueError(f"Invalid network mode: {networkMode}. "
                             f"Valid modes are: {self.VALID_NETWORK_MODES}")

        self.networkMode = networkMode

    def addModuleDevice(self, moduleDevice):
        if moduleDevice.moduleId != self.moduleId:
            raise ValueError("ModuleDevice moduleId does not match this Module moduleId")
        if moduleDevice.moduleDeviceId in self.moduleDevices:
            self.moduleDevices[moduleDevice.moduleDeviceId].quantity += moduleDevice.quantity
        else:
            self.moduleDevices[moduleDevice.moduleDeviceId] = moduleDevice

        if moduleDevice.deviceType.category == "net":
            self.hasDedicatedNetInfra = True
        elif moduleDevice.deviceType.category == "sys":
            self.hasDedicatedSysInfra = True

    def getModuleDevice(self, moduleDeviceId):
        if moduleDeviceId not in self.moduleDevices:
            raise ValueError("ModuleDevice does not exist in this module")
        return self.moduleDevices[moduleDeviceId]

    def getAllModuleDevices(self):
        return list(self.moduleDevices.values())

    def getModuleDevicesByCategory(self, category):
        return [moduleDevice for moduleDevice in self.moduleDevices.values() if
            moduleDevice.deviceType.category == category]

    def getDevModuleDevices(self):
        return self.getModuleDevicesByCategory("dev")

    def getNetModuleDevices(self):
        return self.getModuleDevicesByCategory("net")

    def getSysModuleDevices(self):
        return self.getModuleDevicesByCategory("sys")

    def validateInfrastructure(self):

        if self.networkMode == "shared" and self.hasDedicatedNetInfra:
            raise ValueError(f"Module {self.moduleId} uses networkMode='shared' "
                             f"but contains dedicated network devices.")

        if self.networkMode in {"dedicated", "hybrid"} and not self.hasDedicatedNetInfra:
            raise ValueError(f"Module {self.moduleId} uses "
                             f"networkMode='{self.networkMode}' "
                             f"but has no dedicated network devices.")

    def usesSharedNetwork(self):

        return self.networkMode in {"shared", "hybrid"}

    def usesDedicatedNetwork(self):

        return self.networkMode in {"dedicated", "hybrid"}

    # ==========================================================
    # Capacities and Metrics
    # ==========================================================

    def NEC(self, wSR, wTR, wOS, deltaTime, energyMultipliers=None):

        NEC = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category in {"dev", "net"}:
                NEC += moduleDevice.getTotalEnergy(wSR, wTR, wOS, deltaTime, energyMultipliers)

        return NEC

    def CE(self, wSR, wTR, wOS, deltaTime, energyMultipliers=None):

        CE = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "sys":
                CE += moduleDevice.getTotalEnergy(wSR, wTR, wOS, deltaTime, energyMultipliers)

        return CE

    def wFab(self):

        totalWater = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.remainingLifetime == 0:
              #  moduleDevice.remainingLifetime = moduleDevice.deviceType.lifespanMax
                print(f"Device", {moduleDevice.deviceType.deviceName}, "from Module device ", {moduleDevice.moduleDeviceId}, " from module ", {self.moduleId}, " out of life.")

            totalWater += (moduleDevice.quantity * (
                        moduleDevice.deviceType.waterFab / (moduleDevice.remainingLifetime * 365 * 24)))

        return totalWater

    def traffic(self):

        totalTraffic = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "dev":
                totalTraffic += moduleDevice.calculateTotalTraffic()

        return totalTraffic

    def generatedData(self, deltaTime):

        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        totalData = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "dev":
                totalData += moduleDevice.calculateTotalGeneratedData(deltaTime)

        return totalData

    def NetPC(self):

        capacities = []

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "net":
                # totalCapacity += moduleDevice.NetPC()
                if moduleDevice.NetPC() != 0:
                    capacities.append(moduleDevice.NetPC())

        if len(capacities) == 0:
            return 0
        else:
            return min(capacities)

    def ICUNet(self):

        if self.networkMode == "shared":
            return 0

        if not self.hasDedicatedNetInfra:
            raise ValueError(f"Module {self.moduleId} has "
                             f"networkMode='{self.networkMode}' "
                             f"but no dedicated network devices.")

        traffic = self.traffic() * 8
        icus = []

        for moduleDevice in self.moduleDevices.values():

            if moduleDevice.deviceType.category != "net":
                continue

            capacity = moduleDevice.deviceType.provCapNet

            if capacity <= 0:
                continue

            trafficThroughDevice = traffic * moduleDevice.trafficShare

            icu = trafficThroughDevice / capacity
            icus.append(icu)

        if not icus:
            return 0

        return max(icus)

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

    def MemUC(self, totalTraffic):  # , bufferTime=1):

        if totalTraffic < 0:
            raise ValueError("Total traffic cannot be negative")

        totalMemoryUsage = 0

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category in {"net", "sys"}:
                totalMemoryUsage += moduleDevice.MemUC(totalTraffic  # ,
                    # bufferTime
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
    # Demand QoS
    # ==========================================================

    def validateDemandProfile(self, demandProfile):

        if not isinstance(demandProfile, list):
            raise ValueError("Demand profile must be a list")

        if len(demandProfile) == 0:
            raise ValueError("Demand profile cannot be empty")

        for interval in demandProfile:
            if not isinstance(interval, dict):
                raise ValueError("Each demand interval must be a dictionary")
            requiredKeys = {"start", "end", "demand"}

            if set(interval.keys()) != requiredKeys:
                raise ValueError("Each demand interval must contain "
                                 "'start', 'end' and 'demand'")

            start = interval["start"]
            end = interval["end"]
            demand = interval["demand"]

            if not isinstance(start, (int, float)):
                raise ValueError("Demand interval start must be numeric")

            if not isinstance(end, (int, float)):
                raise ValueError("Demand interval end must be numeric")

            if start < 0 or start >= 24:
                raise ValueError("Demand interval start must be between 0 and 24")

            if end <= 0 or end > 24:
                raise ValueError("Demand interval end must be between 0 and 24")

            if start >= end:
                raise ValueError("Demand interval start must be lower than end")

            if demand not in self.VALID_DEMAND_LEVELS:
                raise ValueError(f"Invalid demand level: {demand}")

        sortedProfile = sorted(demandProfile, key=lambda interval: interval["start"])

        for i in range(len(sortedProfile) - 1):

            currentEnd = sortedProfile[i]["end"]
            nextStart = sortedProfile[i + 1]["start"]

            if currentEnd > nextStart:
                raise ValueError("Demand profile intervals cannot overlap")

    def getDemand(self, hour):

        if not isinstance(hour, (int, float)):
            raise ValueError("Hour must be numeric")

        hourOfDay = hour % 24

        for interval in self.demandProfile:

            if interval["start"] <= hourOfDay < interval["end"]:
                return interval["demand"]

        raise ValueError(f"No demand defined for hour {hourOfDay} "
                         f"in module {self.moduleId}")

    # ==========================================================
    # Control
    # ==========================================================

    def setOperationalStateById(self, moduleDeviceId, operationalState):

        if moduleDeviceId not in self.moduleDevices:
            raise ValueError("Module Device not found.")
        elif operationalState not in self.moduleDevices[moduleDeviceId].OPERATIONAL_STATES:
            raise ValueError("Invalid Operational State")

        device = self.moduleDevices[moduleDeviceId]

        device.setOperationalState(operationalState)

    def setSRById(self, moduleDeviceId, SR):

        if moduleDeviceId not in self.moduleDevices:
            raise ValueError("Module Device not found.")

        self.moduleDevices[moduleDeviceId].setSR(SR)

    def setTRById(self, moduleDeviceId, TR):

        if moduleDeviceId not in self.moduleDevices:
            raise ValueError("Module Device not found.")

        self.moduleDevices[moduleDeviceId].setTR(TR)

    def setAllDevControls(self, alphaSR, alphaTR, operationalState):

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "dev":
                moduleDevice.setControl(alphaSR=alphaSR, alphaTR=alphaTR, operationalState=operationalState)

    def setAllDevStates(self, operationalState):
        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "dev":
                moduleDevice.setOperationalState(operationalState)

    def setAllNetStates(self, operationalState):

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "net":
                moduleDevice.setOperationalState(operationalState)

    def setAllSysStates(self, operationalState):

        for moduleDevice in self.moduleDevices.values():
            if moduleDevice.deviceType.category == "sys":
                moduleDevice.setOperationalState(operationalState)

    # ==========================================================
    # Bounds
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
                totalEnergy += (moduleDevice.quantity * (moduleDevice.deviceType.energyMax * (deltaTime / 3600)))
            else:
                totalEnergy += (moduleDevice.quantity * (moduleDevice.deviceType.energyMin * (deltaTime / 3600)))

        return totalEnergy

    def calculateNECBound(self, deltaTime, useMax):
        return self.calculateEnergyBound(useMax=useMax, categories={"dev", "net"}, deltaTime=deltaTime)

    def calculateCEBound(self, deltaTime, useMax):
        return self.calculateEnergyBound(useMax=useMax, categories={"sys"}, deltaTime=deltaTime)

    def calculateEWBound(self, useMax):

        totalEW = 0

        for moduleDevice in self.moduleDevices.values():

            if useMax:
                lifespan = moduleDevice.deviceType.lifespanMin
            else:
                lifespan = moduleDevice.deviceType.lifespanMax

            totalEW += (moduleDevice.quantity * moduleDevice.deviceType.weight / lifespan)

        return totalEW
