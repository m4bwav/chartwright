"""Sankey diagram: where a household's energy comes from and what it is used for, ribbon width for kWh."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

flows = [("Gas", "Heating", 9200), ("Gas", "Hot water", 2600), ("Gas", "Cooking", 500), ("Grid electricity", "Appliances", 2100),
         ("Grid electricity", "Lighting", 500), ("Grid electricity", "Hot water", 400), ("Solar panels", "Appliances", 900),
         ("Solar panels", "Car charging", 1300)]                                    # source, use, kWh a year
PALETTE = {"Gas": "#D55E00", "Grid electricity": "#0072B2", "Solar panels": "#E69F00"}
GAP, SCALE = 0.035, 1 / 23000                                                       # gap between nodes; height per kWh


def stack(names):
    """Give each node a vertical span whose height is its total flow."""
    y, out = 1.0, {}
    for n in names:
        h = sum(v for s, t, v in flows if n in (s, t)) * SCALE
        out[n] = [y - h, y]; y -= h + GAP
    return out


left = stack(list(dict.fromkeys(s for s, _, _ in flows)))
right = stack(list(dict.fromkeys(t for _, t, _ in flows)))
fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
used_l = {n: span[1] for n, span in left.items()}
used_r = {n: span[1] for n, span in right.items()}
xs = np.linspace(0, 1, 60)
ease = 3 * xs ** 2 - 2 * xs ** 3                                                    # smooth S-curve between the two sides
for s, t, v in flows:
    h = v * SCALE
    y0, y1 = used_l[s], used_r[t]
    ax.fill_between(0.03 + 0.94 * xs, y0 - h + (y1 - y0) * ease, y0 + (y1 - y0) * ease, color=PALETTE[s], alpha=0.45, linewidth=0)
    used_l[s] -= h; used_r[t] -= h
for n, (a, b) in left.items():
    ax.add_patch(plt.Rectangle((0, a), 0.03, b - a, color=PALETTE[n]))
    ax.text(-0.015, (a + b) / 2, f"{n}\n{round((b - a) / SCALE):,} kWh", ha="right", va="center", fontsize=9)
for n, (a, b) in right.items():
    ax.add_patch(plt.Rectangle((0.97, a), 0.03, b - a, color="#555"))
    ax.text(1.015, (a + b) / 2, f"{n}  {round((b - a) / SCALE):,}", ha="left", va="center", fontsize=9)
ax.set_xlim(-0.32, 1.32); ax.set_ylim(min(v[0] for v in right.values()) - 0.02, 1.02); ax.axis("off")
ax.set_title("Most of the energy is gas, and most of the gas heats the house", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("sankey.png"); print("wrote sankey.png")
