"""Dendrogram: ten cheeses clustered by five taste scores; branch height is the distance at which groups merge."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

names = ["Brie", "Camembert", "Cheddar", "Gouda", "Edam", "Parmesan", "Pecorino", "Feta", "Halloumi", "Stilton"]
scores = np.array([[2, 8, 3, 2, 7], [3, 8, 3, 3, 7], [6, 3, 7, 5, 4], [5, 4, 6, 4, 5], [4, 4, 6, 3, 5],                # sharp, soft, firm, salty, creamy
                   [8, 1, 9, 7, 2], [9, 1, 9, 8, 2], [6, 5, 3, 9, 4], [3, 3, 7, 8, 3], [9, 6, 4, 7, 6]], dtype=float)

clusters = {i: [i] for i in range(len(names))}                                 # agglomerative clustering, average linkage
height = {i: 0.0 for i in clusters}
children, nxt = {}, len(names)
while len(clusters) > 1:
    keys = list(clusters)
    best = min(((np.mean([np.linalg.norm(scores[a] - scores[b]) for a in clusters[p] for b in clusters[q]]), p, q)
                for i, p in enumerate(keys) for q in keys[i + 1:]), key=lambda t: t[0])
    d, p, q = best
    clusters[nxt] = clusters.pop(p) + clusters.pop(q)
    children[nxt], height[nxt] = (p, q), d
    nxt += 1
root = nxt - 1
order = clusters[root]                                                         # leaf order follows the merges
xpos = {leaf: i for i, leaf in enumerate(order)}

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)


def draw(node):
    if node not in children:
        return xpos[node]
    a, b = children[node]
    xa, xb = draw(a), draw(b)
    ax.plot([xa, xa, xb, xb], [height[a], height[node], height[node], height[b]], color="#2a78d6", linewidth=1.6)
    return (xa + xb) / 2


draw(root)
ax.set_xticks(range(len(order)), [names[i] for i in order], rotation=35, ha="right")
ax.set_ylabel("distance when merged")
ax.spines[["top", "right", "bottom"]].set_visible(False)
ax.tick_params(axis="x", length=0)
ax.grid(axis="y", alpha=0.3)
ax.set_title("Brie pairs with Camembert, Parmesan with Pecorino", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("dendrogram.png"); print("wrote dendrogram.png")
