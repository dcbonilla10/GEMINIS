# validate_normalization_v2.py

from validation_setup_v2 import create_base_system


def main():
    print("=== NORMALIZATION VALIDATION V2 ===")

    system, _ = create_base_system()

    assert system.normalize(0, 0, 100) == 1
    assert system.normalize(100, 0, 100) == 0
    assert system.normalize(50, 0, 100) == 0.5
    assert system.normalize(-10, 0, 100) == 1
    assert system.normalize(110, 0, 100) == 0

    assert system.normalizePUE(1) == 1
    assert system.normalizePUE(system.PUEmax) == 0

    near_mu = system.normalizeICU(system.mu)
    low_icu = system.normalizeICU(0)
    high_icu = system.normalizeICU(1)

    assert abs(near_mu - 1) < 1e-9
    assert 0 <= low_icu <= 1
    assert 0 <= high_icu <= 1
    assert near_mu >= low_icu
    assert near_mu >= high_icu

    state = system.calculateNormalizedState(3600)
    for metric, value in state.items():
        assert 0 <= value <= 1, f"{metric} outside [0, 1]: {value}"

    print("Full normalized state:", state)
    print("=== NORMALIZATION VALIDATION PASSED ===")


if __name__ == "__main__":
    main()
