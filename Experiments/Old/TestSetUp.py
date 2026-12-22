from Experiments.setupBuilding import system
from MPC.control_actions import apply_module_actions
from MPC.system_utils import clone_system


# ==========================================================
# Helper functions
# ==========================================================

def raw_cpu_icu(testSystem):
    cpuUC = testSystem.CpuUC()
    cpuPC = testSystem.CpuPC()
    return cpuUC / cpuPC if cpuPC > 0 else float("inf")


def raw_mem_icu(testSystem):
    memUC = testSystem.MemUC()
    memPC = testSystem.MemPC()
    return memUC / memPC if memPC > 0 else float("inf")


def raw_net_icu(testSystem):
    return testSystem.ICUNet()


def print_stage_result(stageName, testSystem):
    cpuICU = raw_cpu_icu(testSystem)
    memICU = raw_mem_icu(testSystem)
    netICU = raw_net_icu(testSystem)

    print()
    print("==========================================================")
    print(stageName)
    print("==========================================================")
    print(f"ICU CPU: {cpuICU:.6f} ({cpuICU * 100:.2f}%)")
    print(f"ICU MEM: {memICU:.6f} ({memICU * 100:.2f}%)")
    print(f"ICU NET: {netICU:.6f} ({netICU * 100:.2f}%)")

    if cpuICU > 1:
        print(f"CPU OVERLOAD: {(cpuICU - 1) * 100:.2f}%")

    if memICU > 1:
        print(f"MEM OVERLOAD: {(memICU - 1) * 100:.2f}%")

    if netICU > 1:
        print(f"NET OVERLOAD: {(netICU - 1) * 100:.2f}%")


# ==========================================================
# Groups
# ==========================================================

groups = [
    ("ENV active_high", ["ENV1", "ENV2", "ENV3"]),
    ("ENV + HVAC active_high", ["HVAC1", "HVAC2"]),
    ("+ OCC active_high", ["OCC"]),
    ("+ ACCESS active_high", ["ACCESS"]),
    ("+ CAM1 active_high", ["CAM1"]),
    ("+ CAM2 active_high", ["CAM2"]),
    ("+ ENERGY active_high", ["ENERGY"])
]


# ==========================================================
# Start from baseline
# ==========================================================

testSystem = clone_system(system)

print_stage_result("BASELINE CONFIGURATION", testSystem)


# ==========================================================
# Progressive active_high test
# ==========================================================

activeHighModules = []

for stageName, newModules in groups:
    activeHighModules.extend(newModules)

    moduleActions = {moduleId: "active_high" for moduleId in activeHighModules}
    apply_module_actions(testSystem, moduleActions)

    print_stage_result(stageName, testSystem)


# ==========================================================
# Final configuration
# ==========================================================

print()
print("==========================================================")
print("FINAL ACTIVE_HIGH MODULES")
print("==========================================================")

for moduleId in activeHighModules:
    print(moduleId)

print("==========================================================")