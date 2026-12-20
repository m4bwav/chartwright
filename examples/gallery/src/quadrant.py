"""Quadrant chart: twelve feature ideas placed by effort and by value, split into four named quadrants."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ideas = {"Dark mode": (2, 6), "Search": (4, 9), "Offline": (8, 8), "Export": (3, 7.5), "Themes": (3, 2.5), "Widgets": (7, 3),
         "Sharing": (5.5, 7), "Badges": (1.5, 1.5), "Sync": (9, 9), "Import": (6, 4), "Tags": (2.5, 4.4), "API": (8.5, 5.6)}
MID = 5                                                                 # the cut on both axes

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ax.axvline(MID, color="#8a8a8a", linewidth=1)
ax.axhline(MID, color="#8a8a8a", linewidth=1)
ax.fill_between([0, MID], MID, 10, color="#009E73", alpha=0.08)
for (x, y), label in (((0.15, 9.5), "Do first"), ((5.15, 9.5), "Plan"), ((0.15, 0.3), "Fill in"), ((5.15, 0.3), "Avoid")):
    ax.text(x, y, label, fontsize=10, color="#555", fontweight="bold", va="top" if y > MID else "bottom")
for name, (x, y) in ideas.items():
    ax.scatter(x, y, s=42, color="#009E73" if x < MID and y >= MID else "#2a78d6", zorder=3)
    ax.text(x + 0.14, y + 0.14, name, fontsize=8.5)
ax.set_xlim(0, 10); ax.set_ylim(0, 10)
ax.set_xlabel("effort (0 = trivial, 10 = months)")
ax.set_ylabel("value to users (0 to 10)")
ax.spines[["top", "right"]].set_visible(False)
ax.set_title("Search, export and dark mode are high value for low effort", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("quadrant.png"); print("wrote quadrant.png")
