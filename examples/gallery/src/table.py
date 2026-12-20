"""Table: six products with exact values, sorted by revenue, with an inline bar and a coloured change column."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = [("Sourdough loaf", 18400, 6.2), ("Croissant", 14950, 11.8), ("Flat white", 12300, -2.1), ("Cinnamon bun", 9800, 4.4),
        ("Granola pot", 5150, -7.9), ("Rye loaf", 3900, 1.3)]                      # product, revenue, change in percent
rows.sort(key=lambda r: -r[1])
top = rows[0][1]

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ax.set_xlim(0, 10); ax.set_ylim(len(rows) + 0.6, -1.1); ax.axis("off")
for x, head, align in ((0.1, "Product", "left"), (5.3, "Revenue", "right"), (5.6, "Share of top seller", "left"), (9.9, "Change on last year", "right")):
    ax.text(x, -0.45, head, ha=align, fontsize=9.5, fontweight="bold")
ax.plot([0, 10], [0.05, 0.05], color="#222", linewidth=1)
for i, (name, revenue, change) in enumerate(rows, start=1):
    y = i - 0.4
    ax.text(0.1, y, name, va="center", fontsize=10)
    ax.text(5.3, y, f"{revenue:,}", va="center", ha="right", fontsize=10)           # numbers right-aligned
    ax.add_patch(plt.Rectangle((5.6, y - 0.2), 2.2 * revenue / top, 0.4, color="#9cc3ee"))
    ax.text(9.9, y, f"{change:+.1f}%", va="center", ha="right", fontsize=10, color="#009E73" if change >= 0 else "#D55E00")
    ax.plot([0, 10], [i + 0.05, i + 0.05], color="#e3e3e3", linewidth=0.8)
ax.set_title("Bread and pastry lead; the granola pot is fading", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("table.png"); print("wrote table.png")
