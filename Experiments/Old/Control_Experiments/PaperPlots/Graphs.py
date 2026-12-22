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

    hours1, gsi1 = load_gsi_csv("BuildWC.csv")
    hours2, gsi2 = load_gsi_csv("BuildH1.csv")

    data2 = [gsi1, gsi2]

    #   #  plt.figure(figsize=(14, 6))
#     plt.ylabel("GSI")
#  #   plt.xlabel("Scenario")
#     plt.boxplot(data, tick_labels=["Without Control", "GEMINIS MPC H1"], showmeans=True)
#
#     for i, values in enumerate(data, start=1):
#         plt.text(
#             i, max(values),
#             f"Max: {max(values):.4f}\n"
#             f"Min: {min(values):.4f}\n"
#             f"Med: {statistics.median(values):.4f}\n"
#             f"Mean: {statistics.mean(values):.4f}",
#             ha="center",
#             va="bottom",
#             fontsize=9
#         )
#
#     plt.margins(y=0.25)
#     plt.tight_layout()
#     plt.grid(True)
#     plt.savefig('Boxplot_LabGSIComparison.png')
#     #plt.show()
#     plt.close()
#
#   #  plt.figure(figsize=(14, 6))
#     plt.ylabel("GSI")
# #    plt.xlabel("Scenario")
#     plt.boxplot(data2, tick_labels=["Without Control", "GEMINIS MPC H1"], showmeans=True)
#     for i, values in enumerate(data2, start=1):
#         plt.text(
#             i, max(values),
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

    plt.figure(figsize=(8, 2.5))

    plt.plot(
        hours1, gsi1,
        color="blue",
        linewidth=1.2,
        label="GSI without control"
    )

    plt.plot(
        hours2, gsi2,
        color="red",
        linewidth=1.2,
        label="GSI H1"
    )

    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    #plt.savefig("Building_GSI_WithoutControl_vs_H1Small.png", dpi=300)
    plt.show()

if __name__ == "__main__":
    main()