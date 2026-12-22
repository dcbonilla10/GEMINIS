from Experiments.setupBuilding import system as bs
from MPC.mpc_controller import choose_best_action_horizon_1, apply_module_actions

# ==========================================================
# Simulation parameters
# ==========================================================

deltaTime = 3600
totalHours = 24

stepHours = deltaTime / 3600
totalSteps = int(totalHours / stepHours)

capacityPenaltyWeight = 100
qosPenaltyWeight = 50

# ==========================================================
# History
# ==========================================================

history = []

cpuViolations = 0
maxICUCpu = 0
maxICUMem = 0
maxICUNet = 0
maxICUStor = 0

# ==========================================================
# Initial state
# ==========================================================

print()
print("==========================================================")
print("BUILDING MPC - 24 HOUR SIMULATION")
print("==========================================================")

print(f"Initial ICU CPU:  {bs.ICUCpu():.6f}")
print(f"Initial ICU MEM:  {bs.ICUMem():.6f}")
print(f"Initial ICU NET:  {bs.ICUNet():.6f}")
print(f"Initial ICU STOR: {bs.ICUSto():.6f}")
print()

# ==========================================================
# Simulation
# ==========================================================

for step in range(totalSteps):

    hour = step * stepHours

    print("----------------------------------------------------------")
    print(f"STEP {step + 1}/{totalSteps} - Hour {hour:.0f}")
    print("----------------------------------------------------------")

    # ------------------------------------------------------
    # MPC decision
    # ------------------------------------------------------
    print("analyzing decision")
    decision = choose_best_action_horizon_1(system=bs, deltaTime=deltaTime, hour=hour,
        capacityPenaltyWeight=capacityPenaltyWeight, qosPenaltyWeight=qosPenaltyWeight)
    print("decision made.")

    moduleActions = decision["bestModuleActions"]

    # ------------------------------------------------------
    # Apply selected actions
    # ------------------------------------------------------

    apply_module_actions(system=bs, moduleActions=moduleActions)
    print("actions applied")

    # ------------------------------------------------------
    # Advance system
    # ------------------------------------------------------

    state, gsi = bs.step(deltaTime)
    print("advancing system")

    # ------------------------------------------------------
    # Raw metrics
    # ------------------------------------------------------

    rawState = bs.calculateRawState(deltaTime)

    ICUcpu = rawState["ICU_cpu"]
    ICUmem = rawState["ICU_mem"]
    ICUnet = rawState["ICU_net"]
    ICUstor = rawState["ICU_stor"]

    maxICUCpu = max(maxICUCpu, ICUcpu)
    maxICUMem = max(maxICUMem, ICUmem)
    maxICUNet = max(maxICUNet, ICUnet)
    maxICUStor = max(maxICUStor, ICUstor)

    if ICUcpu > 1:
        cpuViolations += 1

    # ------------------------------------------------------
    # Store history
    # ------------------------------------------------------

    history.append({"step": step, "hour": hour, "GSI": gsi, "ICU_cpu": ICUcpu, "ICU_mem": ICUmem, "ICU_net": ICUnet,
        "ICU_stor": ICUstor, "moduleActions": moduleActions})

    # ------------------------------------------------------
    # Print step results
    # ------------------------------------------------------

    print(f"GSI:      {gsi:.6f}")
    print(f"ICU CPU:  {ICUcpu:.6f}")
    print(f"ICU MEM:  {ICUmem:.6f}")
    print(f"ICU NET:  {ICUnet:.6f}")
    print(f"ICU STOR: {ICUstor:.6f}")

    if ICUcpu > 1:
        print("WARNING: CPU CAPACITY VIOLATION")

    print()

    print("Selected actions:")

    for moduleId, actionName in moduleActions.items():
        print(f"  {moduleId}: {actionName}")

    print()

# ==========================================================
# Final summary
# ==========================================================

meanGSI = sum(item["GSI"] for item in history) / len(history)

meanICUCpu = sum(item["ICU_cpu"] for item in history) / len(history)
meanICUMem = sum(item["ICU_mem"] for item in history) / len(history)
meanICUNet = sum(item["ICU_net"] for item in history) / len(history)
meanICUStor = sum(item["ICU_stor"] for item in history) / len(history)

print()
print("==========================================================")
print("24 HOUR SUMMARY")
print("==========================================================")

print(f"Mean GSI:      {meanGSI:.6f}")
print()

print(f"Mean ICU CPU:  {meanICUCpu:.6f}")
print(f"Max ICU CPU:   {maxICUCpu:.6f}")
print(f"CPU violations (>1): {cpuViolations}")
print()

print(f"Mean ICU MEM:  {meanICUMem:.6f}")
print(f"Max ICU MEM:   {maxICUMem:.6f}")
print()

print(f"Mean ICU NET:  {meanICUNet:.6f}")
print(f"Max ICU NET:   {maxICUNet:.6f}")
print()

print(f"Mean ICU STOR: {meanICUStor:.6f}")
print(f"Max ICU STOR:  {maxICUStor:.6f}")

print()
print("Final used storage:", bs.usedStorage)

print("==========================================================")
