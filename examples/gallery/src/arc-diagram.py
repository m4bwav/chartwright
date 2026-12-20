"""Arc diagram: ten characters of a play on one line, an arc for each pair that shares a scene."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc

names = ["Ada", "Bea", "Cleo", "Dev", "Esme", "Finn", "Gus", "Hana", "Ivo", "Jun"]
links = [("Ada", "Bea", 9), ("Ada", "Cleo", 6), ("Bea", "Cleo", 4), ("Ada", "Esme", 3), ("Cleo", "Dev", 5), ("Esme", "Finn", 7),
         ("Finn", "Gus", 8), ("Gus", "Hana", 2), ("Esme", "Gus", 4), ("Hana", "Ivo", 6), ("Ivo", "Jun", 5), ("Ada", "Jun", 2), ("Dev", "Hana", 1)]
pos = {n: i for i, n in enumerate(names)}
degree = {n: sum(w for a, b, w in links if n in (a, b)) for n in names}

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for a, b, w in links:
    x0, x1 = sorted((pos[a], pos[b]))
    span = x1 - x0                                                       # a half circle whose diameter is the distance between the two nodes
    ax.add_patch(Arc(((x0 + x1) / 2, 0), span, span, theta1=0, theta2=180, linewidth=0.6 + 0.55 * w, color="#2a78d6", alpha=0.55))
ax.scatter(range(len(names)), [0] * len(names), s=[25 + 9 * degree[n] for n in names], color="#222", zorder=3)
for n, i in pos.items():
    ax.text(i, -0.35, n, ha="center", va="top", fontsize=10)
ax.set_xlim(-0.6, len(names) - 0.4); ax.set_ylim(-0.9, 4.9); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Ada and Bea share the most scenes; Ada also links both ends of the cast", fontsize=11, fontweight="bold", loc="left")
ax.text(-0.5, -0.85, "line width = scenes shared; dot size = scenes with anyone", fontsize=8.5, color="#555")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("arc-diagram.png"); print("wrote arc-diagram.png")
