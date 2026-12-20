"""Treemap: a household's monthly spending, one rectangle per item, grouped and coloured by category."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

spend = {"Housing": {"Rent": 1150, "Energy": 160, "Water": 45}, "Food": {"Groceries": 520, "Eating out": 210, "Coffee": 60},
         "Transport": {"Car": 280, "Rail": 120, "Bike": 25}, "Fun": {"Holidays": 230, "Streaming": 40, "Books": 35}}
PALETTE = {"Housing": "#0072B2", "Food": "#E69F00", "Transport": "#009E73", "Fun": "#CC79A7"}


def slice_and_dice(items, x, y, w, h):
    """Split the rectangle along its longer side, in proportion to each value (largest first)."""
    total, out = sum(v for _, v in items), []
    for name, v in sorted(items, key=lambda kv: -kv[1]):
        if w >= h:
            out.append((name, v, x, y, w * v / total, h)); x += w * v / total
        else:
            out.append((name, v, x, y, w, h * v / total)); y += h * v / total
    return out


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
groups = slice_and_dice([(g, sum(d.values())) for g, d in spend.items()], 0, 0, 100, 60)
for g, total, gx, gy, gw, gh in groups:
    for name, v, x, y, w, h in slice_and_dice(list(spend[g].items()), gx, gy, gw, gh):
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=PALETTE[g], edgecolor="white", linewidth=1.5))
        if w > 9 and h > 7:
            ax.text(x + 1, y + h - 1.2, f"{name}\n{v}", va="top", fontsize=8.5, color="white", fontweight="bold")
    ax.add_patch(plt.Rectangle((gx, gy), gw, gh, fill=False, edgecolor="white", linewidth=4))
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=g) for g, c in PALETTE.items()], loc="upper center",
          bbox_to_anchor=(0.5, -0.02), ncol=4, frameon=False, fontsize=9)
ax.set_xlim(0, 100); ax.set_ylim(0, 60); ax.axis("off")
ax.set_title("Rent alone is 40% of monthly spending", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("treemap.png"); print("wrote treemap.png")
