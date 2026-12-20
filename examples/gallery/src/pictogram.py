"""Pictogram: pets per 100 households, one icon for every 5 households."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

UNIT = 5
pets = [("Dogs", 40, "#0072B2"), ("Cats", 30, "#E69F00"), ("Fish", 15, "#009E73"), ("Birds", 10, "#CC79A7")]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for row, (name, value, colour) in enumerate(pets):
    n = value // UNIT                      # icons = value / unit
    ax.scatter(range(n), [row] * n, s=520, marker="o", color=colour)
    ax.text(n - 0.35, row, f"{value}", va="center", ha="left", fontsize=10, fontweight="bold")
ax.set_yticks(range(len(pets)), [p[0] for p in pets])
ax.invert_yaxis()
ax.set_xlim(-0.7, 9.2)
ax.set_ylim(len(pets) - 0.4, -0.6)
ax.set_xticks([])
ax.tick_params(axis="y", length=0, labelsize=10)
ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
ax.text(-0.5, len(pets) - 0.45, f"Each circle is {UNIT} households in every 100", fontsize=9, color="#555")
ax.set_title("Dogs live in 40 of every 100 households", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("pictogram.png"); print("wrote pictogram.png")
