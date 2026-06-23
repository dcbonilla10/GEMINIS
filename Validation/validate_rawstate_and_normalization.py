# validate_normalization_v2.py

from validation_setup_v2 import create_base_system


def main():
    print("=== VALIDATION RAW STATE AND NORMALIZATION ===")

    system, _ = create_base_system()
    system.step(3600)
    raw = system.calculateRawState(3600)
    state = system.calculateNormalizedState(3600)
    for metric, value in state.items():
        assert 0 <= value <= 1, f"{metric} outside [0, 1]: {value}"

    gsi = system.calculateGSI(state)

    system.printSummary()
    print("Raw state:")
    print("WCI:", raw["WCI"])
    print("NEC:", raw["NEC"])
    print("PUE:", raw["PUE"])
    print("GHG:", raw["GHG"])
    print("EW:", raw["EW"])
    print("EDE:", raw["EDE"])
    print("ICU_net:", raw["ICU_net"])
    print("ICU_stor:", raw["ICU_stor"])
    print("ICU_mem:", raw["ICU_mem"])
    print("ICU_cpu:", raw["ICU_cpu"])
    print()
    print("Normalized state:")
    print("WCI:", state["WCI"])
    print("NEC:", state["NEC"])
    print("PUE:", state["PUE"])
    print("GHG:", state["GHG"])
    print("EW:", state["EW"])
    print("EDE:", state["EDE"])
    print("ICU_net:", state["ICU_net"])
    print("ICU_stor:", state["ICU_stor"])
    print("ICU_mem:", state["ICU_mem"])
    print("ICU_cpu:", state["ICU_cpu"])
    print()
    print("GSI:", gsi)


if __name__ == "__main__":
    main()
