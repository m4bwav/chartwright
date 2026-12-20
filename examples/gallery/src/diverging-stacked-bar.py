"""Diverging stacked bar: answers on a five-point scale to five statements, centred on the neutral answer."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

levels = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
COLOURS = ["#ca0020", "#f4a582", "#d9d9d9", "#92c5de", "#0571b0"]
answers = {"My work is valued": [4, 9, 15, 44, 28], "I can grow here": [8, 17, 22, 36, 17], "Meetings are useful": [19, 31, 20, 23, 7],
           "Tools work well": [6, 14, 18, 42, 20], "Workload is fair": [14, 25, 21, 29, 11]}                       # percent
order = sorted(answers, key=lambda k: answers[k][3] + answers[k][4])       # most agreement at the top

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
for row, key in enumerate(order):
    vals = answers[key]
    left = -(vals[0] + vals[1] + vals[2] / 2)                               # start so the neutral segment straddles zero
    for v, colour in zip(vals, COLOURS):
        ax.barh(row, v, left=left, color=colour, height=0.62)
        if v >= 8:
            ax.text(left + v / 2, row, f"{v}", ha="center", va="center", fontsize=8, color="white" if colour in ("#ca0020", "#0571b0") else "#222")
        left += v
ax.axvline(0, color="#333", linewidth=0.8)
ax.set_yticks(range(len(order)), order)
ax.set_xlim(-65, 85)
ax.set_xticks([-50, -25, 0, 25, 50, 75], ["50%", "25%", "0", "25%", "50%", "75%"])
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=l) for l, c in zip(levels, COLOURS)], loc="lower center",
          bbox_to_anchor=(0.4, -0.32), ncol=5, frameon=False, fontsize=7.5, handlelength=1, columnspacing=1)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.set_title("Staff feel valued, but half say meetings are not useful", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("diverging-stacked-bar.png"); print("wrote diverging-stacked-bar.png")
