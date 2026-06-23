# run_all_validations_v2.py

import subprocess
import sys


scripts = [
   # "validate_structure_v2.py",
    "validate_normalization_v2.py",
    "validate_monotonicity_v2.py",
    "validate_extreme_scenarios_v2.py",
    "validate_dynamic_simulation_v2.py",
    "validate_manual_control_v2.py",
    "validate_shared_infrastructure_control_v2.py",
    #"validate_heuristic_controller_v2.py",
]


def main():
    print("=== RUNNING ALL GEMINIS VALIDATIONS V2 ===")

    for script in scripts:
        print(f"\n--- Running {script} ---")
        result = subprocess.run([sys.executable, script])

        if result.returncode != 0:
            raise RuntimeError(f"{script} failed")

    print("\n=== ALL VALIDATIONS PASSED ===")


if __name__ == "__main__":
    main()
