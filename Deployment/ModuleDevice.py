class ModuleDevice:

    OPERATIONAL_STATES = {"off", "sleep", "idle", "active"}

    def __init__(self, deviceType, moduleId, quantity,
                 currentSR, currentTR, operationalState):

        if quantity <= 0:
            raise ValueError("Quantity must be greater than 0")

        if operationalState not in self.OPERATIONAL_STATES:
            raise ValueError("Invalid operational state")

        self.deviceType = deviceType
        self.moduleId = moduleId
        self.quantity = quantity
        self.operationalState = operationalState
        self.remainingLifetime = deviceType.lifespanMax

        if self.deviceType.category == "dev":
            self.validateSR(currentSR)
            self.validateTR(currentTR)

            if currentTR < currentSR:
                raise ValueError("CurrentTR cannot be lower than CurrentSR")

            self.currentSR = currentSR
            self.currentTR = currentTR

        else:
            # net and sys devices do not sample or transmit as sensors.
            # Their operational behavior is mainly defined by OS.
            self.currentSR = 0
            self.currentTR = 0

    def validateSR(self, currentSR):
        if self.deviceType.category != "dev":
            return

        if currentSR <= 0:
            raise ValueError("CurrentSR must be positive")

        if currentSR < self.deviceType.SRmin or currentSR > self.deviceType.SRmax:
            raise ValueError("CurrentSR is out of bounds")

    def validateTR(self, currentTR):
        if self.deviceType.category != "dev":
            return

        if currentTR <= 0:
            raise ValueError("CurrentTR must be positive")

        if currentTR < self.deviceType.TRmin or currentTR > self.deviceType.TRmax:
            raise ValueError("CurrentTR is out of bounds")

    def validateWeights(self, wSR, wTR, wOS):
        if abs((wSR + wTR + wOS) - 1) > 1e-9:
            raise ValueError("Weights must sum to 1")

        if wSR < 0 or wTR < 0 or wOS < 0:
            raise ValueError("Weights cannot be negative")

    def setOperationalState(self, operationalState):
        if operationalState not in self.OPERATIONAL_STATES:
            raise ValueError("Invalid operational state")

        self.operationalState = operationalState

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

    def setControl(self, SR, TR, operationalState):

        if self.deviceType.category == "dev":

            self.validateSR(SR)
            self.validateTR(TR)

            if TR < SR:
                raise ValueError("CurrentTR cannot be lower than CurrentSR")

            self.currentSR = SR
            self.currentTR = TR

        else:
            if SR != 0 or TR != 0:
                raise ValueError("Only dev devices can receive SR/TR controls")

        if operationalState not in self.OPERATIONAL_STATES:
            raise ValueError("Invalid operational state")

        self.operationalState = operationalState

    def turnOff(self):
        self.operationalState = "off"
        self.currentSR = 0
        self.currentTR = 0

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

            zSR = (
                (self.deviceType.SRmax - self.currentSR)
                / (self.deviceType.SRmax - self.deviceType.SRmin)
            )

            zTR = (
                (self.deviceType.TRmax - self.currentTR)
                / (self.deviceType.TRmax - self.deviceType.TRmin)
            )

            return wSR*zSR+wTR*zTR+wOS*zOS

        else:
            return zOS


    def getEnergy(self, wSR, wTR, wOS, deltaTime):

        if self.operationalState == "off":
            return 0

        z = self.getZ(wSR, wTR, wOS)

        totalW = self.deviceType.energyMin+(self.deviceType.energyMax-self.deviceType.energyMin)*z
        return totalW*(deltaTime/3600)

    def getTotalEnergy(self, wSR, wTR, wOS, deltaTime):
        return self.quantity * self.getEnergy(wSR, wTR, wOS, deltaTime)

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

        return (self.getPayloadPerDevice() / self.currentTR)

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

    # def calculatePeakTrafficPerDevice(self, transmissionWindow):
    #     if transmissionWindow <= 0:
    #         raise ValueError("Transmission window must be positive")
    #
    #     if self.deviceType.category != "dev":
    #         return 0
    #
    #     if self.operationalState == "off":
    #         return 0
    #
    #     return self.getPayloadPerDevice() / transmissionWindow
    #
    # def calculateTotalPeakTraffic(self, transmissionWindow, simultaneityFactor=1.0):
    #     if simultaneityFactor < 0 or simultaneityFactor > 1:
    #         raise ValueError("Simultaneity factor must be between 0 and 1")
    #
    #     return (
    #         self.quantity
    #         * simultaneityFactor
    #         * self.calculatePeakTrafficPerDevice(transmissionWindow)
    #     )

    # def getCapacityFactor(self, resource):
    #     if resource not in {"net", "cpu", "mem", "stor"}:
    #         raise ValueError("Invalid resource")
    #
    #     capacityFactor = {
    #         "active": {
    #             "net": 1.0,
    #             "cpu": 1.0,
    #             "mem": 1.0,
    #             "stor": 1.0
    #         },
    #         "idle": {
    #             "net": 0.5,
    #             "cpu": 0.5,
    #             "mem": 0.7,
    #             "stor": 1.0
    #         },
    #         "sleep": {
    #             "net": 0.1,
    #             "cpu": 0.1,
    #             "mem": 0.2,
    #             "stor": 0.0
    #         },
    #         "off": {
    #             "net": 0.0,
    #             "cpu": 0.0,
    #             "mem": 0.0,
    #             "stor": 0.0
    #         }
    #     }
    #
    #     return capacityFactor[self.operationalState][resource]

    def NetPC(self):
        return (
            self.quantity
            * self.deviceType.provCapNet
           # * self.getCapacityFactor("net")
        )

    def StoPC(self):
        return (
            self.quantity
            * self.deviceType.provCapStor
         #   * self.getCapacityFactor("stor")
        )

    def MemPC(self):
        return (
            self.quantity
            * self.deviceType.provCapMem
        #    * self.getCapacityFactor("mem")
        )

    def CpuPC(self):
        return (
            self.quantity
            * self.deviceType.provCapCpu
         #   * self.getCapacityFactor("cpu")
        )

    def MemUC(self, totalTraffic):#, bufferTime=1):

        if totalTraffic < 0:
            raise ValueError("Total traffic cannot be negative")

        # if bufferTime < 0:
        #     raise ValueError("Buffer time cannot be negative")

        if self.operationalState == "off":
            return 0

        if self.deviceType.category not in {"net", "sys"}:
            return 0

        return (
            self.quantity
            * totalTraffic
            * self.deviceType.kMem
         #   * bufferTime

        )

    def CpuUC(self, totalTraffic):

        if totalTraffic < 0:
            raise ValueError("Total traffic cannot be negative")

        if self.operationalState == "off":
            return 0

        if self.deviceType.category not in {"net", "sys"}:
            return 0

        return (
            self.quantity
            * totalTraffic
            * self.deviceType.kCpu
        )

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
        return (
            self.quantity
            * self.deviceType.weight
            * self.deviceType.recyclability
        )

    def EDEDen(self):

        return self.quantity * self.deviceType.weight

    # ==========================================================
    # Summary
    # ==========================================================

    def printSummary(self):
        print("=== MODULE DEVICE SUMMARY ===")
        print("Module ID:", self.moduleId)
        print("Device type:", self.deviceType.deviceName)
        print("Device ID:", self.deviceType.devId)
        print("Category:", self.deviceType.category)
        print("Quantity:", self.quantity)
        print("Operational state:", self.operationalState)
        print("Remaining lifetime:", self.remainingLifetime)

        if self.deviceType.category == "dev":
            print("Current SR:", self.currentSR)
            print("Current TR:", self.currentTR)
            print("Payload per device:", self.getPayloadPerDevice())
            print("Average traffic per device:", self.calculateTrafficPerDevice())
            print("Total average traffic:", self.calculateTotalTraffic())

        print("================================")