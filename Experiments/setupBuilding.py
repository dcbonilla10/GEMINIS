
from Experiments.InfSetUp import *

resetInfrastructure()


# ==========================================================
# Demand profiles
# ==========================================================

dp_env = [
    {"start": 0, "end": 6, "demand": "low"},
    {"start": 6, "end": 18, "demand": "high"},
    {"start": 18, "end": 22, "demand": "medium"},
    {"start": 22, "end": 24, "demand": "low"}
]

dp_occ = [
    {"start": 0, "end": 7, "demand": "low"},
    {"start": 7, "end": 19, "demand": "high"},
    {"start": 19, "end": 23, "demand": "medium"},
    {"start": 23, "end": 24, "demand": "low"}
]

dp_hvac = [
    {"start": 0, "end": 6, "demand": "medium"},
    {"start": 6, "end": 20, "demand": "high"},
    {"start": 20, "end": 24, "demand": "medium"}
]

dp_energy = [
    {"start": 0, "end": 24, "demand": "medium"}
]

dp_access = [
    {"start": 0, "end": 6, "demand": "low"},
    {"start": 6, "end": 10, "demand": "high"},
    {"start": 10, "end": 16, "demand": "medium"},
    {"start": 16, "end": 20, "demand": "high"},
    {"start": 20, "end": 24, "demand": "low"}
]

dp_cam = [
    {"start": 0, "end": 6, "demand": "high"},
    {"start": 6, "end": 18, "demand": "medium"},
    {"start": 18, "end": 24, "demand": "high"}
]


# ==========================================================
# GSI weights
# ==========================================================

weights = {
    "WCI": 0.10,
    "NEC": 0.10,
    "PUE": 0.10,
    "GHG": 0.10,
    "EW": 0.10,
    "EDE": 0.10,
    "ICU_cpu": 0.10,
    "ICU_mem": 0.10,
    "ICU_stor": 0.10,
    "ICU_net": 0.10
}


# ==========================================================
# ENV1
# ==========================================================

createModuleDevice(sensorA, "ENV1", 50, 10, 60, "active", "ENV1_A")
createModuleDevice(sensorB, "ENV1", 20, 5, 35, "active", "ENV1_B")
createModuleDevice(sensorC, "ENV1", 10, 10, 10, "active", "ENV1_C")
createModuleDevice(apA, "ENV1", 1, 0, 0, "active", "ENV1_AP", 1.0)
createModule("Environmental Monitoring Floor 1", "ENV1", dp_env, "hybrid")


# ==========================================================
# ENV2
# ==========================================================

createModuleDevice(sensorA, "ENV2", 50, 10, 60, "active", "ENV2_A")
createModuleDevice(sensorB, "ENV2", 20, 5, 35, "active", "ENV2_B")
createModuleDevice(sensorC, "ENV2", 10, 10, 10, "active", "ENV2_C")
createModuleDevice(apA, "ENV2", 1, 0, 0, "active", "ENV2_AP", 1.0)
createModule("Environmental Monitoring Floor 2", "ENV2", dp_env, "hybrid")


# ==========================================================
# ENV3
# ==========================================================

createModuleDevice(sensorA, "ENV3", 50, 10, 60, "active", "ENV3_A")
createModuleDevice(sensorB, "ENV3", 20, 5, 35, "active", "ENV3_B")
createModuleDevice(sensorC, "ENV3", 10, 10, 10, "active", "ENV3_C")
createModuleDevice(apA, "ENV3", 1, 0, 0, "active", "ENV3_AP", 1.0)
createModule("Environmental Monitoring Floor 3", "ENV3", dp_env, "hybrid")


# ==========================================================
# OCCUPANCY
# ==========================================================

createModuleDevice(sensorA, "OCC", 60, 10, 60, "active", "OCC_A")
createModuleDevice(sensorB, "OCC", 30, 5, 35, "active", "OCC_B")
createModuleDevice(sensorC, "OCC", 10, 10, 10, "active", "OCC_C")
createModule("Occupancy Monitoring", "OCC", dp_occ, "shared")


# ==========================================================
# HVAC1
# ==========================================================

createModuleDevice(sensorA, "HVAC1", 20, 10, 60, "active", "HVAC1_A")
createModuleDevice(sensorB, "HVAC1", 40, 5, 35, "active", "HVAC1_B")
createModuleDevice(sensorC, "HVAC1", 20, 10, 10, "active", "HVAC1_C")
createModuleDevice(apA, "HVAC1", 1, 0, 0, "active", "HVAC1_AP1", 0.60)
createModuleDevice(apA, "HVAC1", 1, 0, 0, "active", "HVAC1_AP2", 0.40)
createModuleDevice(apB, "HVAC1", 1, 0, 0, "active", "HVAC1_CORE", 1.00)
createModule("HVAC Zone 1", "HVAC1", dp_hvac, "hybrid")


# ==========================================================
# HVAC2
# ==========================================================

createModuleDevice(sensorA, "HVAC2", 20, 10, 60, "active", "HVAC2_A")
createModuleDevice(sensorB, "HVAC2", 40, 5, 35, "active", "HVAC2_B")
createModuleDevice(sensorC, "HVAC2", 20, 10, 10, "active", "HVAC2_C")
createModuleDevice(apA, "HVAC2", 1, 0, 0, "active", "HVAC2_AP1", 0.60)
createModuleDevice(apA, "HVAC2", 1, 0, 0, "active", "HVAC2_AP2", 0.40)
createModuleDevice(apB, "HVAC2", 1, 0, 0, "active", "HVAC2_CORE", 1.00)
createModule("HVAC Zone 2", "HVAC2", dp_hvac, "hybrid")


# ==========================================================
# ENERGY
# ==========================================================

createModuleDevice(sensorA, "ENERGY", 10, 10, 60, "active", "ENERGY_A")
createModuleDevice(sensorB, "ENERGY", 20, 5, 35, "active", "ENERGY_B")
createModuleDevice(sensorC, "ENERGY", 30, 10, 10, "active", "ENERGY_C")
createModuleDevice(apB, "ENERGY", 1, 0, 0, "active", "ENERGY_AP", 1.0)
createModule("Energy Monitoring", "ENERGY", dp_energy, "dedicated")


# ==========================================================
# ACCESS
# ==========================================================

createModuleDevice(sensorA, "ACCESS", 30, 10, 60, "active", "ACCESS_A")
createModuleDevice(sensorB, "ACCESS", 20, 5, 35, "active", "ACCESS_B")
createModuleDevice(sensorC, "ACCESS", 10, 10, 10, "active", "ACCESS_C")
createModule("Access Control", "ACCESS", dp_access, "shared")


# ==========================================================
# CAM1
# ==========================================================

createModuleDevice(camera, "CAM1", 12, 0.1, 1, "active", "CAM1_CAM")
createModuleDevice(apB, "CAM1", 1, 0, 0, "active", "CAM1_AP", 1.0)
createModule("Indoor Video Surveillance", "CAM1", dp_cam, "hybrid")


# ==========================================================
# CAM2
# ==========================================================

createModuleDevice(camera, "CAM2", 8, 0.1, 1, "active", "CAM2_CAM")
createModuleDevice(apB, "CAM2", 1, 0, 0, "active", "CAM2_AP", 1.0)
createModule("Entrance and Perimeter Cameras", "CAM2", dp_cam, "dedicated")


# ==========================================================
# Shared network infrastructure
# ==========================================================

createModuleDevice(apA, "shared", 1, 0, 0, "active", "sharedApA1", 0.50)
createModuleDevice(apA, "shared", 1, 0, 0, "active", "sharedApA2", 0.50)
createModuleDevice(apB, "shared", 1, 0, 0, "active", "sharedApB", 1.00)


# ==========================================================
# Shared system infrastructure
# ==========================================================

createModuleDevice(servA, "shared", 5, 0, 0, "active", "sharedServA")
createModuleDevice(servB, "shared", 2, 0, 0, "active", "sharedServB")


# ==========================================================
# Build system
# ==========================================================

deltaTime = 3600

system = createSystem(
    deltaTime,
    0.182,
    0.0005,
    0.6,
    0.17,
    weights,
    0,
    #4320000000000*0.6,
    1 / 3,
    1 / 3,
    1 / 3
)

# print(system.TotalTraffic())
# print(system.SharedTraffic())
# print(system.ICUNet())
# print(system.ICUCpu())
# print(system.ICUMem())
# print(system.ICUSto())
# print(system.NEC(deltaTime))
# print(system.PUE(deltaTime))
# print(system.GHG(deltaTime))
# print(system.WCI(deltaTime))
# print(system.EW())
# print(system.EDE())