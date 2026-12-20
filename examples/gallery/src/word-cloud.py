"""Word cloud: the 30 most common words in a set of cafe reviews, sized by count."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

words = {"coffee": 96, "friendly": 71, "cake": 64, "staff": 58, "cosy": 52, "breakfast": 47, "queue": 41, "fresh": 38,
         "lunch": 35, "quiet": 33, "price": 31, "bread": 29, "garden": 27, "tea": 26, "service": 25, "window": 22,
         "music": 21, "soup": 20, "sunny": 19, "dog": 18, "warm": 17, "crowded": 16, "parking": 15, "wifi": 14,
         "pastry": 13, "local": 12, "slow": 11, "seats": 10, "brunch": 9, "menu": 8}
PALETTE = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#555555"]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ax.set_xlim(0, 720); ax.set_ylim(0, 380); ax.axis("off")
fig.subplots_adjust(left=0, right=1, bottom=0, top=0.9)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
to_data = ax.transData.inverted()
top = max(words.values())
placed = []
for i, (word, count) in enumerate(sorted(words.items(), key=lambda kv: -kv[1])):
    size = 9 + 33 * math.sqrt(count / top)            # font size by the square root, so area follows the count
    text = ax.text(0, 0, word, fontsize=size, color=PALETTE[i % len(PALETTE)], ha="center", va="center", fontweight="bold")
    for step in range(4000):                           # walk an Archimedean spiral outwards until the word fits
        a = 0.35 * step
        x, y = 360 + 1.9 * a * math.cos(a), 190 + 1.0 * a * math.sin(a)
        text.set_position((x, y))
        box = text.get_window_extent(renderer).transformed(to_data)
        inside = box.x0 > 4 and box.x1 < 716 and box.y0 > 4 and box.y1 < 376
        if inside and not any(box.x0 < b.x1 + 3 and box.x1 > b.x0 - 3 and box.y0 < b.y1 + 1 and box.y1 > b.y0 - 1 for b in placed):
            placed.append(box)
            break
    else:
        text.remove()
fig.suptitle("What reviewers mention: coffee, friendly staff and cake", fontsize=12, fontweight="bold", x=0.02, ha="left")
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("word-cloud.png"); print("wrote word-cloud.png")
