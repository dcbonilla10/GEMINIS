import math
class System:

    def __init__(self, emissionFactor, coolingWaterFactor,
                 mu, sigma, weights, initialUsedStorage, wOS, wSR, wTR):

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

        requiredWeights = {
            "WCI",
            "NEC",
            "PUE",
            "GHG",
            "EW",
            "EDE",
            "ICU_cpu",
            "ICU_mem",
            "ICU_stor",
            "ICU_net"
        }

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

        self.WCImin = None
        self.WCImax = None

        self.NECmin = None
        self.NECmax = None

        self.CEmin = None
        self.CEmax = None

        self.PUEmax = None

        self.GHGmin = None
        self.GHGmax = None

        self.EWmin = None
        self.EWmax = None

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


    def wFab(self):

        totalWater = 0

        for module in self.modules.values():
            totalWater += module.wFab()

        for sharedDevice in self.sharedDevices.values():
            # totalWater += (
            #     sharedDevice.quantity
            #     * (sharedDevice.deviceType.waterFab/(sharedDevice.remainingLifetime*365*24))
            # )

            if sharedDevice.remainingLifetime == 0:
                sharedDevice.remainingLifetime = sharedDevice.deviceType.lifespanMax
                print("Shared Device replaced.")

            totalWater += (
                    sharedDevice.quantity
                    * (sharedDevice.deviceType.waterFab / (sharedDevice.remainingLifetime * 365 * 24))
            )

        return totalWater

    # def calculateFabricationWaterRate(self):
    #     totalWaterRate = 0
    #
    #     for module in self.modules.values():
    #         for moduleDevice in module.getAllModuleDevices():
    #             lifespanHours = moduleDevice.deviceType.lifespanMax * 365 * 24
    #             totalWaterRate += (
    #                 moduleDevice.quantity
    #                 * moduleDevice.deviceType.waterFab
    #                 / lifespanHours
    #             )
    #
    #     for sharedDevice in self.sharedDevices.values():
    #         lifespanHours = sharedDevice.deviceType.lifespanMax * 365 * 24
    #         totalWaterRate += (
    #             sharedDevice.quantity
    #             * sharedDevice.deviceType.waterFab
    #             / lifespanHours
    #         )
    #
    #     return totalWaterRate

    def NEC(self, deltaTime):

        totalNEC = 0

        for module in self.modules.values():
            totalNEC += module.NEC(self.wSR, self.wTR, self.wOS, deltaTime)

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "net":
                totalNEC += sharedDevice.getTotalEnergy(self.wSR, self.wTR, self.wOS, deltaTime)

        return totalNEC

    def CE(self, deltaTime):
        totalCE = 0

        for module in self.modules.values():
            totalCE += module.CE(self.wSR, self.wTR,self.wOS, deltaTime)

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "sys":
                totalCE += sharedDevice.getTotalEnergy(self.wSR, self.wTR, self.wOS, deltaTime)

        return totalCE

    def PUE(self, deltaTime):

        NEC = self.NEC(deltaTime)
        CE = self.CE(deltaTime)

        if CE <= 0:
            raise ValueError("CE must be greater than zero to calculate PUE")

        return 1 + (NEC / CE)

    def GHG(self, deltaTime):

        NEC = self.NEC(deltaTime)

        return (NEC/1000) * self.emissionFactor

    def wCool(self, deltaTime):
        CE = self.CE(deltaTime)

        return self.coolingWaterFactor * CE

    def WCI(self, deltaTime):

        wFab = self.wFab()
        coolingWater = self.wCool(deltaTime)

        return wFab + coolingWater

    def TotalTraffic(self):

        totalTraffic = 0

        for module in self.modules.values():
            totalTraffic += module.traffic()

        return totalTraffic

    # def calculateTotalPeakTraffic(self, transmissionWindow, simultaneityFactor=1.0):
    #
    #     if transmissionWindow <= 0:
    #         raise ValueError("Transmission window must be positive")
    #
    #     if simultaneityFactor < 0 or simultaneityFactor > 1:
    #         raise ValueError("Simultaneity factor must be between 0 and 1")
    #
    #     totalPeakTraffic = 0
    #
    #     for module in self.modules.values():
    #         totalPeakTraffic += module.calculateModulePeakTraffic(
    #             transmissionWindow,
    #             simultaneityFactor
    #         )
    #
    #     return totalPeakTraffic

    def generatedData(self, deltaTime):

        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        totalData = 0

        for module in self.modules.values():
            totalData += module.generatedData(deltaTime)

        return totalData


    def NetPC(self):

        totalCapacity = 0

        for module in self.modules.values():
            totalCapacity += module.NetPC()

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "net":
                totalCapacity += sharedDevice.NetPC()

        return totalCapacity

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

    def MemUC(self):#, bufferTime=1):

        # if bufferTime < 0:
        #     raise ValueError("Buffer time cannot be negative")

        totalMemoryUsage = 0

        totalSystemTraffic = self.TotalTraffic()

        for module in self.modules.values():
            moduleTraffic = module.traffic()
            totalMemoryUsage += module.MemUC(
                moduleTraffic#,
                #bufferTime
            )

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category in {"net", "sys"}:
                totalMemoryUsage += sharedDevice.MemUC(
                    totalSystemTraffic#,
#                    bufferTime
                )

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

        UCnet = self.TotalTraffic()*8
        PCnet = self.NetPC()

        if PCnet <= 0:
            if UCnet > 0:
                raise ValueError("Network capacity is zero but network traffic exists")
            return 0

        return UCnet / PCnet

    # def calculateICUNetPeak(self, transmissionWindow, simultaneityFactor=1.0):
    #     """
    #     Peak network ICU.
    #
    #     Unit:
    #         dimensionless
    #     """
    #
    #     UCnetPeak = self.calculateTotalPeakTraffic(
    #         transmissionWindow,
    #         simultaneityFactor
    #     )
    #
    #     PCnet = self.calculateProvidedNetworkCapacity()
    #
    #     if PCnet <= 0:
    #         if UCnetPeak > 0:
    #             raise ValueError("Network capacity is zero but peak traffic exists")
    #         return 0
    #
    #     return UCnetPeak / PCnet

    def ICUSto(self):

        PCstor = self.StoPC()

        if PCstor <= 0:
            if self.usedStorage > 0:
                raise ValueError("Storage capacity is zero but used storage exists")
            return 0

        return self.usedStorage / PCstor

    def ICUMem(self):#, bufferTime=1):

#        UCmem = self.calculateMemoryUsage(bufferTime)
        UCmem = self.MemUC()
        PCmem = self.MemPC()

        if PCmem <= 0:
            if UCmem > 0:
                raise ValueError("Memory capacity is zero but memory workload exists")
            return 0

        return UCmem / PCmem

    def ICUCpu(self):
        UCcpu = self.CpuUC()
        PCcpu = self.CpuPC()

        if PCcpu <= 0:
            if UCcpu > 0:
                raise ValueError("CPU capacity is zero but CPU workload exists")
            return 0

        return UCcpu / PCcpu

    def StoAC(self):
        PCstor = self.StoPC()

        if PCstor <= 0:
            return 0

        return max(0, PCstor - self.usedStorage)

    def updateUsedStorage(self, deltaTime):

        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        generatedData = self.generatedData(deltaTime)*0.05
        projectedStorage = self.usedStorage + generatedData
        AC = self.StoAC()

        if generatedData > AC:
            raise ValueError(
               f"Storage capacity exceeded. "
               f"Current used storage: {self.usedStorage}, "
               f"Generated data: {generatedData}, "
               f"Projected storage: {projectedStorage}, "
               f"Available capacity: {AC}"
            )
            #self.usedStorage = 0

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

    def calculateNECBound(self, deltaTime, useMax):

        totalNEC = 0

        for module in self.modules.values():
            totalNEC += module.calculateNECBound(deltaTime, useMax)

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "net":
                if useMax:
                    totalNEC += (
                        sharedDevice.quantity
                        * sharedDevice.deviceType.energyMax*(deltaTime/3600)
                    )
                else:
                    totalNEC += (
                        sharedDevice.quantity
                        * sharedDevice.deviceType.energyMin*(deltaTime/3600)
                    )

        return totalNEC

    def calculateCEBound(self, deltaTime, useMax):

        totalCE = 0

        for module in self.modules.values():
            totalCE += module.calculateCEBound(deltaTime, useMax)

        for sharedDevice in self.sharedDevices.values():
            if sharedDevice.deviceType.category == "sys":
                if useMax:
                    totalCE += (
                        sharedDevice.quantity
                        * sharedDevice.deviceType.energyMax*(deltaTime/3600)
                    )
                else:
                    totalCE += (
                        sharedDevice.quantity
                        * sharedDevice.deviceType.energyMin*(deltaTime/3600)
                    )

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

            totalEW += (
                sharedDevice.quantity
                * sharedDevice.deviceType.weight
                / lifespan
            )

        return totalEW

    def calculateWCIBound(self, useMax):
        wFab = self.wFab()

        if useMax:
            CE = self.CEmax
        else:
            CE = self.CEmin

        return wFab + (self.coolingWaterFactor * CE)

    def updateMetricBounds(self, deltaTime):

        self.NECmin = self.calculateNECBound(deltaTime, useMax=False)
        self.NECmax = self.calculateNECBound(deltaTime, useMax=True)

        self.CEmin = self.calculateCEBound(deltaTime, useMax=False)
        self.CEmax = self.calculateCEBound(deltaTime, useMax=True)

        if self.CEmin <= 0:
            raise ValueError("CEmin must be greater than zero")

        if self.CEmax <= 0:
            raise ValueError("CEmax must be greater than zero")

        self.GHGmin = self.NECmin/1000 * self.emissionFactor
        self.GHGmax = self.NECmax/1000 * self.emissionFactor

        self.PUEmax = 1 + (self.NECmax / self.CEmin)

        self.WCImin = self.calculateWCIBound(useMax=False)
        self.WCImax = self.calculateWCIBound(useMax=True)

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

        return math.exp(
            -((ICU - self.mu) ** 2) / (2 * (self.sigma ** 2))
        )

    def calculateNormalizedState(self, deltaTime):
        self.updateMetricBounds(deltaTime)
        self.validateMetricBounds()

        WCI = self.WCI(deltaTime)
        NEC = self.NEC(deltaTime)
        PUE = self.PUE(deltaTime)
        GHG = self.GHG(deltaTime)
        EW = self.EW()
        EDE = self.EDE()

        ICUcpu = self.ICUCpu()
        ICUmem = self.ICUMem()
        ICUsto = self.ICUSto()
        ICUnet = self.ICUNet()

        return {
            "WCI": self.normalize(WCI, self.WCImin, self.WCImax),
            "NEC": self.normalize(NEC, self.NECmin, self.NECmax),
            "PUE": self.normalizePUE(PUE),
            "GHG": self.normalize(GHG, self.GHGmin, self.GHGmax),
            "EW": self.normalize(EW, self.EWmin, self.EWmax),
            "EDE": EDE,
            "ICU_cpu": self.normalizeICU(ICUcpu),
            "ICU_mem": self.normalizeICU(ICUmem),
            "ICU_stor": self.normalizeICU(ICUsto),
            "ICU_net": self.normalizeICU(ICUnet)
        }

    def calculateGSI(self, state):
        GSI = 0

        for metric, value in state.items():
            GSI += self.weights[metric] * value

        return GSI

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

    def calculateRawState(self, deltaTime):

        rawState = {
            "WCI": self.WCI(deltaTime),
            "NEC": self.NEC(deltaTime),
            "CE": self.CE(deltaTime),
            "PUE": self.PUE(deltaTime),
            "GHG": self.GHG(deltaTime),
            "EW": self.EW(),
            "EDE": self.EDE(),

            "traffic_bps": self.TotalTraffic()*8,
            "available net": self.NetPC(),
            "ICU_net": self.ICUNet(),

            "used_storage": self.usedStorage,
            "available_storage": self.StoAC(),
            "ICU_stor": self.ICUSto(),

            "memory_usage": self.MemUC(),
            "memory_capacity": self.MemPC(),
            "ICU_mem": self.ICUMem(),

            "cpu_usage": self.CpuUC(),
            "cpu_capacity": self.CpuPC(),
            "ICU_cpu": self.ICUCpu()
        }

            #
            # rawState["ICU_net_peak"] = self.calculateICUNetPeak(
            #     transmissionWindow,
            #     simultaneityFactor
            # )

        return rawState

    # ==========================================================
    # Summary
    # ==========================================================

    def printSummary(self):
        print("=== SYSTEM SUMMARY ===")
       # print("Number of modules:", len(self.modules))
       # print("Number of shared devices:", len(self.sharedDevices))
       # print("Used storage:", self.usedStorage)

       # print()
        print("Metric bounds:")
        print("WCImin:", self.WCImin)
        print("WCImax:", self.WCImax)
        print("NECmin:", self.NECmin)
        print("NECmax:", self.NECmax)
        print("CEmin:", self.CEmin)
        print("CEmax:", self.CEmax)
        print("PUEmax:", self.PUEmax)
        print("GHGmin:", self.GHGmin)
        print("GHGmax:", self.GHGmax)
        print("EWmin:", self.EWmin)
        print("EWmax:", self.EWmax)

       # print()
       # print("Modules:")
       # for module in self.modules.values():
       #     module.printSummary()

       # print()
       # print("Shared devices:")
       # for sharedDeviceId, sharedDevice in self.sharedDevices.items():
       #     print("SharedDevice ID:", sharedDeviceId)
       #     sharedDevice.printSummary()

        print("================================")