"""Tree diagram: a small company's reporting lines, drawn left to right."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

tree = ("CEO", [("Product", [("Design", []), ("Research", [])]), ("Engineering", [("Web", []), ("Mobile", []), ("Data", [])]),
                ("Sales", [("Accounts", []), ("Partners", [])])])
pos, edges, leaf = {}, [], [0]


def layout(node, depth, path):
    """Leaves take the next free row; a parent sits at the mean row of its children."""
    name, kids = node
    key = path + "/" + name
    if not kids:
        y = leaf[0]; leaf[0] += 1
    else:
        ys = []
        for k in kids:
            ys.append(layout(k, depth + 1, key)); edges.append((key, key + "/" + k[0]))
        y = sum(ys) / len(ys)
    pos[key] = (depth, y)
    return y


layout(tree, 0, "")
fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for a, b in edges:
    (x0, y0), (x1, y1) = pos[a], pos[b]
    mid = (x0 + x1) / 2
    ax.plot([x0, mid, mid, x1], [y0, y0, y1, y1], color="#8a8a8a", linewidth=1.2, zorder=1)
for key, (x, y) in pos.items():
    ax.text(x, y, key.rsplit("/", 1)[-1], ha="center", va="center", fontsize=9.5, zorder=2,
            bbox={"boxstyle": "round,pad=0.35", "facecolor": "#e8f1fb" if x else "#2a78d6", "edgecolor": "#2a78d6"},
            color="#222" if x else "white")
ax.set_xlim(-0.3, 2.35); ax.set_ylim(leaf[0] - 0.4, -0.6); ax.axis("off")
ax.set_title("Three departments and seven teams report to the CEO", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("tree.png"); print("wrote tree.png")
