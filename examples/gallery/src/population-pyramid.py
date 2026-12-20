"""Population pyramid: a town's residents by ten-year age band, women to the left and men to the right."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

bands = ["0-9", "10-19", "20-29", "30-39", "40-49", "50-59", "60-69", "70-79", "80+"]
women = [5.1, 5.6, 6.9, 7.4, 6.8, 6.5, 5.9, 4.4, 2.9]      # percent of all residents
men = [5.4, 5.9, 7.2, 7.5, 6.7, 6.2, 5.3, 3.5, 1.8]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ax.barh(bands, [-v for v in women], color="#CC79A7", label="Women")
ax.barh(bands, men, color="#0072B2", label="Men")
for i, (w, m) in enumerate(zip(women, men)):
    ax.text(-w - 0.15, i, f"{w}", ha="right", va="center", fontsize=8)
    ax.text(m + 0.15, i, f"{m}", ha="left", va="center", fontsize=8)
ax.axvline(0, color="#333", linewidth=0.8)
ax.set_xlim(-9.5, 9.5)
ax.set_xticks([-8, -4, 0, 4, 8], ["8%", "4%", "0", "4%", "8%"])
ax.set_xlabel("share of all residents")
ax.legend(loc="upper right", frameon=False, fontsize=9)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.set_title("Most residents are 20 to 49; women outnumber men from 60", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("population-pyramid.png"); print("wrote population-pyramid.png")
