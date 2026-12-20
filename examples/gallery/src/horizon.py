"""Horizon chart: six sensors' deviations from normal, each folded into three bands of darkening colour."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(11)
t = np.arange(120)
names = ["Kitchen", "Hall", "Office", "Bedroom", "Garage", "Attic"]
BANDS, H = 3, 2.0                      # three bands, each H degrees tall
POS = ["#c6dbef", "#6baed6", "#2171b5"]
NEG = ["#fcbba1", "#fb6a4a", "#cb181d"]

fig, axes = plt.subplots(len(names), 1, figsize=(7.2, 4.2), dpi=100, sharex=True)
for k, (ax, name) in enumerate(zip(axes, names)):
    y = 2.6 * np.sin(t / (9 + 2 * k) + k) + np.cumsum(rng.normal(0, 0.25, t.size))
    y = np.clip(y, -BANDS * H, BANDS * H)
    for b in range(BANDS):               # band b shows the part of |y| between b*H and (b+1)*H, drawn from 0 to H
        ax.fill_between(t, 0, np.clip(y - b * H, 0, H), color=POS[b], linewidth=0)
        ax.fill_between(t, 0, np.clip(-y - b * H, 0, H), color=NEG[b], linewidth=0)
    ax.set_ylim(0, H)
    ax.set_yticks([])
    ax.set_ylabel(name, rotation=0, ha="right", va="center", fontsize=9)
    ax.spines[["top", "right", "left"]].set_visible(False)
axes[-1].set_xlabel("hours")
axes[0].set_title("Deviation from normal temperature: blue above, red below, darker is further",
                  fontsize=11, fontweight="bold", loc="left")
fig.tight_layout(h_pad=0.2)
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("horizon.png"); print("wrote horizon.png")
