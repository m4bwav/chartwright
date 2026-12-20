"""Marimekko chart: four market segments, column width for segment size and stacked height for each brand's share."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

brands = ["Acme", "Borealis", "Cobalt", "Others"]
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#b5b5b5"]
segments = {"Budget": [30, 45, 10, 55], "Family": [80, 40, 35, 45], "Premium": [25, 10, 50, 15], "Business": [20, 10, 25, 5]}   # units sold (thousand)
grand = sum(sum(v) for v in segments.values())

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
x = 0.0
for seg, vals in segments.items():
    width = sum(vals) / grand                                        # column width = segment's share of the market
    bottom = 0.0
    for v, colour in zip(vals, PALETTE):
        share = v / sum(vals)                                        # segment height = brand's share of the segment
        ax.bar(x, share, width=width, bottom=bottom, align="edge", color=colour, edgecolor="white", linewidth=1.5)
        if share > 0.1:
            ax.text(x + width / 2, bottom + share / 2, f"{share:.0%}", ha="center", va="center", fontsize=8.5, color="white", fontweight="bold")
        bottom += share
    ax.text(x + width / 2, -0.04, f"{seg}\n{width:.0%}", ha="center", va="top", fontsize=8.5)
    x += width
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
ax.set_xticks([])
ax.set_xlabel("column width = the segment's share of all units sold", labelpad=28, fontsize=9)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1], ["0", "25%", "50%", "75%", "100%"])
ax.set_ylabel("brand's share of the segment", fontsize=9)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=b) for b, c in zip(brands, PALETTE)], loc="upper left",
          bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=9)
ax.spines[["top", "right", "bottom"]].set_visible(False)
ax.set_title("Acme leads the biggest segment; Cobalt owns Premium", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("marimekko.png"); print("wrote marimekko.png")
