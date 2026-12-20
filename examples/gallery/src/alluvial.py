"""Alluvial diagram: how 1,000 voters moved between three parties across three elections."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

stages = ["2018", "2022", "2026"]
parties = ["Red", "Blue", "Green"]
PALETTE = {"Red": "#D55E00", "Blue": "#0072B2", "Green": "#009E73"}
paths = {("Red", "Red", "Red"): 290, ("Red", "Red", "Green"): 60, ("Red", "Blue", "Blue"): 70, ("Blue", "Blue", "Blue"): 280,
         ("Blue", "Blue", "Green"): 50, ("Blue", "Green", "Green"): 60, ("Green", "Green", "Green"): 110, ("Green", "Red", "Red"): 30,
         ("Red", "Green", "Green"): 50}                                             # voters who followed each path
GAP, TOTAL = 60, sum(paths.values())
xs = np.linspace(0, 1, 50)
ease = 3 * xs ** 2 - 2 * xs ** 3

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
tops = []
for k in range(len(stages)):                                                        # stacked blocks per stage
    y, stage_top = 0.0, {}
    for p in parties:
        size = sum(v for path, v in paths.items() if path[k] == p)
        stage_top[p] = y
        ax.add_patch(plt.Rectangle((k - 0.04, y), 0.08, size, color=PALETTE[p], zorder=3))
        ax.text(k, y + size / 2, f"{size}", ha="center", va="center", fontsize=8, color="white", fontweight="bold", zorder=4)
        y += size + GAP
    tops.append(stage_top)
cursor = [dict(t) for t in tops]
for path, v in sorted(paths.items(), key=lambda kv: [parties.index(p) for p in kv[0]]):
    for k in range(len(stages) - 1):                                                # one ribbon per path per gap, coloured by first party
        a, b = cursor[k][path[k]], cursor[k + 1][path[k + 1]]
        if k == 0:
            cursor[0][path[0]] += v
        x = k + 0.04 + 0.92 * xs
        ax.fill_between(x, a + (b - a) * ease, a + v + (b - a) * ease, color=PALETTE[path[0]], alpha=0.4, linewidth=0)
    for k in range(1, len(stages)):
        cursor[k][path[k]] += v
ax.set_xticks(range(len(stages)), stages)
ax.set_yticks([])
ax.invert_yaxis()
ax.tick_params(axis="x", length=0, labelsize=10)
ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=p) for p, c in PALETTE.items()], loc="center left", bbox_to_anchor=(1.0, 0.5),
          frameon=False, title="2018 vote")
ax.set_title("Green doubled by 2026, mostly with former Red and Blue voters", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("alluvial.png"); print("wrote alluvial.png")
