import random


class EpsilonGreedyBandit:

    def __init__(self, epsilon=0.10, alpha=0.10, seed=42):

        if not 0 <= epsilon <= 1:
            raise ValueError("epsilon must be between 0 and 1")

        if not 0 < alpha <= 1:
            raise ValueError("alpha must be in (0, 1]")

        self.epsilon = epsilon
        self.alpha = alpha

        self.Q = {}
        self.N = {}

        self.rng = random.Random(seed)

    # ======================================================
    # Ensure an arm exists in memory
    # ======================================================

    def register_arm(self, armKey):

        if armKey not in self.Q:
            self.Q[armKey] = 0.0
            self.N[armKey] = 0

    # ======================================================
    # Register all currently valid arms
    # ======================================================

    def register_arms(self, validArmKeys):

        for armKey in validArmKeys:
            self.register_arm(armKey)

    # ======================================================
    # Select an arm
    # ======================================================

    def select_arm(self, validArmKeys):

        if not validArmKeys:
            raise ValueError("validArmKeys cannot be empty")

        self.register_arms(validArmKeys)

        # ======================================================
        # 1. INITIAL EXPLORATION
        #
        # Any valid arm that has never been tested receives
        # priority over already-known arms.
        # ======================================================

        print("generating unvisited arms")
        unvisitedArms = [armKey for armKey in validArmKeys if self.N[armKey] == 0]

        if unvisitedArms:
            selectedArm = (self.rng.choice(unvisitedArms))

            selectionType = ("initial_exploration")

            return (selectedArm, selectionType)

        # ======================================================
        # 2. EPSILON-GREEDY AFTER ALL VALID ARMS WERE VISITED
        # ======================================================

        if self.rng.random() < self.epsilon:

            selectedArm = (self.rng.choice(validArmKeys))

            selectionType = ("exploration")

        else:

            bestValue = max(self.Q[armKey] for armKey in validArmKeys)

            bestArms = [armKey for armKey in validArmKeys if self.Q[armKey] == bestValue]

            selectedArm = (self.rng.choice(bestArms))

            selectionType = ("exploitation")

        return (selectedArm, selectionType)

        # --------------------------------------------------
        # Exploration
        # --------------------------------------------------

        if self.rng.random() < self.epsilon:

            selectedArm = (self.rng.choice(validArmKeys))

            selectionType = ("exploration")

        # --------------------------------------------------
        # Exploitation
        # --------------------------------------------------

        else:

            bestValue = max(self.Q[armKey] for armKey in validArmKeys)

            bestArms = [armKey

                for armKey in validArmKeys

                if self.Q[armKey] == bestValue]

            # Random tie-breaking
            selectedArm = (self.rng.choice(bestArms))

            selectionType = ("exploitation")

        return (selectedArm, selectionType)

    # ======================================================
    # Update estimated reward
    # ======================================================

    def update(self, armKey, reward):

        self.register_arm(armKey)

        self.N[armKey] += 1

        oldValue = (self.Q[armKey])

        newValue = (oldValue + self.alpha * (reward - oldValue))

        self.Q[armKey] = (newValue)

        return {"oldValue": oldValue,

            "reward": reward,

            "newValue": newValue,

            "count": self.N[armKey]}

    # ======================================================
    # Get estimated reward
    # ======================================================

    def get_value(self, armKey):

        self.register_arm(armKey)

        return (self.Q[armKey])

    # ======================================================
    # Get visit count
    # ======================================================

    def get_count(self, armKey):

        self.register_arm(armKey)

        return (self.N[armKey])

    # ======================================================
    # Get best currently known valid arm
    # ======================================================

    def get_best_arm(self, validArmKeys):

        if not validArmKeys:
            raise ValueError("validArmKeys cannot be empty")

        self.register_arms(validArmKeys)

        bestValue = max(self.Q[armKey] for armKey in validArmKeys)

        bestArms = [armKey

            for armKey in validArmKeys

            if self.Q[armKey] == bestValue]

        selectedArm = (self.rng.choice(bestArms))

        return (selectedArm, bestValue)

    # ======================================================
    # Summary
    # ======================================================

    def get_arm_statistics(self):

        statistics = []

        for armKey in self.Q:
            statistics.append({"armKey": armKey,

                "estimatedReward": self.Q[armKey],

                "count": self.N[armKey]})

        statistics.sort(key=lambda item: item["estimatedReward"], reverse=True)

        return statistics
