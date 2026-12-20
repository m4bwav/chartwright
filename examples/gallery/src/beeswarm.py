"""Beeswarm: 150 runners' finish times in three age groups, every runner a dot that steps aside for its neighbours."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(3)
groups = {"Under 30": rng.normal(52, 6, 50), "30 to 49": rng.normal(56, 7, 50), "50 and over": rng.normal(63, 8, 50)}
PALETTE = ["#0072B2", "#E69F00", "#009E73"]
R = 0.9                                     # dot diameter in minutes on the value axis
STEP = 0.045                                # sideways step, in category units


def swarm(values):
    """Place each point at its value; shift it sideways by the smallest offset that clears the points already placed."""
    placed, offsets = [], []
    for v in sorted(values):
        k = 0
        while True:
            dx = ((k + 1) // 2) * STEP * (1 if k % 2 else -1)
            if all((v - pv) ** 2 + ((dx - px) / STEP * R) ** 2 >= R ** 2 for pv, px in placed):
                break
            k += 1
        placed.append((v, dx)); offsets.append(dx)
    return sorted(values), offsets


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for i, (name, values) in enumerate(groups.items()):
    ys, dxs = swarm(list(values))
    ax.scatter([i + d for d in dxs], ys, s=22, color=PALETTE[i], linewidth=0)
    ax.hlines(np.median(values), i - 0.3, i + 0.3, color="#222", linewidth=1.5)
ax.set_xticks(range(len(groups)), list(groups))
ax.set_ylabel("finish time for 10 km (minutes)")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", alpha=0.3)
ax.set_title("Older runners are slower and more spread out (line = median)", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("beeswarm.png"); print("wrote beeswarm.png")
