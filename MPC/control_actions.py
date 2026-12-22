CONTROL_ACTIONS = {"active_high": {"operationalState": "active", "alphaSR": 0.00, "alphaTR": 0.00},

    "active_mid": {"operationalState": "active", "alphaSR": 0.15, "alphaTR": 0.15},

    "active_low": {"operationalState": "active", "alphaSR": 0.33, "alphaTR": 0.33},

    "idle_high": {"operationalState": "idle", "alphaSR": 0.33, "alphaTR": 0.33},

    "idle_mid": {"operationalState": "idle", "alphaSR": 0.50, "alphaTR": 0.50},

    "idle_low": {"operationalState": "idle", "alphaSR": 0.66, "alphaTR": 0.66},

    "sleep": {"operationalState": "sleep", "alphaSR": 1.00, "alphaTR": 1.00}}


def get_action(action):
    if action not in CONTROL_ACTIONS:
        raise ValueError(f"Unknown control action: {action}")

    return CONTROL_ACTIONS[action]


def apply_action_to_system(system, actionName):
    action = get_action(actionName)

    operationalState = action["operationalState"]
    alphaSR = action["alphaSR"]
    alphaTR = action["alphaTR"]

    for module in system.modules.values():
        for moduleDevice in module.getAllModuleDevices():

            if moduleDevice.deviceType.category == "dev":
                moduleDevice.setControl(alphaSR=alphaSR, alphaTR=alphaTR, operationalState=operationalState)

            else:
                moduleDevice.setOperationalState(operationalState)

    for sharedDevice in system.sharedDevices.values():
        sharedDevice.setOperationalState(operationalState)


def apply_action_to_module(system, moduleId, actionName):
    action = get_action(actionName)
    operationalState = action["operationalState"]
    alphaSR = action["alphaSR"]
    alphaTR = action["alphaTR"]

    module = system.getModule(moduleId)
    for moduleDevice in module.getAllModuleDevices():
        if moduleDevice.deviceType.category == "dev":
            moduleDevice.setControl(alphaSR=alphaSR, alphaTR=alphaTR, operationalState=operationalState)

        else:
            moduleDevice.setOperationalState(operationalState)


def apply_module_actions(system, moduleActions):
    for moduleId, actionName in moduleActions.items():
        apply_action_to_module(system=system, moduleId=moduleId, actionName=actionName)
