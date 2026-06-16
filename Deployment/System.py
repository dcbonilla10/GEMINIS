import math
class System:

    def __init__(self,emissionFactor,coolingWaterFactor,mu,sigma,weights,initialUsedStorage=0):

        if emissionFactor < 0:
            raise ValueError("Emission factor cannot be negative")

        if coolingWaterFactor < 0:
            raise ValueError("Cooling water factor cannot be negative")

        if not 0 <= mu <= 1:
            raise ValueError("mu must be between 0 and 1")

        if sigma <= 0:
            raise ValueError("sigma must be positive")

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


        self.modules = {}
        self.sharedDevices = {}
        self.emissionFactor = emissionFactor
        self.coolingWaterFactor = coolingWaterFactor

        self.mu = mu
        self.sigma = sigma

        self.WCImin = None
        self.WCImax = None

        self.NECmin = None
        self.NECmax = None

        self.PUEmax = None

        self.GHGmin = None
        self.GHGmax = None

        self.EWmin = None
        self.EWmax = None

        self.weights = weights

        self.usedStorage = initialUsedStorage


    def calculateMetricBounds(self):
        bounds = {}

        bounds["NECmin"] = self.calculateNECBound(useMax=False)
        bounds["NECmax"] = self.calculateNECBound(useMax=True)

        bounds["CEmin"] = self.calculateCEBound(useMax=False)
        bounds["CEmax"] = self.calculateCEBound(useMax=True)

        if bounds["CEmin"] <= 0:
            raise ValueError("CEmin must be greater than 0 to calculate PUEmax")

        if bounds["CEmax"] <= 0:
            raise ValueError("CEmax must be greater than 0 to calculate PUEmin")

        bounds["GHGmin"] = bounds["NECmin"] * self.emissionFactor
        bounds["GHGmax"] = bounds["NECmax"] * self.emissionFactor

        bounds["PUEmax"] = 1 + (bounds["NECmax"] / bounds["CEmin"])

        bounds["WCImin"] = self.calculateWCIBound(useMax=False)
        bounds["WCImax"] = self.calculateWCIBound(useMax=True)

        bounds["EWmin"] = self.calculateEWBound(useMax=False)
        bounds["EWmax"] = self.calculateEWBound(useMax=True)

        return bounds

    def calculateNECBound(self, useMax):
        total = 0

        for module in self.modules.values():
            for device, quantity in module.devices.items():
                if device.category in {"dev", "net"}:
                    if useMax:
                        total += quantity * device.energyMax
                    else:
                        total += quantity * device.energyMin

        for device, quantity in self.sharedDevices.items():
            if device.category in {"dev", "net"}:
                if useMax:
                    total += quantity * device.energyMax
                else:
                    total += quantity * device.energyMin

        return total

    def calculateCEBound(self, useMax):
        total = 0

        for module in self.modules.values():
            for device, quantity in module.devices.items():
                if device.category == "sys":
                    if useMax:
                        total += quantity * device.energyMax
                    else:
                        total += quantity * device.energyMin

        for device, quantity in self.sharedDevices.items():
            if device.category == "sys":
                if useMax:
                    total += quantity * device.energyMax
                else:
                    total += quantity * device.energyMin

        return total

    def calculateWCIBound(self, useMax):
        fabricationWater = self.calculateFabricationWater()

        if useMax:
            CE = self.calculateCEBound(useMax=True)
        else:
            CE = self.calculateCEBound(useMax=False)

        return fabricationWater + self.coolingWaterFactor * CE

    def calculateEWBound(self, useMax):
        total = 0

        for module in self.modules.values():
            for device, quantity in module.devices.items():
                if useMax:
                    total += quantity * (device.weight / device.lifespanMin)
                else:
                    total += quantity * (device.weight / device.lifespanMax)

        for device, quantity in self.sharedDevices.items():
            if useMax:
                total += quantity * (device.weight / device.lifespanMin)
            else:
                total += quantity * (device.weight / device.lifespanMax)

        return total

    def updateMetricBounds(self):
        bounds = self.calculateMetricBounds()

        self.NECmin = bounds["NECmin"]
        self.NECmax = bounds["NECmax"]

        self.GHGmin = bounds["GHGmin"]
        self.GHGmax = bounds["GHGmax"]

        self.WCImin = bounds["WCImin"]
        self.WCImax = bounds["WCImax"]

        self.EWmin = bounds["EWmin"]
        self.EWmax = bounds["EWmax"]

        self.PUEmax = bounds["PUEmax"]

    def addModule(self, module):

        if module.moduleId in self.modules:
            raise ValueError("Module already exists in the system")

        self.modules[module.moduleId] = module

    def addSharedDevice(self, device, quantity):
        if quantity <= 0:
            raise ValueError("Shared device quantity must be positive")

        if device in self.sharedDevices:
            self.sharedDevices[device] += quantity
        else:
            self.sharedDevices[device] = quantity

    def removeModule(self, moduleId):

        if moduleId not in self.modules:
            raise ValueError("Module not found in the system")

        del self.modules[moduleId]

    def calculateNEC(self, wSR, wTR, wOS):
        totalNEC = 0

        for module in self.modules.values():
            totalNEC += module.calculateModuleNEC(wSR, wTR, wOS)

        for device, quantity in self.sharedDevices.items():
            if device.category in {"dev", "net"}:
                totalNEC += quantity * device.calculateEnergy(wSR, wTR, wOS)

        return totalNEC

    def calculateCE(self, wSR, wTR, wOS):
        totalCE = 0

        for module in self.modules.values():
            totalCE += module.calculateModuleCE(wSR, wTR, wOS)

        for device, quantity in self.sharedDevices.items():
            if device.category == "sys":
                totalCE += quantity * device.calculateEnergy(wSR, wTR, wOS)

        return totalCE
    def calculatePUE(self, wSR, wTR, wOS):

        NEC = self.calculateNEC(wSR, wTR, wOS)
        CE = self.calculateCE(wSR, wTR, wOS)

        if CE <= 0:
            raise ValueError("CE must be greater than 0 to calculate PUE")

        return 1 + (NEC / CE)

    def calculateGHG(self, wSR, wTR, wOS):
        NEC = self.calculateNEC(wSR, wTR, wOS)

        return NEC * self.emissionFactor

    def calculateFabricationWater(self):
        totalWater = 0

        for module in self.modules.values():
            totalWater += module.calculateModuleFabricationWater()

        for device, quantity in self.sharedDevices.items():
            totalWater += quantity * device.waterFab

        return totalWater

    def calculateCoolingWater(self, wSR, wTR, wOS):
        CE = self.calculateCE(wSR, wTR, wOS)

        return self.coolingWaterFactor * CE

    def calculateWCI(self, wSR, wTR, wOS):

        return self.calculateFabricationWater() + self.calculateCoolingWater(wSR, wTR, wOS)

    def calculateEW(self):
        totalEW = 0

        for module in self.modules.values():
            totalEW += module.calculateModuleEW()

        for device, quantity in self.sharedDevices.items():
            if device.remainingLifetime <= 0:
                raise ValueError(f"Device {device.deviceName} has zero remaining lifetime")

            totalEW += quantity * (device.weight / device.remainingLifetime)

        return totalEW

    def calculateEDE(self):
        numerator = 0
        denominator = 0

        for module in self.modules.values():
            numerator += module.calculateModuleEDEWeightNumerator()
            denominator += module.calculateModuleEDEWeightDenominator()

        for device, quantity in self.sharedDevices.items():
            numerator += quantity * device.weight * device.recyclability
            denominator += quantity * device.weight

        if denominator <= 0:
            raise ValueError("Total device weight must be greater than 0 to calculate EDE")

        return numerator / denominator

    def calculateTotalTraffic(self):
        totalTraffic = 0

        for module in self.modules.values():
            totalTraffic += module.calculateModuleTraffic()

        return totalTraffic

    def calculateProvidedNetworkCapacity(self):
        totalPCNet = 0

        for module in self.modules.values():
            totalPCNet += module.calculateProvidedNetworkCapacity()

        for device, quantity in self.sharedDevices.items():
            if device.category == "net":
                totalPCNet += quantity * device.provCapNet

        return totalPCNet

    def calculateICUNet(self):
        UCnet = self.calculateTotalTraffic()
        PCnet = self.calculateProvidedNetworkCapacity()

        if PCnet <= 0:
            raise ValueError("Provided network capacity must be greater than 0")

        return UCnet / PCnet

    def calculateProvidedStorageCapacity(self):
        totalPCStor = 0

        for module in self.modules.values():
            totalPCStor += module.calculateProvidedStorageCapacity()

        for device, quantity in self.sharedDevices.items():
            if device.category == "sys":
                totalPCStor += quantity * device.provStor

        return totalPCStor

    def calculateGeneratedData(self, deltaTime):
        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        totalGeneratedData = 0

        for module in self.modules.values():
            totalGeneratedData += module.calculateModuleGeneratedData(deltaTime)

        return totalGeneratedData

    def updateUsedStorage(self, deltaTime):
        generatedData = self.calculateGeneratedData(deltaTime)

        projectedStorage = self.usedStorage + generatedData
        AC = self.calculateACStorage()
        if generatedData > AC:
            raise ValueError(
                f"Storage capacity exceeded. "
                f"Current used storage: {self.usedStorage}, "
                f"Generated data: {generatedData}, "
                f"Projected storage: {projectedStorage}, "
                f"Available capacity: {AC}"
            )


        self.usedStorage += generatedData
        return self.usedStorage

    def calculateICUStorage(self):
        PCstor = self.calculateProvidedStorageCapacity()

        if PCstor <= 0:
            raise ValueError("Provided storage capacity must be greater than 0")

        if PCstor <= self.usedStorage:
            return 1

        return self.usedStorage / PCstor

    def calculateACStorage(self):
        PC = self.calculateProvidedStorageCapacity()

        if PC <= 0:
            raise ValueError("Provided storage capacity must be greater than 0")

        if PC <= self.usedStorage:
            return 0

        return PC-self.usedStorage



    def calculateProvidedMemoryCapacity(self):
        totalPCMem = 0

        for module in self.modules.values():
            totalPCMem += module.calculateProvidedMemoryCapacity()

        for device, quantity in self.sharedDevices.items():
            if device.category == "sys":
                totalPCMem += quantity * device.provMem

        return totalPCMem

    def calculateProvidedCPUCapacity(self):
        totalPCCpu = 0

        for module in self.modules.values():
            totalPCCpu += module.calculateProvidedCPUCapacity()

        for device, quantity in self.sharedDevices.items():
            if device.category == "sys":
                totalPCCpu += quantity * device.provCpu

        return totalPCCpu

    def calculateMemoryUsage(self):
        TT = self.calculateTotalTraffic()
        totalMemUsage = 0

        for module in self.modules.values():
            for device, quantity in module.devices.items():
                if device.category in {"net", "sys"}:
                    totalMemUsage += quantity * TT * device.kMem

        for device, quantity in self.sharedDevices.items():
            if device.category in {"net", "sys"}:
                totalMemUsage += quantity * TT * device.kMem

        return totalMemUsage

    def calculateCPUUsage(self):
        TT = self.calculateTotalTraffic()
        totalCPUUsage = 0

        for module in self.modules.values():
            for device, quantity in module.devices.items():
                if device.category in {"net", "sys"}:
                    totalCPUUsage += quantity * TT * device.kCpu

        for device, quantity in self.sharedDevices.items():
            if device.category in {"net", "sys"}:
                totalCPUUsage += quantity * TT * device.kCpu

        return totalCPUUsage

    def calculateICUMemory(self):
        UCmem = self.calculateMemoryUsage()
        PCmem = self.calculateProvidedMemoryCapacity()

        if PCmem <= 0:
            raise ValueError("Provided memory capacity must be greater than 0")

        return UCmem / PCmem

    def calculateICUCPU(self):
        UCcpu = self.calculateCPUUsage()
        PCcpu = self.calculateProvidedCPUCapacity()

        if PCcpu <= 0:
            raise ValueError("Provided CPU capacity must be greater than 0")

        return UCcpu / PCcpu


    def normalizeLowerIsBetter(self, value, minValue, maxValue):
        normalized = (maxValue - value) / (maxValue - minValue)

        return max(0, min(1, normalized))

    def normalizePUE(self, PUE):
        normalized = (self.PUEmax - PUE) / (self.PUEmax - 1)

        return max(0, min(1, normalized))

    def normalizeICU(self, ICU):
        return math.exp(-((ICU - self.mu) ** 2) / (2 * (self.sigma ** 2)))

    def calculateNormalizedState(self, wSR, wTR, wOS):

        self.validateMetricBounds()

        WCI = self.calculateWCI(wSR, wTR, wOS)
        NEC = self.calculateNEC(wSR, wTR, wOS)
        PUE = self.calculatePUE(wSR, wTR, wOS)
        GHG = self.calculateGHG(wSR, wTR, wOS)
        EW = self.calculateEW()
        EDE = self.calculateEDE()

        ICU_net = self.calculateICUNet()
        ICU_stor = self.calculateICUStorage()
        ICU_mem = self.calculateICUMemory()
        ICU_cpu = self.calculateICUCPU()

        state = {
            "WCI": self.normalizeLowerIsBetter(WCI, self.WCImin, self.WCImax),
            "NEC": self.normalizeLowerIsBetter(NEC, self.NECmin, self.NECmax),
            "PUE": self.normalizePUE(PUE),
            "GHG": self.normalizeLowerIsBetter(GHG, self.GHGmin, self.GHGmax),
            "EW": self.normalizeLowerIsBetter(EW, self.EWmin, self.EWmax),
            "EDE": EDE,
            "ICU_cpu": self.normalizeICU(ICU_cpu),
            "ICU_mem": self.normalizeICU(ICU_mem),
            "ICU_stor": self.normalizeICU(ICU_stor),
            "ICU_net": self.normalizeICU(ICU_net)
        }

        return state

    def validateMetricBounds(self):
        if any(value is None for value in [
            self.WCImin, self.WCImax,
            self.NECmin, self.NECmax,
            self.PUEmax,
            self.GHGmin, self.GHGmax,
            self.EWmin, self.EWmax
        ]):
            raise ValueError("Metric bounds are not initialized. Call updateMetricBounds() first.")

    def calculateGSI(self, wSR, wTR, wOS):
        state = self.calculateNormalizedState(wSR, wTR, wOS)

        GSI = 0

        for metricName, normalizedValue in state.items():
            GSI += self.weights[metricName] * normalizedValue

        return GSI

    def step(self, deltaTime, wSR, wTR, wOS):
        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        self.updateUsedStorage(deltaTime)

        for module in self.modules.values():
            module.updateModuleRemainingLifetime(deltaTime, wSR, wTR, wOS)

        for device in self.sharedDevices.keys():
            device.updateRemainingLifetime(deltaTime, wSR, wTR, wOS)

        state = self.calculateNormalizedState(wSR, wTR, wOS)
        GSI = self.calculateGSI(wSR, wTR, wOS)

        return state, GSI

    def printSummary(self):

        print("Nec min")
        print(self.NECmin)
        print("Nec max")
        print(self.NECmax)

        print("GHG min")
        print(self.GHGmin)
        print("GHG max")
        print(self.GHGmax)

        print("WCI min")
        print(self.WCImin)
        print("WCI max")
        print(self.WCImax)

        print("EW min")
        print(self.EWmin)
        print("EW max")
        print(self.EWmax)

        print("PUE max")
        print(self.PUEmax)
        #print("Modules:")

        #for module in self.modules.values():
        #    print(f"  - {module.moduleName} ({module.moduleId})")