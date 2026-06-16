from validation_setup import create_test_system


def main():
    system = create_test_system()

    print("=== STRUCTURAL VALIDATION ===")
    print()

    system.printSummary()
    print()


    assert system.NECmin < system.NECmax
    assert system.GHGmin < system.GHGmax
    assert system.WCImin < system.WCImax
    assert system.EWmin < system.EWmax
    assert system.PUEmax > 1

    print("Structural validation passed.")


if __name__ == "__main__":
    main()