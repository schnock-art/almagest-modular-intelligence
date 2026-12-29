# SPDX-License-Identifier: MPL-2.0
"""Provider ranking over public contracts only."""

PROVIDERS = ("retained", "teacher", "school")
SIMPLE = ("cheap", "reliable", "priority", "efficiency")


def select(menu, budget, mode):
    choices = [
        k for k in PROVIDERS if menu[k]["available"] and menu[k]["price"] <= budget
    ]
    if mode in PROVIDERS:
        return mode if mode in choices else None
    if not choices:
        return None

    def score(k):
        p = menu[k]
        probability = p["estimate"]
        if mode == "priority":
            return -PROVIDERS.index(k)
        if mode == "cheap":
            return -p["price"]
        if mode == "reliable":
            return probability
        if mode == "efficiency":
            return probability / p["price"]
        if mode == "integrated":
            # Contract-specific reliability shrunk toward the public long-run rate.
            weight = p["support"] / (p["support"] + 2)
            posterior = weight * probability + (1 - weight) * p["history"]
            return posterior - 0.02 * p["price"] / budget
        if mode == "history":
            return p["history"]
        raise ValueError(mode)

    return max(choices, key=score)


def intervene(horizon, stable):
    return horizon > 1 and stable
