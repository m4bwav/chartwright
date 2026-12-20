"""Venn diagram: 200 survey respondents by which of two streaming services they use."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

only_a, both, only_b, neither = 62, 48, 55, 35

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ax.add_patch(plt.Circle((-1.0, 0), 1.9, facecolor="#0072B2", alpha=0.45, edgecolor="#0072B2"))
ax.add_patch(plt.Circle((1.0, 0), 1.9, facecolor="#E69F00", alpha=0.45, edgecolor="#E69F00"))
ax.text(-1.9, 0, f"{only_a}\nonly StreamOne", ha="center", va="center", fontsize=10)
ax.text(0, 0, f"{both}\nboth", ha="center", va="center", fontsize=10, fontweight="bold")
ax.text(1.9, 0, f"{only_b}\nonly ViewPlus", ha="center", va="center", fontsize=10)
ax.text(-1.0, 2.1, f"StreamOne: {only_a + both}", ha="center", fontsize=10, color="#0072B2", fontweight="bold")
ax.text(1.0, 2.1, f"ViewPlus: {only_b + both}", ha="center", fontsize=10, color="#b57a00", fontweight="bold")
ax.text(3.3, -1.9, f"{neither} use neither", ha="left", fontsize=9, color="#555")
ax.set_xlim(-3.6, 5.2); ax.set_ylim(-2.3, 2.6); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("About a quarter of respondents pay for both services", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("venn.png"); print("wrote venn.png")
