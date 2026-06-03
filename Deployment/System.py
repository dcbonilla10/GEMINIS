import math
class System:

    def __init__(self,emissionFactor,coolingWaterFactor,mu,sigma,WCImin,
                 WCImax,NECmin,NECmax,PUEmax,GHGmin,GHGmax,EWmin,EWmax,weights,initialUsedStorage=0):

        if emissionFactor < 0:
            raise ValueError("Emission factor cannot be negative")

        if coolingWaterFactor < 0:
            raise ValueError("Cooling water factor cannot be negative")

        if not 0 <= mu <= 1:
            raise ValueError("mu must be between 0 and 1")

        if sigma <= 0:
            raise ValueError("sigma must be positive")

        if WCImin >= WCImax:
            raise ValueError("WCImin must be lower than WCImax")

        if NECmin >= NECmax:
            raise ValueError("NECmin must be lower than NECmax")

        if PUEmax <= 1:
            raise ValueError("PUEmax must be greater than 1")

        if GHGmin >= GHGmax:
            raise ValueError("GHGmin must be lower than GHGmax")

        if EWmin >= EWmax:
            raise ValueError("EWmin must be lower than EWmax")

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

        self.emissionFactor = emissionFactor
        self.coolingWaterFactor = coolingWaterFactor

        self.mu = mu
        self.sigma = sigma

        self.WCImin = WCImin
        self.WCImax = WCImax

        self.NECmin = NECmin
        self.NECmax = NECmax

        self.PUEmax = PUEmax

        self.GHGmin = GHGmin
        self.GHGmax = GHGmax

        self.EWmin = EWmin
        self.EWmax = EWmax

        self.weights = weights

        self.usedStorage = initialUsedStorage


    def addModule(self, module):

        if module.moduleId in self.modules:
            raise ValueError("Module already exists in the system")

        self.modules[module.moduleId] = module

    def removeModule(self, moduleId):

        if moduleId not in self.modules:
            raise ValueError("Module not found in the system")

        del self.modules[moduleId]

    def calculateNEC(self, wSR, wTR, wOS):
        totalNEC = 0

        for module in self.modules.values():
            totalNEC += module.calculateModuleNEC(wSR, wTR, wOS)
        return totalNEC

    def calculateCE(self, wSR, wTR, wOS):
        totalCE = 0

        for module in self.modules.values():
            totalCE += module.calculateModuleCE(wSR, wTR, wOS)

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

        return totalEW

    def calculateEDE(self):
        numerator = 0
        denominator = 0

        for module in self.modules.values():
            numerator += module.calculateModuleEDEWeightNumerator()
            denominator += module.calculateModuleEDEWeightDenominator()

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

        self.usedStorage += generatedData

        return self.usedStorage

    def calculateICUStorage(self):
        PCstor = self.calculateProvidedStorageCapacity()

        if PCstor <= 0:
            raise ValueError("Provided storage capacity must be greater than 0")

        return self.usedStorage / PCstor

    def calculateProvidedMemoryCapacity(self):
        totalPCMem = 0

        for module in self.modules.values():
            totalPCMem += module.calculateProvidedMemoryCapacity()

        return totalPCMem

    def calculateProvidedCPUCapacity(self):
        totalPCCpu = 0

        for module in self.modules.values():
            totalPCCpu += module.calculateProvidedCPUCapacity()

        return totalPCCpu

    def calculateMemoryUsage(self):
        TT = self.calculateTotalTraffic()
        totalMemUsage = 0
        #Falta el coef a
        for module in self.modules.values():
            for device, quantity in module.devices.items():
                if device.category in {"net", "sys"}:
                    totalMemUsage += quantity * TT * device.kMem

        return totalMemUsage

    def calculateCPUUsage(self):
        TT = self.calculateTotalTraffic()
        totalCPUUsage = 0
        # Falta el coef a
        for module in self.modules.values():
            for device, quantity in module.devices.items():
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

        state = self.calculateNormalizedState(wSR, wTR, wOS)
        GSI = self.calculateGSI(wSR, wTR, wOS)

        return state, GSI

    def printSummary(self):
        """
        Prints a simple summary of the system.
        """

        print("Modules:")

        for module in self.modules.values():
            print(f"  - {module.moduleName} ({module.moduleId})")