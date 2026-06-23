# validate_structure_v2.py

from validation_setup_v2 import create_base_system


def main():
    print("=== STRUCTURE VALIDATION V2 ===")

    system, refs = create_base_system()

    assert len(system.modules) == 2
    assert len(system.sharedDevices) == 2
    assert "A" in system.modules
    assert "B" in system.modules
    assert "shared_ap" in system.sharedDevices
    assert "shared_server" in system.sharedDevices

    assert len(refs["module_a"].getAllModuleDevices()) == 1
    assert len(refs["module_b"].getAllModuleDevices()) == 1

    assert refs["co2_group"].deviceType.category == "dev"
    assert refs["temp_group"].deviceType.category == "dev"
    assert refs["shared_ap"].deviceType.category == "net"
    assert refs["shared_server"].deviceType.category == "sys"

    assert system.NECmax > system.NECmin
    assert system.CEmax > system.CEmin
    assert system.GHGmax > system.GHGmin
    assert system.WCImax > system.WCImin
    assert system.EWmax > system.EWmin
    assert system.PUEmax > 1

    raw = system.calculateRawState()
    state = system.calculateNormalizedState()
    gsi = system.calculateGSI(state)

    assert raw["NEC"] > 0
    assert raw["CE"] > 0
    assert raw["PUE"] > 1
    assert raw["WCI"] > 0
    assert raw["GHG"] > 0
    assert raw["EW"] > 0
    assert 0 <= raw["EDE"] <= 1

    for metric, value in state.items():
        assert 0 <= value <= 1, f"{metric} outside [0, 1]: {value}"

    assert 0 <= gsi <= 1
    assert system.usedStorage < system.StoPC()

    print("Raw state:", raw)
    print("Normalized state:", state)
    print("GSI:", gsi)
    print("=== STRUCTURE VALIDATION PASSED ===")


if __name__ == "__main__":
    main()
