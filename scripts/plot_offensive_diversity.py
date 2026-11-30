
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

df = pd.read_csv(
    ROOT / "data" / "offensive_diversity_seasonal.csv"
).sort_values("Season")

OUTPUT = (
    ROOT / "visualizations"
    / "offensive_diversity.png"
)

seasons = df["Season"].tolist()
x = np.arange(len(seasons))

entropy = df["Mean_Entropy"].to_numpy()
top3 = df["Mean_Top_3_Share"].to_numpy()


# ==========================================
# 2. VISUAL STYLE
# ==========================================

BG = "#F5F7FA"
INK = "#243447"
MUTED = "#718096"
BLUE = "#2878B5"
ORANGE = "#C47C35"

fig, axes = plt.subplots(
    1, 2,
    figsize=(16, 7),
    facecolor=BG
)

fig.subplots_adjust(
    left=0.07,
    right=0.96,
    top=0.72,
    bottom=0.23,
    wspace=0.27
)


# ==========================================
# 3. PLOT CONFIGURATION
# ==========================================

panels = [
    {
        "ax": axes[0],
        "values": entropy,
        "color": BLUE,
        "title": "Offensive Diversity",
        "subtitle": "Normalized Shannon entropy",
        "ylabel": "Entropy score (0–100)",
        "ylim": (88, 96),
        "suffix": "",
        "change": (
            f"{entropy[-1] - entropy[0]:+.2f} points"
        )
    },
    {
        "ax": axes[1],
        "values": top3,
        "color": ORANGE,
        "title": "Offensive Concentration",
        "subtitle": "Share of possessions in top 3 play types",
        "ylabel": "Possession share (%)",
        "ylim": (45, 62),
        "suffix": "%",
        "change": (
            f"{top3[-1] - top3[0]:+.2f} pp"
        )
    }
]


# ==========================================
# 4. CREATE BOTH PANELS
# ==========================================

for panel in panels:

    ax = panel["ax"]
    values = panel["values"]
    color = panel["color"]

    ax.set_facecolor("white")

    ax.plot(
        x,
        values,
        color=color,
        linewidth=3,
        marker="o",
        markersize=5,
        zorder=3
    )

    ax.fill_between(
        x,
        values,
        panel["ylim"][0],
        color=color,
        alpha=0.06
    )

    # Highlight first and last seasons

    for idx in [0, len(values) - 1]:

        ax.scatter(
            x[idx],
            values[idx],
            s=100,
            color=color,
            edgecolor="white",
            linewidth=1.5,
            zorder=5
        )

        ax.annotate(
            f"{values[idx]:.2f}{panel['suffix']}",
            xy=(x[idx], values[idx]),
            xytext=(0, 14),
            textcoords="offset points",
            ha="center",
            fontsize=11,
            fontweight="bold",
            color=color
        )

    ax.text(
        0,
        1.17,
        panel["title"],
        transform=ax.transAxes,
        fontsize=16,
        fontweight="bold",
        color=INK
    )

    ax.text(
        0,
        1.09,
        panel["subtitle"],
        transform=ax.transAxes,
        fontsize=10,
        color=MUTED
    )

    ax.text(
        0.98,
        0.96,
        panel["change"],
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=13,
        fontweight="bold",
        color=color
    )

    ax.set_ylabel(
        panel["ylabel"],
        fontsize=11,
        color=INK
    )

    ax.set_ylim(*panel["ylim"])
    ax.set_xlim(-0.6, len(x) - 0.4)

    ax.set_xticks(x)

    ax.set_xticklabels(
        seasons,
        rotation=45,
        ha="right",
        fontsize=9
    )

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.25
    )

    ax.set_axisbelow(True)

    ax.tick_params(
        colors=MUTED,
        length=0
    )

    for spine in ax.spines.values():
        spine.set_visible(False)


# ==========================================
# 5. TITLES AND FOOTNOTES
# ==========================================

fig.text(
    0.07,
    0.94,
    "Are NBA Offenses Becoming More Concentrated?",
    fontsize=25,
    fontweight="bold",
    color=INK
)

fig.text(
    0.07,
    0.88,
    "The changing distribution of offensive possessions "
    "across 11 play types",
    fontsize=13,
    color=MUTED
)

fig.text(
    0.07,
    0.09,
    "Source: NBA / Synergy Sports | "
    "30 equally weighted teams per season",
    fontsize=10,
    color=MUTED
)

fig.text(
    0.07,
    0.055,
    "Play types represent classified possession endings, "
    "not complete offensive sequences. "
    "Both vertical axes are truncated.",
    fontsize=10,
    color=MUTED
)


# ==========================================
# 6. SAVE VISUALIZATION
# ==========================================

OUTPUT.parent.mkdir(
    parents=True,
    exist_ok=True
)

plt.savefig(
    OUTPUT,
    dpi=300,
    bbox_inches="tight",
    facecolor=BG
)

plt.show()

print(f"Visualization saved: {OUTPUT}")
