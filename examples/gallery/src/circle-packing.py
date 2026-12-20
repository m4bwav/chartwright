"""Circle packing: a company's teams as circles sized by headcount, packed inside their department's circle."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

teams = {"Engineering": {"Platform": 42, "Web": 30, "Mobile": 24, "Data": 18, "QA": 12}, "Sales": {"Enterprise": 26, "Mid-market": 20, "Partners": 9},
         "Operations": {"Support": 34, "Finance": 11, "People": 8}}
PALETTE = {"Engineering": "#0072B2", "Sales": "#E69F00", "Operations": "#009E73"}


def pack(radii):
    """Place circles largest first: try points on a growing spiral and keep the first that touches nothing."""
    placed = []
    for r in sorted(radii, reverse=True):
        t = 0.0
        while True:
            x, y = 0.35 * t * math.cos(t), 0.35 * t * math.sin(t)
            if all(math.hypot(x - px, y - py) >= r + pr + 0.25 for px, py, pr in placed):
                placed.append((x, y, r)); break
            t += 0.05
    cx = sum(x for x, _, _ in placed) / len(placed); cy = sum(y for _, y, _ in placed) / len(placed)
    outer = max(math.hypot(x - cx, y - cy) + r for x, y, r in placed)
    return [(x - cx, y - cy, r) for x, y, r in placed], outer


fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
packed = {}
for dept, members in teams.items():
    order = sorted(members.items(), key=lambda kv: -kv[1])
    circles, outer = pack([math.sqrt(v) for _, v in order])            # radius = sqrt(value), so area follows headcount
    packed[dept] = (order, circles, outer + 0.6)
centres, x = {}, 0.0
for dept, (_, _, outer) in packed.items():
    centres[dept] = x + outer; x += 2 * outer + 1.5
for dept, (order, circles, outer) in packed.items():
    ox = centres[dept]
    ax.add_patch(plt.Circle((ox, 0), outer, facecolor=PALETTE[dept], alpha=0.15, edgecolor=PALETTE[dept]))
    ax.text(ox, outer + 0.8, f"{dept} ({sum(v for _, v in order)})", ha="center", fontsize=10, fontweight="bold")
    for (name, v), (cx, cy, r) in zip(order, circles):
        ax.add_patch(plt.Circle((ox + cx, cy), r, facecolor=PALETTE[dept], edgecolor="white"))
        ax.text(ox + cx, cy, f"{name}\n{v}", ha="center", va="center", fontsize=7.5 if r > 4 else 6, color="white", fontweight="bold")
top = max(outer for _, _, outer in packed.values())
ax.set_xlim(-1, x); ax.set_ylim(-top - 1, top + 3); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("Engineering is more than half the company", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("circle-packing.png"); print("wrote circle-packing.png")
