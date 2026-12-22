from Experiments import GSIWithoutControl, GSISleep, GSIActive, GSIIdle, DaycycleControlChange, ControlChange, DemandControlChange
from MPC import PlotGSI
import pandas as pd
import matplotlib.pyplot as plt

def main():
    data = []
    files = ["GSIWithoutControl", "GSIActive", "GSIIdle", "GSISleep", "ControlChange", "DaycycleControlChange", "DemandControlChange", "PlotGSI"]
    value = []
    print("Average GSI of different scenarios")
    print("__________________________________")
    value = GSIWithoutControl.main()
    data.append(value)
    print("__________________________________")
 #   print("Without Control: ", value)
    value = GSIActive.main()
    data.append(value)
    print("__________________________________")
 #   print("Always active: ", value)
    value = GSIIdle.main()
    data.append(value)
    print("__________________________________")
 #   print("Always idle: ", value)
    value = GSISleep.main()
    data.append(value)
    print("__________________________________")
 #   print("Always sleep: ", value)
    value = ControlChange.main()
    data.append(value)
    print("__________________________________")
 #   print("Change after 284h: ", value)
    value = DaycycleControlChange.main()
    data.append(value)
    print("__________________________________")
 #   print("DayCycle Change: ", value)
    value = DemandControlChange.main()
    data.append(value)
    print("____La pesada se viene____________")
    #   print("Demand Control Change: ", value)
    value = PlotGSI.main()
    data.append(value)
    #   print("Demand Control Change: ", value)
    print("_______________END________________")


 #   data = {'Scenario': files, 'Av GSI': gsi}

 #   df = pd.DataFrame(data)
 #   df.plot(kind='bar', x='Scenario', y='Av GSI', legend=False)
   #plt.figure(figsize=(8, 6))
    plt.ylabel("GSI Comparison")
    plt.xlabel("Scenario")
    plt.title("Average GSI of Different Scenarios")
    plt.boxplot(data, tick_labels=["Without Control", "Active", "Idle", "Sleep", "Control Change", "DaycycleControlChange", "DemandControlChange", "MPC"])

#    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.grid(True)
   # plt.ylim(0, 0.6)
    plt.savefig('Plots/GSIComparison.png')
    plt.show()
    plt.close()

if __name__ == "__main__":
    main()