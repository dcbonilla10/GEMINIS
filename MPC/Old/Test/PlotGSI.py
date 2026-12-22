from Experiments.setupLab import createSystem
from MPC.mpc_simulation import run_mpc_horizon_1_simulation
import matplotlib.pyplot as plt

def main():


    deltaTime = 3600       # 1 hour
    totalHours = 851

    capacityPenaltyWeight = 100
    qosPenaltyWeight = 50


    system = createSystem(deltaTime)


    hours = []
    wci = []

    nec = []

    ghg = []

    pue = []

    ew = []

    ede = []

    icu_net = []
    icu_cpu = []
    icu_mem = []
    icu_stor = []

    wci_norm = []
    nec_norm = []
    ghg_norm = []
    pue_norm = []
    ew_norm = []
    ede_norm = []

    icu_net_norm = []
    icu_cpu_norm = []
    icu_mem_norm = []
    icu_stor_norm = []

    gsi_values = []

    history = run_mpc_horizon_1_simulation(
        system=system,
        deltaTime=deltaTime,
        totalHours=totalHours,
        capacityPenaltyWeight=capacityPenaltyWeight,
        qosPenaltyWeight=qosPenaltyWeight
    )


    for row in history:
        hours.append(row['hour'])
        wci.append(row['WCI'])
        nec.append(row['NEC'])
        ghg.append(row['GHG'])
        pue.append(row['PUE'])
        ew.append(row['EW'])
        ede.append(row['EDE'])

        icu_net.append(row['ICU_net'])
        icu_cpu.append(row['ICU_cpu'])
        icu_mem.append(row['ICU_mem'])
        icu_stor.append(row['ICU_stor'])

        wci_norm.append(row['WCINorm'])
        nec_norm.append(row['NECNorm'])
        ghg_norm.append(row['GHGNorm'])
        pue_norm.append(row['PUENorm'])
        ew_norm.append(row['EWNorm'])
        ede_norm.append(row['EDENorm'])

        icu_net_norm.append(row['ICU_netNorm'])
        icu_cpu_norm.append(row['ICU_cpuNorm'])
        icu_mem_norm.append(row['ICU_memNorm'])
        icu_stor_norm.append(row['ICU_storNorm'])

        gsi_values.append(row['gsi'])


    plt.figure(figsize=(12, 5))
    plt.plot(hours, gsi_values, label="GSI")
    plt.xlabel("Time (hours)")
    plt.ylabel("GSI")
    plt.title("MPC GSI evolution")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.savefig('Plots/MPC_GSI.png')
    #plt.show()
    plt.close()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, wci, label="WCI")
    #plt.plot(hours, nec, label="NEC")
    plt.plot(hours, pue, label="PUE")
    plt.plot(hours, ghg, label="GHG")
    #plt.plot(hours, ew, label="EW")
    plt.plot(hours, ede, label="EDE")
    plt.xlabel("Time (hours)")
    plt.ylabel("Raw Metrics")
    plt.title("MPC Dynamic metrics evolution")
    plt.grid(True)
    #plt.ylim(0, 2)
    plt.legend()
    plt.savefig('Plots/MetricsMpc.png')
    #plt.show()
    plt.close()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, icu_net, label="ICU NET")
    plt.plot(hours, icu_cpu, label="ICU CPU")
    plt.plot(hours, icu_mem, label="ICU MEM")
    plt.plot(hours, icu_stor, label="ICU STOR")
    plt.xlabel("Time (hours)")
    plt.ylabel("Raw ICUs")
    plt.title("Dynamic ICUs evolution MPC")
    plt.grid(True)
    plt.ylim(0, 1)
    plt.legend()
    plt.savefig('Plots/ICUsMPC.png')
    #plt.show()
    plt.close()

    plt.figure(figsize=(12, 5))
    plt.plot(hours, wci_norm, label="WCI")
    plt.plot(hours, nec_norm, label="NEC")
    plt.plot(hours, pue_norm, label="PUE")
    plt.plot(hours, ghg_norm, label="GHG")
    plt.plot(hours, ew_norm, label="EW")
    plt.plot(hours, ede_norm, label="EDE")
    plt.plot(hours, icu_net_norm,label="ICU NET")
    plt.plot(hours, icu_cpu_norm,label="ICU CPU")
    plt.plot(hours, icu_mem_norm,label="ICU MEM")
    plt.plot(hours, icu_stor_norm, label="ICU STOR")
    plt.xlabel("Time (hours)")
    plt.ylabel("Normalized Metrics")
    plt.title("Dynamic normalized metrics evolution MPC")
    plt.ylim(0, 1)
    plt.grid(True)
    plt.legend()
    plt.savefig('Plots/NormStateMPC.png')
    #plt.show()
    plt.close()


    return gsi_values

if __name__ == "__main__":
    main()