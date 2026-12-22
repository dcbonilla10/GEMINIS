import csv
import statistics
import matplotlib.pyplot as plt


def load_gsi_csv(filename):
    hours = []
    gsi_values = []

    with open(filename, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            hours.append(float(row["hour"]))
            gsi_values.append(float(row["gsi"]))

    return hours, gsi_values


def main():
    hours_without, gsi_without = load_gsi_csv("LabWC.csv")
    hours_h1, gsi_h1 = load_gsi_csv("LabH1.csv")
#  hours3, gsiBuild_without = load_gsi_csv("BuildWC.csv")
#  hours4, gsiBuild_h1 = load_gsi_csv("BuildH1.csv")
    data = [gsi_without, gsi_h1]
   #    data2 = []
    plt.figure(figsize=(8, 6))
    plt.ylabel("GSI")
    plt.boxplot(data, tick_labels=["Without Control", "GEMINIS MPC H1"], showmeans=True)

    for i, values in enumerate(data, start=1):
        plt.text(
            i-0.3, 9*max(values)/10,
            f"Max: {max(values):.4f}\n"
            f"Min: {min(values):.4f}\n"
            f"Med: {statistics.median(values):.4f}\n"
            f"Mean: {statistics.mean(values):.4f}",
            ha="center",
            va="bottom",
            fontsize=9
        )

    plt.tight_layout()
    plt.grid(True)
    plt.savefig('Boxplot_LabGSIComparison.png')
    #plt.show()
    plt.close()

#     plt.figure(figsize=(8, 6))
#     plt.ylabel("GSI")
# #    plt.xlabel("Scenario")
#     plt.boxplot(data2, tick_labels=["Without Control", "GEMINIS MPC H1"], showmeans=True)
#     for i, values in enumerate(data2, start=1):
#         plt.text(
# #            i, max(values),
#             i-0.3, 9*max(values)/10,
#             f"Max: {max(values):.4f}\n"
#             f"Min: {min(values):.4f}\n"
#             f"Med: {statistics.median(values):.4f}\n"
#             f"Mean: {statistics.mean(values):.4f}",
#             ha="center",
#             va="bottom",
#             fontsize=9
#         )
#     plt.tight_layout()
#     plt.grid(True)
#     plt.savefig('Boxplot_BuildGSIComparison.png')
#     #plt.show()
#     plt.close()

if __name__ == "__main__":
    main()