import math
class ModuleDevice:

    OPERATIONAL_STATES = {"off", "sleep", "idle", "active"}

    def __init__(self, deviceType, moduleId, quantity,
                 currentSR, currentTR, operationalState, moduleDeviceId, trafficShare=1.0):

        if quantity <= 0:
            raise ValueError("Quantity must be greater than 0")

        if operationalState not in self.OPERATIONAL_STATES:
            raise ValueError("Invalid operational state")

        self.moduleDeviceId = moduleDeviceId
        self.deviceType = deviceType
        self.moduleId = moduleId
        self.quantity = quantity
        self.operationalState = operationalState
        self.remainingLifetime = deviceType.lifespanMax

        if self.deviceType.category == "dev":
            self.validateSR(currentSR)
            self.currentSR = currentSR
            self.validateTR(currentTR)

            if currentTR < currentSR:
                raise ValueError("CurrentTR cannot be lower than CurrentSR")

            self.currentTR = currentTR

        else:
            self.currentSR = 0
            self.currentTR = 0

        if trafficShare < 0 or trafficShare > 1:
            raise ValueError(
                "trafficShare must be between 0 and 1."
            )

        self.trafficShare = trafficShare

    def validateWeights(self, wSR, wTR, wOS):
        if abs((wSR + wTR + wOS) - 1) > 1e-9:
            raise ValueError("Weights must sum to 1")

        if wSR < 0 or wTR < 0 or wOS < 0:
            raise ValueError("Weights cannot be negative")


    def getZ(self, wSR, wTR, wOS):

        self.validateWeights(wSR, wTR, wOS)

        if self.operationalState == "off":
            return 0

        osMap = {
            "active": 1.0,
            "idle": 0.5,
            "sleep": 0.1,
            "off": 0.0
        }

        zOS = osMap[self.operationalState]

        if self.deviceType.category == "dev":

            zSR = (self.deviceType.SRmax - self.currentSR)/(self.deviceType.SRmax - self.deviceType.SRmin)
            zTR = (self.deviceType.TRmax - self.currentTR)/(self.deviceType.TRmax - self.deviceType.TRmin)
            return wSR*zSR+wTR*zTR+wOS*zOS

        else:
            return zOS

    def getEnergy(self, wSR, wTR, wOS, deltaTime, energyMultipliers=None):

        if self.operationalState == "off":
            return 0

        z = self.getZ(wSR, wTR, wOS)
        totalW = self.deviceType.energyMin+(self.deviceType.energyMax-self.deviceType.energyMin)*z
        energyMultiplier = 1.0

        if energyMultipliers is not None:
            deviceTypeName = self.deviceType.deviceName
            if deviceTypeName not in energyMultipliers:
                raise ValueError(
                    f"No energy disturbance was provided "
                    f"for DeviceType '{deviceTypeName}'"
                )

            energyMultiplier = energyMultipliers[deviceTypeName]

            if energyMultiplier < 0:
                raise ValueError(
                    f"Energy multiplier for "
                    f"'{deviceTypeName}' cannot be negative"
                )

        power=totalW*energyMultiplier

        return power*(deltaTime/3600)

    def getTotalEnergy(self, wSR, wTR, wOS, deltaTime, energyMultipliers=None):
        return self.quantity * self.getEnergy(wSR, wTR, wOS, deltaTime, energyMultipliers)

    def getPayloadPerDevice(self):

        if self.deviceType.category != "dev":
            return 0

        if self.operationalState == "off":
            return 0

        if self.currentSR == 0 or self.currentTR == 0:
            return 0

        return self.deviceType.data * (self.currentTR / self.currentSR)

    def getTotalPayload(self):
        return self.quantity * self.getPayloadPerDevice()

    def calculateTrafficPerDevice(self):

        if self.deviceType.category != "dev":
            return 0

        if self.operationalState == "off":
            return 0

        if self.currentTR <= 0:
            return 0

        return self.getPayloadPerDevice() / self.currentTR

    def calculateTotalTraffic(self):
        return self.quantity * self.calculateTrafficPerDevice()

    def calculateGeneratedDataPerDevice(self, deltaTime):
        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        if self.deviceType.category != "dev":
            return 0

        if self.operationalState == "off":
            return 0

        if self.currentSR <= 0:
            return 0

        return self.deviceType.data * (deltaTime / self.currentSR)

    def calculateTotalGeneratedData(self, deltaTime):
        return self.quantity * self.calculateGeneratedDataPerDevice(deltaTime)

    # ==========================================================
    # Capacities and metrics
    # ==========================================================

    def NetPC(self):
        return self.quantity * self.deviceType.provCapNet


    def StoPC(self):
        return self.quantity * self.deviceType.provCapStor


    def MemPC(self):
        return self.quantity * self.deviceType.provCapMem

    def CpuPC(self):
        return self.quantity * self.deviceType.provCapCpu

    def MemUC(self, totalTraffic):#, bufferTime=1):

        if totalTraffic < 0:
            raise ValueError("Total traffic cannot be negative")

        if self.operationalState == "off":
            return 0

        if self.deviceType.category not in {"net", "sys"}:
            return 0

        return self.quantity * totalTraffic * self.deviceType.kMem


    def CpuUC(self, totalTraffic):

        if totalTraffic < 0:
            raise ValueError("Total traffic cannot be negative")

        if self.operationalState == "off":
            return 0

        if self.deviceType.category not in {"net", "sys"}:
            return 0

        return self.quantity * totalTraffic * self.deviceType.kCpu

    def updateRemainingLifetime(self, deltaTime, wSR, wTR, wOS):

        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        if self.remainingLifetime <= 0:
            self.remainingLifetime = self.deviceType.lifespanMax
            return 0

        dMax = self.deviceType.lifespanMax / self.deviceType.lifespanMin

        z = self.getZ(wSR, wTR, wOS)

        degradationFactor = 1 + (dMax - 1) * (z ** self.deviceType.degradationCoef)

        deltaTimeYears = deltaTime / (365 * 24 * 3600)

        lifetimeLoss = deltaTimeYears * degradationFactor

        self.remainingLifetime = max(0, self.remainingLifetime - lifetimeLoss)

        return self.remainingLifetime

    def EW(self):

        if self.remainingLifetime <= 0:
            print("Remaining lifetime is zero. Replacing device.")
            self.remainingLifetime = self.deviceType.lifespanMax

        return self.quantity * (self.deviceType.weight / self.remainingLifetime)

    def EDENum(self):
        return self.quantity * self.deviceType.weight * self.deviceType.recyclability

    def EDEDen(self):
        return self.quantity * self.deviceType.weight

    # ==========================================================
    # Control
    # ==========================================================

    def validateSR(self, SR):
        if self.deviceType.category != "dev":
            return

        if SR <= 0:
            raise ValueError("SR must be positive")

        if SR < self.deviceType.SRmin or SR > self.deviceType.SRmax:
            raise ValueError("SR is out of bounds")



    def validateTR(self, TR):
        if self.deviceType.category != "dev":
            return

        if TR <= 0:
            raise ValueError("CurrentTR must be positive")

        if TR < self.deviceType.TRmin or TR > self.deviceType.TRmax:
            raise ValueError("CurrentTR is out of bounds")

        if TR < self.deviceType.SRmin or TR < self.currentSR:
            raise ValueError("CurrentTR can not be lower than SR")


    def setSR(self, SR):
        if self.deviceType.category != "dev":
            raise ValueError("Only dev devices have sampling rate")

        self.validateSR(SR)

        if self.currentTR != 0 and self.currentTR < SR:
            raise ValueError("CurrentTR cannot be lower than CurrentSR")

        self.currentSR = SR

    def setTR(self, TR):
        if self.deviceType.category != "dev":
            raise ValueError("Only dev devices have transmission rate")

        self.validateTR(TR)

        if self.currentSR != 0 and TR < self.currentSR:
            raise ValueError("CurrentTR cannot be lower than CurrentSR")

        self.currentTR = TR

    def setControl(self, alphaSR, alphaTR, operationalState):

        if operationalState not in self.OPERATIONAL_STATES:
            raise ValueError("Invalid operational state")

        if operationalState == "off":
            self.turnOff()
            return

        if alphaSR < 0 or alphaSR > 1:
            raise ValueError("alphaSR must be between 0 and 1")

        if alphaTR < 0 or alphaTR > 1:
            raise ValueError("alphaTR must be between 0 and 1")

        if self.deviceType.category == "dev":

            SR = (self.deviceType.SRmin + alphaSR * (self.deviceType.SRmax - self.deviceType.SRmin))

            self.validateSR(SR)

            k_min = math.ceil(max(self.deviceType.TRmin, SR) / SR)
            k_max = math.floor(self.deviceType.TRmax / SR)

            if k_min > k_max:
                raise ValueError("Invalid operational profile: no feasible TR multiple for selected SR")

            k = round(k_min + alphaTR * (k_max - k_min))

            TR = k * SR
            if TR < SR:
                raise ValueError("TR cannot be lower than SR")

            if TR < self.deviceType.TRmin or TR > self.deviceType.TRmax:
                raise ValueError("TR is out of bounds")

            self.operationalState = operationalState
            self.currentSR = SR
            self.currentTR = TR

        else:
            if alphaSR != 0 or alphaTR != 0:
                raise ValueError("Only dev devices can receive SR/TR controls")

            self.operationalState = operationalState

    def setOperationalState(self, operationalState):
        if operationalState not in self.OPERATIONAL_STATES:
            raise ValueError("Invalid operational state")

        if operationalState == "active":
            self.setActive()
        elif operationalState == "idle":
            self.setIdle()
        elif operationalState == "sleep":
            self.setSleep()
        else:
            self.turnOff()

    def setActive(self):
        self.operationalState = "active"
        if self.deviceType.category == "dev":
            self.currentTR = self.deviceType.TRmin
            self.currentSR = self.deviceType.SRmin

    def setIdle(self):
        self.operationalState = "idle"
        if self.deviceType.category == "dev":
            self.currentTR = (self.deviceType.TRmin + self.deviceType.TRmax) / 2
            self.currentSR = (self.deviceType.SRmin + self.deviceType.SRmax) / 2

    def setSleep(self):
        self.operationalState = "sleep"
        if self.deviceType.category == "dev":
            self.currentTR = self.deviceType.TRmax
            self.currentSR = self.deviceType.SRmax

    def turnOff(self):
        self.operationalState = "off"
        self.currentSR = 0
        self.currentTR = 0
