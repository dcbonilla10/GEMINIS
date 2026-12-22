from MPC.mpc_controller import generate_valid_module_action_combinations


# ==========================================================
# Get QoS-valid arms
# ==========================================================

def get_valid_arms(system, hour, deltaTime):
    validArmsGenerator = generate_valid_module_action_combinations(system=system, hour=hour, deltaTime=deltaTime)

    validArms = list(validArmsGenerator)

    return validArms


# ==========================================================
# Convert arm dictionary to hashable key
# ==========================================================

def arm_to_key(arm):

    if not isinstance(arm, dict):
        raise TypeError("arm must be a dictionary")

    return tuple(sorted(arm.items()))


# ==========================================================
# Convert hashable key back to action dictionary
# ==========================================================

def key_to_arm(armKey):
    return dict(armKey)


# ==========================================================
# Generate hashable valid arms
# ==========================================================

def get_valid_arm_keys(system, hour, deltaTime):
    print("Getting valid arms...")
    validArms = (get_valid_arms(system=system, hour=hour, deltaTime=deltaTime))
    print("valid arms obtained...")
    return [arm_to_key(arm) for arm in validArms]


# ==========================================================
# Utility
# ==========================================================

def print_valid_arms(system, hour, deltaTime, maxToPrint=None):
    validArms = (get_valid_arms(system=system, hour=hour, deltaTime=deltaTime))

    print()
    print("==========================================================")

    print(f"VALID MAB ARMS - HOUR {hour}")

    print("==========================================================")

    print(f"Number of valid arms: "
          f"{len(validArms)}")

    print()

    if maxToPrint is None:

        armsToPrint = (validArms)

    else:

        armsToPrint = (validArms[:maxToPrint])

    for index, arm in enumerate(armsToPrint):
        print(f"Arm {index}: "
              f"{arm}")

    if (maxToPrint is not None and len(validArms) > maxToPrint):
        print()
        print(f"... "
              f"{len(validArms) - maxToPrint} "
              f"additional arms not shown")
