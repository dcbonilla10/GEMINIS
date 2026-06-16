class DeviceType:

    CATEGORIES = {"dev", "net", "sys"}

    def __init__(self, deviceName, devId, category,
                 energyMin, energyMax,
                 waterFab,
                 lifespanMin, lifespanMax, degradationCoef,
                 weight, recyclability,
                 provCapNet, data,
                 provCapStor, provCapMem, provCapCpu,
                 kMem, kCpu,
                 SRmin, SRmax,
                 TRmin, TRmax):

        if category not in self.CATEGORIES:
            raise ValueError("Invalid device category")

        if energyMin < 0 or energyMax < 0:
            raise ValueError("Energy values cannot be negative")

        if energyMin > energyMax:
            raise ValueError("EnergyMin cannot be greater than EnergyMax")

        if waterFab < 0:
            raise ValueError("Fabrication water cannot be negative")

        if lifespanMin <= 0 or lifespanMax <= 0:
            raise ValueError("Lifespan values must be positive")

        if lifespanMin > lifespanMax:
            raise ValueError("LifespanMin cannot be greater than LifespanMax")

        if degradationCoef <= 0:
            raise ValueError("Degradation coefficient must be positive")

        if weight < 0:
            raise ValueError("Weight cannot be negative")

        if recyclability < 0 or recyclability > 1:
            raise ValueError("Recyclability must be between 0 and 1")

        if provCapNet < 0:
            raise ValueError("Provided network capacity cannot be negative")

        if provCapStor < 0:
            raise ValueError("Provided storage capacity cannot be negative")

        if provCapMem < 0:
            raise ValueError("Provided memory capacity cannot be negative")

        if provCapCpu < 0:
            raise ValueError("Provided CPU capacity cannot be negative")

        if data < 0:
            raise ValueError("Data cannot be negative")

        if category != "dev":
            if kMem < 0:
                raise ValueError("Memory processing coefficient cannot be negative")

            if kCpu < 0:
                raise ValueError("CPU processing coefficient cannot be negative")

        if category == "dev":

            if SRmin == 0 or SRmax == 0:
                raise ValueError("Dev devices require SRmin and SRmax")

            if TRmin == 0 or TRmax == 0:
                raise ValueError("Dev devices require TRmin and TRmax")

            if SRmin <= 0 or SRmax <= 0:
                raise ValueError("Sampling rate bounds must be positive")

            if SRmin > SRmax:
                raise ValueError("SRmin cannot be greater than SRmax")

            if SRmin == SRmax:
                raise ValueError("SRmin cannot be equal to SRmax")

            if TRmin <= 0 or TRmax <= 0:
                raise ValueError("Transmission rate bounds must be positive")

            if TRmin > TRmax:
                raise ValueError("TRmin cannot be greater than TRmax")

            if TRmin == TRmax:
                raise ValueError("TRmin cannot be equal to TRmax")

            if TRmax < SRmin:
                raise ValueError("TRmax must be greater than or equal to SRmin")

        else:
            if SRmin != 0 or SRmax != 0:
                raise ValueError("Only dev devices should define SR bounds")

            if TRmin != 0 or TRmax != 0:
                raise ValueError("Only dev devices should define TR bounds")


        self.deviceName = deviceName
        self.devId = devId
        self.category = category

        self.energyMin = energyMin
        self.energyMax = energyMax

        self.waterFab = waterFab

        self.lifespanMin = lifespanMin
        self.lifespanMax = lifespanMax
        self.degradationCoef = degradationCoef

        self.weight = weight
        self.recyclability = recyclability

        self.provCapNet = provCapNet
        self.provCapStor = provCapStor
        self.provCapMem = provCapMem
        self.provCapCpu = provCapCpu

        self.data = data

        if category != "dev":
            self.kMem = kMem
            self.kCpu = kCpu
        else:
            self.kMem = 0
            self.kCpu = 0

        self.SRmin = SRmin
        self.SRmax = SRmax
        self.TRmin = TRmin
        self.TRmax = TRmax


    def printSummary(self):
        print("=== DEVICE TYPE SUMMARY ===")
        print("Device name:", self.deviceName)
        print("Device ID:", self.devId)
        print("Category:", self.category)

        print()
        print("Energy min:", self.energyMin)
        print("Energy max:", self.energyMax)

        print()
        print("Fabrication water:", self.waterFab)

        print()
        print("Lifespan min:", self.lifespanMin)
        print("Lifespan max:", self.lifespanMax)
        print("Degradation coefficient:", self.degradationCoef)

        print()
        print("Weight:", self.weight)
        print("Recyclability:", self.recyclability)

        print()
        print("Provided network capacity:", self.provCapNet)
        print("Provided storage capacity:", self.provCapStor)
        print("Provided memory capacity:", self.provCapMem)
        print("Provided CPU capacity:", self.provCapCpu)

        print()
        print("Data per sample:", self.data)

        print()
        print("kMem:", self.kMem)
        print("kCpu:", self.kCpu)

        if self.category == "dev":
            print()
            print("SRmin:", self.SRmin)
            print("SRmax:", self.SRmax)
            print("TRmin:", self.TRmin)
            print("TRmax:", self.TRmax)

        print("================================")