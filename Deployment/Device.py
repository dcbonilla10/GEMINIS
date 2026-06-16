class Device:

    CATEGORIES = {"dev", "net", "sys"}
    OPERATIONAL_STATES = {"off", "sleep", "idle", "active" }

    def __init__(self, deviceName, devId, category, energyMin, energyMax, waterFab,
                 lifespanMin, lifespanMax, degradationCoef, weight,
                 recyclability, provCapNet, data,  provCapStor, provCapMem, provCapCpu,
                 kMem, kCpu, SRmin, SRmax, currentSR, TRmin, TRmax,
                 currentTR, operationalState, wSR, wTR, wOS):
        """This class defines the devices of the current deployment"""

        if category not in self.CATEGORIES:
            raise ValueError("Invalid device category")
        if operationalState not in self.OPERATIONAL_STATES:
            raise ValueError("Invalid operational state")

        if energyMin < 0 or energyMax < 0:
            raise ValueError("Energy values cannot be negative")

        if energyMin > energyMax:
            raise ValueError("Energy Min cannot be greater than Energy Max")

        if category == "dev":

            if SRmin <= 0 or SRmax <= 0:
                raise ValueError("Sample rate must be positive")

            if SRmin > SRmax:
                raise ValueError("Sample Rate Min cannot be greater than Sample Rate Max")

            if SRmin == SRmax:
                raise ValueError("Sample Rate Min cannot be equal than Sample Rate Max")

            if currentSR > SRmax or currentSR < SRmin:
                raise ValueError("CurrentSR is out of bounds")

            if TRmin <= 0 or TRmax <= 0:
                raise ValueError("Transmission rate must be positive")

            if TRmin > TRmax:
                raise ValueError("Transmission Rate min cannot be greater than Transmission Rate Max")

            if TRmin == TRmax:
                raise ValueError("Transmission Rate min cannot be equal than Transmission Rate Max")

            if currentTR > TRmax or currentTR < TRmin:
                raise ValueError("CurrentTR is out of bounds")

            if currentTR < currentSR:
                raise ValueError("CurrentTR can not be lower than CurrentSR")

            if TRmax < SRmin:
                raise ValueError("TR must be higher or equal than SR")

        if lifespanMin <= 0 or lifespanMax <= 0:
            raise ValueError("Lifespan values must be positive")

        if lifespanMin > lifespanMax:
            raise ValueError("Lifespan Min cannot be greater than Lifespan Max")

        if degradationCoef <= 0:
            raise ValueError("Degradation coefficient must be positive")

        if weight < 0:
            raise ValueError("Weight cannot be negative")

        if  0 > recyclability or recyclability > 1:
            raise ValueError("Recyclability must be between 0 and 1")

        if provCapNet < 0 or provCapStor < 0 or provCapMem < 0 or provCapCpu < 0:
            raise ValueError("Provided capacities cannot be negative")

        if waterFab < 0:
            raise ValueError("Fabrication water cannot be negative")

        if data < 0:
            raise ValueError("Data cannot be negative")

        if kMem < 0 or kCpu < 0:
            raise ValueError("Processing coefficients cannot be negative")


        #Identification of the device
        self.deviceName = deviceName
        self.devId = devId
        self.category = category

        #Energy parameters
        self.energyMin = energyMin
        self.energyMax = energyMax

        #Water parameters
        self.waterFab = waterFab

        #Lifespan and degradation
        self.lifespanMin = lifespanMin
        self.lifespanMax = lifespanMax
        self.remainingLifetime = lifespanMax
        self.degradationCoef = degradationCoef

        #Physic parameters and e-waste
        self.weight = weight
        self.recyclability = recyclability

        #System capacities
        self.provCapNet = provCapNet
        self.data = data
        self.provCpu = provCapCpu
        self.provStor = provCapStor
        self.provMem = provCapMem

        #Processing coefficients
        self.kMem = kMem
        self.kCpu = kCpu

        #Operational Parameters
        self.SRmin = SRmin
        self.SRmax = SRmax
        self.currentSR = currentSR
        self.TRmin = TRmin
        self.TRmax = TRmax
        self.currentTR = currentTR
        self.operationalState = operationalState
        if operationalState == "Off":
            self.currentSR = 0
            self.currentTR = 0

        self.z = self.getZ(wSR, wTR, wOS)
        self.energy = self.getEnergy()
        self.payload = self.getPayload()


    def getZ(self, wSR, wTR, wOS):

        if abs((wSR + wTR + wOS) - 1) > 1e-9:
            raise ValueError("Weights must sum to 1")

        if self.operationalState == "off":
            return 0

        os_map = {
            "active": 1.0,
            "idle": 0.5,
            "sleep": 0.1,
            "off": 0.0
        }

        zOS = os_map[self.operationalState]

        zSR = (self.SRmax - self.currentSR) / (self.SRmax - self.SRmin)

        zTR = (self.TRmax - self.currentTR) / (self.TRmax - self.TRmin)

        self.z = wSR*zSR+wTR*zTR+wOS*zOS
        return self.z

    def getEnergy(self):
        if self.operationalState == "off":
            return 0

        self.energy = self.energyMin+(self.energyMax-self.energyMin)*self.z
        return self.energy

    def getPayload(self):
        if self.currentSR == 0:
            return 0

        payload = self.data*(self.currentTR/self.currentSR)
        return payload

    def updateRemainingLifetime(self, deltaTime):
        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        dMax = self.lifespanMax/self.lifespanMin

        degradationFactor = 1+(dMax-1)*(self.z**self.degradationCoef)

        deltaTimeYears = deltaTime/(365*24*3600)

        lifetimeLoss = deltaTimeYears*degradationFactor

        self.remainingLifetime = max(0, self.remainingLifetime - lifetimeLoss)

        return self.remainingLifetime

    def calculateTraffic(self):

        if self.currentTR == 0:
            return 0
        if self.operationalState == "off":
            return 0

        return self.payload/self.currentTR

    def calculateGeneratedData(self, deltaTime):
        if deltaTime < 0:
            raise ValueError("Delta time cannot be negative")

        if self.currentSR == 0:
            return 0

        if self.operationalState == "off":
            return 0

        return self.data * (deltaTime / self.currentSR)

    def turnOff(self):
        self.operationalState = "off"
        self.currentSR = 0
        self.currentTR = 0

