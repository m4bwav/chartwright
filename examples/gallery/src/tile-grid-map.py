"""Tile grid map: the 50 US states and DC as equal squares, coloured by US Census Bureau region."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GRID = """AK . . . . . . . . . ME
. . . . . . . . . VT NH
WA ID MT ND MN IL WI MI NY RI MA
OR NV WY SD IA IN OH PA NJ CT .
CA UT CO NE MO KY WV VA MD DE .
. AZ NM KS AR TN NC SC DC . .
. . . OK LA MS AL GA . . .
HI . . TX . . . . FL . ."""
REGIONS = {"Northeast": ("CT ME MA NH RI VT NJ NY PA", "#0072B2"), "Midwest": ("IL IN MI OH WI IA KS MN MO NE ND SD", "#E69F00"),
           "South": ("DE FL GA MD NC SC VA DC WV AL KY MS TN AR LA OK TX", "#D55E00"), "West": ("AZ CO ID MT NV NM UT WY AK CA HI OR WA", "#009E73")}
colour = {state: c for states, c in REGIONS.values() for state in states.split()}

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
rows = [line.split() for line in GRID.splitlines()]
for r, row in enumerate(rows):
    for c, state in enumerate(row):
        if state != ".":
            ax.add_patch(plt.Rectangle((c, -r), 0.92, 0.92, facecolor=colour[state]))    # one equal tile per state, whatever its size
            ax.text(c + 0.46, -r + 0.46, state, ha="center", va="center", fontsize=8.5, color="white", fontweight="bold")
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=f"{name} ({len(states.split())})") for name, (states, c) in REGIONS.items()],
          loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False, title="Census region")
ax.set_xlim(-0.1, 11); ax.set_ylim(-7.1, 1); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("The South is the largest census region: 16 states and DC", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: US Census Bureau regions", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("tile-grid-map.png"); print("wrote tile-grid-map.png")
