"""Network diagram: 16 people in a club and who knows whom, laid out by a small spring simulation."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

edges = [(0, 1), (0, 2), (0, 3), (1, 2), (2, 3), (1, 3), (3, 4), (4, 5), (4, 6), (5, 6), (5, 7), (6, 7), (4, 7), (7, 8), (8, 9), (8, 10),
         (9, 10), (9, 11), (10, 11), (8, 11), (11, 12), (12, 13), (12, 14), (13, 14), (14, 15), (13, 15), (0, 15)]
n = 16
rng = np.random.default_rng(1)
pos = rng.uniform(-1, 1, (n, 2))
K = 0.45                                                                 # ideal edge length
for step in range(300):                                                  # Fruchterman-Reingold: all pairs repel, edges attract
    delta = pos[:, None, :] - pos[None, :, :]
    dist = np.maximum(np.linalg.norm(delta, axis=2), 0.01)
    move = (delta / dist[..., None] * (K * K / dist)[..., None]).sum(axis=1)
    for a, b in edges:
        d = pos[a] - pos[b]
        pull = d * np.linalg.norm(d) / K
        move[a] -= pull; move[b] += pull
    length = np.maximum(np.linalg.norm(move, axis=1), 1e-9)
    pos += move / length[:, None] * np.minimum(length, 0.1 * (1 - step / 300))[:, None]
degree = np.bincount(np.array(edges).ravel(), minlength=n)
bridge = {3, 4, 7, 8, 11, 12, 0, 15}                                     # people whose links join two groups

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for a, b in edges:
    ax.plot(*zip(pos[a], pos[b]), color="#9a9a9a", linewidth=1.2, zorder=1)
ax.scatter(pos[:, 0], pos[:, 1], s=60 + 45 * degree, color=["#D55E00" if i in bridge else "#2a78d6" for i in range(n)], edgecolor="white", zorder=2)
for i, (x, y) in enumerate(pos):
    ax.text(x, y, str(i + 1), ha="center", va="center", fontsize=7.5, color="white", fontweight="bold", zorder=3)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Four tight groups, joined by a few go-betweens (orange)", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("network.png"); print("wrote network.png")
