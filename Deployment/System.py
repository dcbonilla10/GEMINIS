import math


class System:

    def __init__(self, emissionFactor, coolingWaterFactor, mu, sigma, weights, initialUsedStorage, wOS, wSR, wTR):

        if emissionFactor < 0:
            raise ValueError("Emission factor cannot be negative")
        if coolingWaterFactor < 0:
            raise ValueError("Cooling water factor cannot be negative")
        if not 0 <= mu <= 1:
            raise ValueError("mu must be between 0 and 1")
        if sigma <= 0:
            raise ValueError("Sigma must be positive")
        if initialUsedStorage < 0:
            raise ValueError("Initial used storage cannot be negative")

        requiredWeights = {"WCI", "NEC", "PUE", "GHG", "EW", "EDE", "ICU_cpu", "ICU_mem", "ICU_stor", "ICU_net"}

        if set(weights.keys()) != requiredWeights:
            raise ValueError("Weights dictionary does not match required GSI metrics")
        if any(value < 0 for value in weights.values()):
            raise ValueError("Weights cannot be negative")
        if abs(sum(weights.values()) - 1) > 1e-9:
            raise ValueError("GSI weights must sum to 1")

        self.emissionFactor = emissionFactor
        self.coolingWaterFactor = coolingWaterFactor

        self.mu = mu
        self.sigma = sigma
        self.weights = weights

        self.modules = {}
        self.sharedDevices = {}

        self.usedStorage = initialUsedStorage

        self.WCImin = 0
        self.WCImax = 0

        self.NECmin = 0
        self.NECmax = 0

        self.CEmin = 0
        self.CEmax = 0

        self.PUEmax = 0

        self.GHGmin = 0
        self.GHGmax = 0

        self.EWmin = 0
        self.EWmax = 0

        if wSR < 0 or wTR < 0 or wOS < 0:
            raise ValueError("Operational weights cannot be negative")

        if abs((wSR + wTR + wOS) - 1) > 1e-9:
            raise ValueError("Operational weights must sum to 1")

        self.wOS = wOS
        self.wSR = wSR
        self.wTR = wTR

    def addModule(self, module):
        if module.moduleId in self.modules:
            raise ValueError("Module already exists in system")

        self.modules[module.moduleId] = module

    def removeModule(self, moduleId):
        if moduleId not in self.modules:
            raise ValueError("Module does not exist in system")

        del self.modules[moduleId]

    def getModule(self, moduleId):
        if moduleId not in self.modules:
            raise ValueError("Module does not exist in system")

        return self.modules[moduleId]

    def addSharedDevice(self, moduleDevice, sharedDeviceId):

        if moduleDevice.deviceType.category == "dev":
            raise ValueError("Shared devices should not be dev devices")

        if sharedDeviceId in self.sharedDevices:
            self.sharedDevices[sharedDeviceId].quantity += moduleDevice.quantity

        else:
            self.sharedDevices[sharedDeviceId] = moduleDevice

    def removeSharedDevice(self, sharedDeviceId):
        if sharedDeviceId not in self.sharedDevices:
            raise ValueError("Shared device does not exist in system")

        del self.sharedDevices[sharedDeviceId]

    def getSharedDevice(self, sharedDeviceId):
        if sharedDeviceId not in self.sharedDevices:
            raise ValueError("Shared device does not exist in system")

        return self.sharedDevices[sharedDeviceId]

    # ==========================================
    # Capacities and Metrics
    # ==========================================

    def wFab(self):

        totalWater = 0

        for module in self.modules.values():
            totalWater += module.wFab()

        for sharedDevice in self.sharedDevices.values():
            # if sharedDevice.remainingLifetime == 0:
            #     sharedDevice.remainingLifetime = sharedDevice.deviceType.lifespanMax
            #     print("Shared Device replaced.")
            if sharedDevice.remainingLifetime == 0:
                print(f"Shared device: ", {sharedDevice.deviceType.deviceName}, " out of life.")



            totalWater += (sharedDevice.quantity * (
                        sharedDevice.deviceType.waterFab / (sharedDevice.remainingLifetime * 365 * 24)))

        return totalWater

    def NEC(self, deltaTime, energyMultipliers=None):

        totalNEC = 0

        for module in self.modules.values():
            totalNEC += module.NEC(self.wSR, self.wTR, self.wOS, deltaTime, energyMultipliers)

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "net":
                totalNEC += sharedDevice.getTotalEnergy(self.wSR, self.wTR, self.wOS, deltaTime, energyMultipliers)

        return totalNEC

    def CE(self, deltaTime, energyMultipliers=None):
        totalCE = 0

        for module in self.modules.values():
            totalCE += module.CE(self.wSR, self.wTR, self.wOS, deltaTime, energyMultipliers)

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "sys":
                totalCE += sharedDevice.getTotalEnergy(self.wSR, self.wTR, self.wOS, deltaTime, energyMultipliers)

        return totalCE

    def PUE(self, deltaTime, energyMultipliers=None):

        NEC = self.NEC(deltaTime, energyMultipliers)
        CE = self.CE(deltaTime, energyMultipliers)

        if CE <= 0:
            raise ValueError("CE must be greater than zero to calculate PUE")

        return 1 + (NEC / CE)

    def GHG(self, deltaTime, energyMultipliers=None):

        NEC = self.NEC(deltaTime, energyMultipliers)
        CE = self.CE(deltaTime, energyMultipliers)

        return ((NEC + CE) / 1000) * self.emissionFactor

    def wCool(self, deltaTime, energyMultipliers=None):

        CE = self.CE(deltaTime, energyMultipliers)
        hours = deltaTime / 3600

        return self.coolingWaterFactor * (CE / hours)

    def WCI(self, deltaTime, energyMultipliers=None):

        wFab = self.wFab()
        coolingWater = self.wCool(deltaTime, energyMultipliers)

        return wFab + coolingWater

    def TotalTraffic(self):

        totalTraffic = 0

        for module in self.modules.values():
            totalTraffic += module.traffic()

        return totalTraffic

    def SharedTraffic(self):

        sharedTraffic = 0

        for module in self.modules.values():

            if module.usesSharedNetwork():
                sharedTraffic += (module.traffic())

        return sharedTraffic

    def generatedData(self, deltaTime):

        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        totalData = 0

        for module in self.modules.values():
            totalData += module.generatedData(deltaTime)

        return totalData

    def NetPC(self):

        capacities = []

        for module in self.modules.values():
            if module.NetPC() != 0:
                capacities.append(module.NetPC())

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "net":
                capacities.append(sharedDevice.NetPC())

        if len(capacities) == 0:
            return 0
        else:
            return min(capacities)

    def StoPC(self):

        totalCapacity = 0

        for module in self.modules.values():
            totalCapacity += module.StoPC()

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "sys":
                totalCapacity += sharedDevice.StoPC()

        return totalCapacity

    def MemPC(self):

        totalCapacity = 0

        for module in self.modules.values():
            totalCapacity += module.MemPC()

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category in {"net", "sys"}:
                totalCapacity += sharedDevice.MemPC()

        return totalCapacity

    def CpuPC(self):

        totalCapacity = 0

        for module in self.modules.values():
            totalCapacity += module.CpuPC()

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category in {"net", "sys"}:
                totalCapacity += sharedDevice.CpuPC()

        return totalCapacity

    def MemUC(self):

        totalMemoryUsage = 0

        totalSystemTraffic = self.TotalTraffic()

        for module in self.modules.values():
            moduleTraffic = module.traffic()
            totalMemoryUsage += module.MemUC(moduleTraffic)

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category in {"net", "sys"}:
                totalMemoryUsage += sharedDevice.MemUC(totalSystemTraffic)

        return totalMemoryUsage

    def CpuUC(self):

        totalCPUUsage = 0

        totalSystemTraffic = self.TotalTraffic()

        for module in self.modules.values():
            moduleTraffic = module.traffic()
            totalCPUUsage += module.CpuUC(moduleTraffic)

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category in {"net", "sys"}:
                totalCPUUsage += sharedDevice.CpuUC(totalSystemTraffic)

        return totalCPUUsage


    def ICUNet(self):

        icus = []

        # ======================================================
        # Dedicated/local infrastructures
        # ======================================================

        for module in self.modules.values():

            if module.usesDedicatedNetwork():
                moduleICU = module.ICUNet()
                icus.append(moduleICU)

        # ======================================================
        # Shared infrastructure
        # ======================================================

        sharedTraffic = self.SharedTraffic()
        if sharedTraffic > 0:
            sharedICU = self.SharedICUNet()
            icus.append(sharedICU)

        # ======================================================
        # No network traffic
        # ======================================================

        if not icus:
            return 0

        # ======================================================
        # System ICUNet is the worst network utilization
        # ======================================================

        return max(icus)

    def SharedICUNet(self):

        sharedTraffic = self.SharedTraffic() * 8
        icus = []

        for sharedDevice in self.sharedDevices.values():

            if sharedDevice.deviceType.category != "net":
                continue

            capacity = sharedDevice.deviceType.provCapNet

            if capacity <= 0:
                continue

            trafficThroughDevice = sharedTraffic * sharedDevice.trafficShare

            icu = trafficThroughDevice / capacity

            icus.append(icu)

        # ------------------------------------------------------
        # No shared network devices
        # ------------------------------------------------------

        if not icus:

            if sharedTraffic == 0:
                return 0

            raise ValueError("There is traffic assigned to the shared network "
                             "but no shared network devices exist.")

        return max(icus)

    def ICUSto(self):

        PCstor = self.StoPC()

        if PCstor <= 0:
            if self.usedStorage > 0:
                raise ValueError("Storage capacity is zero")
            return 0

        return self.usedStorage / PCstor

    def ICUMem(self):

        UCmem = self.MemUC()
        PCmem = self.MemPC()

        if UCmem > PCmem:
            raise ValueError("Invalid configuration, UCmem can not be higher than PCmem")

        if PCmem <= 0:
            if UCmem == 0:
                return 0
            raise ValueError("PC mem = 0")

        return UCmem / PCmem

    def ICUCpu(self):
        UCcpu = self.CpuUC()
        PCcpu = self.CpuPC()

        if UCcpu > PCcpu:
            raise ValueError("Invalid configuration, UCcpu can not be higher than PCcpu")

        if PCcpu <= 0:
            if UCcpu == 0:
                return 0
            raise ValueError("PC cpu = 0")
        return UCcpu / PCcpu

    def StoAC(self):
        PCstor = self.StoPC()

        if PCstor <= 0:
            return 0

        return max(0, PCstor - self.usedStorage)

    def updateUsedStorage(self, deltaTime):

        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        generatedData = self.generatedData(deltaTime) * 0.05
        #generatedData = self.generatedData(deltaTime) * 0
        projectedStorage = self.usedStorage + generatedData
        AC = self.StoAC()

        if generatedData > AC:
            raise ValueError(f"Storage capacity exceeded. "
                             f"Current used storage: {self.usedStorage}, "
                             f"Generated data: {generatedData}, "
                             f"Projected storage: {projectedStorage}, "
                             f"Available capacity: {AC}")

        self.usedStorage += generatedData

        return self.usedStorage

    def EW(self):

        totalEW = 0

        for module in self.modules.values():
            totalEW += module.EW()

        for sharedDevice in self.sharedDevices.values():
            totalEW += sharedDevice.EW()

        return totalEW

    def EDE(self):

        numerator = 0
        denominator = 0

        for module in self.modules.values():
            numerator += module.EDENum()
            denominator += module.EDEDen()

        for sharedDevice in self.sharedDevices.values():
            numerator += sharedDevice.EDENum()
            denominator += sharedDevice.EDEDen()

        if denominator <= 0:
            raise ValueError("Total device weight must be greater than zero")

        return numerator / denominator

    # ========================================
    # Bounds
    # ========================================

    def calculateNECBound(self, deltaTime, useMax):

        totalNEC = 0

        for module in self.modules.values():
            totalNEC += module.calculateNECBound(deltaTime, useMax)

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "net":
                if useMax:
                    totalNEC += (sharedDevice.quantity * sharedDevice.deviceType.energyMax * (deltaTime / 3600))
                else:
                    totalNEC += (sharedDevice.quantity * sharedDevice.deviceType.energyMin * (deltaTime / 3600))

        return totalNEC

    def calculateCEBound(self, deltaTime, useMax):

        totalCE = 0

        for module in self.modules.values():
            totalCE += module.calculateCEBound(deltaTime, useMax)

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "sys":
                if useMax:
                    totalCE += (sharedDevice.quantity * sharedDevice.deviceType.energyMax * (deltaTime / 3600))
                else:
                    totalCE += (sharedDevice.quantity * sharedDevice.deviceType.energyMin * (deltaTime / 3600))

        return totalCE

    def calculateEWBound(self, useMax):

        totalEW = 0

        for module in self.modules.values():
            totalEW += module.calculateEWBound(useMax)

        for sharedDevice in self.sharedDevices.values():
            if useMax:
                lifespan = sharedDevice.deviceType.lifespanMin
            else:
                lifespan = sharedDevice.deviceType.lifespanMax

            totalEW += (sharedDevice.quantity * sharedDevice.deviceType.weight / lifespan)

        return totalEW

    def calculateWCIBound(self, deltaTime, useMax):
        wFab = self.wFab()

        if useMax:
            CE = self.CEmax
        else:
            CE = self.CEmin

        hours = deltaTime / 3600

        return wFab + (self.coolingWaterFactor * CE / hours)

    def updateMetricBounds(self, deltaTime):

        self.NECmin = self.calculateNECBound(deltaTime, useMax=False)
        self.NECmax = self.calculateNECBound(deltaTime, useMax=True)

        self.CEmin = self.calculateCEBound(deltaTime, useMax=False)
        self.CEmax = self.calculateCEBound(deltaTime, useMax=True)

        if self.CEmin <= 0:
            raise ValueError("CEmin must be greater than zero")

        if self.CEmax <= 0:
            raise ValueError("CEmax must be greater than zero")

        self.GHGmin = (self.NECmin+self.CEmin) / 1000 * self.emissionFactor
        self.GHGmax = (self.NECmax+self.CEmax) / 1000 * self.emissionFactor

        self.PUEmax = 1 + (self.NECmax / self.CEmin)

        self.WCImin = self.calculateWCIBound(deltaTime, useMax=False)
        self.WCImax = self.calculateWCIBound(deltaTime, useMax=True)

        self.EWmin = self.calculateEWBound(useMax=False)
        self.EWmax = self.calculateEWBound(useMax=True)

        self.validateMetricBounds()

    def validateMetricBounds(self):
        if self.NECmin is None or self.NECmax is None:
            raise ValueError("Metric bounds have not been initialized")

        if self.NECmax <= self.NECmin:
            raise ValueError("Invalid NEC bounds")

        if self.GHGmax <= self.GHGmin:
            raise ValueError("Invalid GHG bounds")

        if self.WCImax <= self.WCImin:
            raise ValueError("Invalid WCI bounds")

        if self.EWmax <= self.EWmin:
            raise ValueError("Invalid EW bounds")

        if self.PUEmax <= 1:
            raise ValueError("Invalid PUE max")

    # ========================================
    # Normalization
    # ========================================

    def normalize(self, value, minValue, maxValue):

        if minValue is None or maxValue is None:
            raise ValueError("Normalization bounds cannot be None")

        if maxValue <= minValue:
            raise ValueError("Invalid normalization bounds")

        normalized = (maxValue - value) / (maxValue - minValue)

        return max(0, min(1, normalized))

    def normalizePUE(self, PUE):

        if self.PUEmax is None:
            raise ValueError("PUEmax has not been initialized")

        if self.PUEmax <= 1:
            raise ValueError("Invalid PUEmax")

        normalized = (self.PUEmax - PUE) / (self.PUEmax - 1)

        return max(0, min(1, normalized))

    def normalizeICU(self, ICU):

        return math.exp(-((ICU - self.mu) ** 2) / (2 * (self.sigma ** 2)))

    def calculateNormalizedState(self, deltaTime, energyMultipliers=None):
        self.updateMetricBounds(deltaTime)
        self.validateMetricBounds()

        WCI = self.WCI(deltaTime, energyMultipliers)
        NEC = self.NEC(deltaTime, energyMultipliers)
        PUE = self.PUE(deltaTime, energyMultipliers)
        GHG = self.GHG(deltaTime, energyMultipliers)
        EW = self.EW()
        EDE = self.EDE()

        ICUcpu = self.ICUCpu()
        ICUmem = self.ICUMem()
        ICUsto = self.ICUSto()
        ICUnet = self.ICUNet()

        return {"WCI": self.normalize(WCI, self.WCImin, self.WCImax),
            "NEC": self.normalize(NEC, self.NECmin, self.NECmax), "PUE": self.normalizePUE(PUE),
            "GHG": self.normalize(GHG, self.GHGmin, self.GHGmax), "EW": self.normalize(EW, self.EWmin, self.EWmax),
            "EDE": EDE, "ICU_cpu": self.normalizeICU(ICUcpu), "ICU_mem": self.normalizeICU(ICUmem),
            "ICU_stor": self.normalizeICU(ICUsto), "ICU_net": self.normalizeICU(ICUnet)}

    def normalizeRawState(self, rawState, deltaTime):

        self.updateMetricBounds(deltaTime)

        self.validateMetricBounds()

        return {"WCI": self.normalize(rawState["WCI"], self.WCImin, self.WCImax),
                "NEC": self.normalize(rawState["NEC"], self.NECmin, self.NECmax),
                "PUE": self.normalizePUE(rawState["PUE"]),
                "GHG": self.normalize(rawState["GHG"], self.GHGmin, self.GHGmax),
                "EW": self.normalize(rawState["EW"], self.EWmin, self.EWmax), "EDE": rawState["EDE"],
                "ICU_cpu": self.normalizeICU(rawState["ICU_cpu"]), "ICU_mem": self.normalizeICU(rawState["ICU_mem"]),
                "ICU_stor": self.normalizeICU(rawState["ICU_stor"]), "ICU_net": self.normalizeICU(rawState["ICU_net"])}

    # ========================================
    # GSI
    # ========================================

    def calculateGSI(self, state):
        GSI = 0

        for metric, value in state.items():
            GSI += self.weights[metric] * value

        return GSI

    # ==========================================================
    # Control
    # ==========================================================

    def allDevicesOperationalState(self, operationalState):
        for module in self.modules.values():
            module.setAllDevStates(operationalState)
            module.setAllNetStates(operationalState)
            module.setAllSysStates(operationalState)

        for sharedDevice in self.sharedDevices.values():
            sharedDevice.setOperationalState(operationalState)

    # ==========================================================
    # Dynamics
    # ==========================================================
    def updateRemainingLifetime(self, deltaTime):
        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        for module in self.modules.values():
            module.updateModuleRemainingLifetime(deltaTime, self.wSR, self.wTR, self.wOS)

        for sharedDevice in self.sharedDevices.values():
            sharedDevice.updateRemainingLifetime(deltaTime, self.wSR, self.wTR, self.wOS)

    def step(self, deltaTime):

        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        self.updateUsedStorage(deltaTime)
        self.updateRemainingLifetime(deltaTime)

        state = self.calculateNormalizedState(deltaTime)
        GSI = self.calculateGSI(state)

        return state, GSI

    def stepWithEnergyDisturbance(self, deltaTime, energyMultipliers):

        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")
        if energyMultipliers is None:
            raise ValueError("energyMultipliers cannot be None")

        self.updateUsedStorage(deltaTime)
        self.updateRemainingLifetime(deltaTime)

        state = self.calculateNormalizedState(deltaTime=deltaTime, energyMultipliers=energyMultipliers)
        GSI = self.calculateGSI(state)

        return state, GSI

    def calculateRawState(self, deltaTime, energyMultipliers=None):

        rawState = {"WCI": self.WCI(deltaTime, energyMultipliers), "NEC": self.NEC(deltaTime, energyMultipliers),
            "CE": self.CE(deltaTime, energyMultipliers), "PUE": self.PUE(deltaTime, energyMultipliers),
            "GHG": self.GHG(deltaTime, energyMultipliers), "EW": self.EW(), "EDE": self.EDE(),

            # "available net": self.NetPC(),
            "traffic_bps": self.TotalTraffic() * 8, "shared_traffic_bps": self.SharedTraffic() * 8,
            "ICU_net": self.ICUNet(),

            "used_storage": self.usedStorage, "available_storage": self.StoAC(), "ICU_stor": self.ICUSto(),

            "memory_usage": self.MemUC(), "memory_capacity": self.MemPC(), "ICU_mem": self.ICUMem(),

            "cpu_usage": self.CpuUC(), "cpu_capacity": self.CpuPC(), "ICU_cpu": self.ICUCpu()}

        return rawState
