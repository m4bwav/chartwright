"""Icicle chart: a disk's folders as three rows of rectangles, each child sitting under its parent."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

tree = ("Disk", [("Photos", [("2024", 38), ("2025", 52), ("2026", 30)]), ("Video", [("Family", 95), ("Work", 25)]),
                 ("Music", [("Albums", 40), ("Playlists", 10)]), ("Documents", [("Work", 25), ("Taxes", 10)])])     # sizes in GB
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#CC79A7"]


def size(node):
    return node[1] if not isinstance(node[1], list) else sum(size(c) for c in node[1])


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
total = size(tree)
ax.add_patch(plt.Rectangle((0, 2), total, 1, facecolor="#555", edgecolor="white", linewidth=1.5))
ax.text(total / 2, 2.5, f"{tree[0]}: {total} GB", ha="center", va="center", color="white", fontweight="bold")
x = 0
for (name, kids), colour in zip(tree[1], PALETTE):
    w = size((name, kids))                                          # width = sum of the children's sizes
    ax.add_patch(plt.Rectangle((x, 1), w, 1, facecolor=colour, edgecolor="white", linewidth=1.5))
    ax.text(x + w / 2, 1.5, f"{name}\n{w} GB", ha="center", va="center", color="white", fontsize=8, fontweight="bold")
    cx = x
    for child, v in kids:
        ax.add_patch(plt.Rectangle((cx, 0), v, 1, facecolor=colour, alpha=0.55, edgecolor="white", linewidth=1.5))
        if v >= 20:
            ax.text(cx + v / 2, 0.5, f"{child}\n{v}", ha="center", va="center", fontsize=8)
        cx += v
    x += w
ax.set_xlim(0, total); ax.set_ylim(0, 3); ax.axis("off")
ax.set_title("Family video and photos fill most of the disk", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("icicle.png"); print("wrote icicle.png")
