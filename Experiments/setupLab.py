from Experiments.InfSetUp import *

resetInfrastructure()

dp_a = [{"start": 0, "end": 6, "demand": "low"}, {"start": 6, "end": 17, "demand": "high"},
    {"start": 17, "end": 22, "demand": "medium"}, {"start": 22, "end": 24, "demand": "low"}]

dp_b = [{"start": 0, "end": 10, "demand": "medium"}, {"start": 10, "end": 15, "demand": "high"},
    {"start": 15, "end": 20, "demand": "medium"}, {"start": 20, "end": 24, "demand": "low"}]

dp_c = [{"start": 0, "end": 6, "demand": "high"}, {"start": 6, "end": 18, "demand": "low"},
    {"start": 18, "end": 22, "demand": "medium"}, {"start": 22, "end": 24, "demand": "high"}]

dp_cam = [{"start": 0, "end": 6, "demand": "high"}, {"start": 6, "end": 18, "demand": "medium"},
    {"start": 18, "end": 24, "demand": "high"}]

weights = {"WCI": 0.10, "NEC": 0.10, "PUE": 0.10, "GHG": 0.10, "EW": 0.10, "EDE": 0.10, "ICU_cpu": 0.10,
    "ICU_mem": 0.10, "ICU_stor": 0.10, "ICU_net": 0.10}

createModuleDevice(sensorA, "A", 60, 10, 60, "active", "A")
createModuleDevice(sensorB, "A", 30, 5, 35, "active", "B")
createModuleDevice(sensorC, "A", 10, 10, 10, "active", "C")
createModuleDevice(sensorA, "B", 20, 1, 60, "active", "A")
createModuleDevice(sensorB, "B", 50, 5, 35, "active", "B")
createModuleDevice(sensorC, "B", 30, 1, 10, "active", "C")
createModuleDevice(sensorA, "C", 10, 1, 60, "active", "A")
createModuleDevice(sensorB, "C", 20, 5, 35, "active", "B")
createModuleDevice(sensorC, "C", 70, 1, 10, "active", "C")
createModuleDevice(camera, "cam", 10, 0.1, 1, "active", "cam")
createModuleDevice(apA, "shared", 1, 0, 0, "active", "sharedApA")
createModuleDevice(apB, "shared", 1, 0, 0, "active", "sharedApB")
createModuleDevice(servA, "shared", 3, 0, 0, "active", "sharedServA")
createModuleDevice(servB, "shared", 1, 0, 0, "active", "sharedServB")

createModule("Module A", "A", dp_a)
createModule("Module B", "B", dp_b)
createModule("Module C", "C", dp_c)
createModule("Module Cam", "cam", dp_cam)

deltaTime = 3600

baseSystem = createSystem(deltaTime, 0.182, 0.0005, 0.6, 0.17, weights,
                          0,
                          #2192000000000*0.6,
                          #2192000000000*0.997,
                          1 / 3, 1 / 3, 1 / 3)
