from Experiments.Control_Experiments.Building import BuildingWithoutControl, BuildingH1
from Experiments.Control_Experiments.Lab import GSIWithoutControl, LabH1

import matplotlib.pyplot as plt
import csv
def save_gsi_csv(filename, hours, gsi_values):
    if len(hours) != len(gsi_values):
        raise ValueError("Las horas y los valores de GSI deben tener igual longitud")

    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["hour", "gsi"])
        writer.writerows(zip(hours, gsi_values))

def main():

    print("Running Lab Without Control")

    hours1, gsiLab1 = GSIWithoutControl.main()

    print("Completed Lab Without Control")
    print("Saving data")
    save_gsi_csv("LabWC.csv", hours1, gsiLab1)
    print("Data saved")

    print("Running Lab With H1")

    hours2, gsiLab2 = LabH1.main()

    print("Completed Lab With H1")

    print("Saving data")
    save_gsi_csv("LabH1.csv", hours2, gsiLab2)
    print("Data saved")

    print("Creating Plot")

    plt.figure(figsize=(14, 6))

    plt.plot(
        hours1, gsiLab1,
        color="blue",
        linewidth=1.2,
        label="GSI without control"
    )

    plt.plot(
        hours2, gsiLab2,
        color="red",
        linewidth=1.2,
        label="GSI H1"
    )

    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    #plt.title("Building — GSI without control vs H1")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig("Lab_GSI_WithoutControl_vs_H1.png", dpi=300)
    print("Completed Plot")
    plt.close()



    print("Running Building Without Control")
    hours, gsi1 = BuildingWithoutControl.main()
    print("Completed Building Without Control")
    print("Saving data")
    save_gsi_csv("BuildWC.csv", hours, gsi1)
    print("Data saved")

    print("Running Building With H1")
    gsi2 = BuildingH1.main()
    print("Completed Building With H1")

    hours_h1 = [
        step * BuildingH1.DELTA_TIME / 3600
        for step in range(len(gsi2))
    ]
    print("Saving data")
    save_gsi_csv("BuildH1.csv", hours_h1, gsi2)
    print("Data saved")

    print("Creating Plot")



    plt.figure(figsize=(14, 6))

    plt.plot(
        hours, gsi1,
        color="blue",
        linewidth=1.2,
        label="GSI without control"
    )

    plt.plot(
        hours_h1, gsi2,
        color="red",
        linewidth=1.2,
        label="GSI H1"
    )

    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    #plt.title("Building — GSI without control vs H1")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig("Building_GSI_WithoutControl_vs_H1.png", dpi=300)
    #plt.show()

    print("Completed Plot")
    plt.close()




if __name__ == "__main__":
    main()