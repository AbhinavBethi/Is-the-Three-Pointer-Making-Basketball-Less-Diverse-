
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

INPUT = ROOT / "data" / "tactical_convergence.csv"

OUTPUT = (
    ROOT / "visualizations"
    / "tactical_convergence.png"
)

df = pd.read_csv(INPUT).sort_values("Season")

seasons = df["Season"].tolist()

values = df["Mean_Tactical_Distance"].to_numpy()

x = np.arange(len(seasons))

peak = np.argmax(values)
lowest = np.argmin(values)
latest = len(values) - 1


# ==========================================
# 2. VISUAL STYLE
# ==========================================

BG = "#F5F7FA"
INK = "#243447"
BLUE = "#2878B5"
ORANGE = "#C47C35"
MUTED = "#718096"

fig, ax = plt.subplots(
    figsize=(14, 7),
    facecolor=BG
)

ax.set_facecolor(BG)

fig.subplots_adjust(
    left=0.09,
    right=0.96,
    top=0.78,
    bottom=0.20
)


# ==========================================
# 3. HISTORICAL TREND
# ==========================================

ax.plot(
    x,
    values,
    color=BLUE,
    linewidth=3,
    marker="o",
    markersize=6,
    zorder=3
)

# Highlight the convergence period

ax.axvspan(
    peak,
    lowest,
    color=BLUE,
    alpha=0.07
)

ax.text(
    (peak + lowest) / 2,
    8.45,
    "PERIOD OF TACTICAL CONVERGENCE",
    color=BLUE,
    fontsize=10,
    fontweight="bold",
    ha="center"
)


# ==========================================
# 4. HIGHLIGHT KEY SEASONS
# ==========================================

highlights = [
    (
        peak,
        ORANGE,
        "Highest tactical diversity",
        (0, 22)
    ),
    (
        lowest,
        BLUE,
        "Highest tactical similarity",
        (-35, -48)
    ),
    (
        latest,
        ORANGE,
        "Diversity returning",
        (-40, 28)
    )
]

for idx, color, label, offset in highlights:

    ax.scatter(
        x[idx],
        values[idx],
        s=120,
        color=color,
        edgecolor="white",
        linewidth=1.5,
        zorder=5
    )

    ax.annotate(
        f"{values[idx]:.2f}\n{label}",
        xy=(x[idx], values[idx]),
        xytext=offset,
        textcoords="offset points",
        ha="center",
        fontsize=10,
        fontweight="bold",
        color=color,
        arrowprops=dict(
            arrowstyle="-",
            color=color,
            linewidth=1
        )
    )


# ==========================================
# 5. AXIS FORMATTING
# ==========================================

ax.set_xticks(x)

ax.set_xticklabels(
    seasons,
    rotation=35,
    ha="right",
    fontsize=10
)

ax.set_ylabel(
    "Average tactical distance",
    fontsize=12,
    color=INK
)

ax.set_xlim(-0.4, len(seasons) - 0.5)

ax.set_ylim(8, 12.7)

ax.set_yticks(
    np.arange(8, 13, 1)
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
# 6. TITLES AND FOOTNOTES
# ==========================================

fig.text(
    0.09,
    0.94,
    "Are NBA Teams Becoming More Tactically Similar?",
    fontsize=23,
    fontweight="bold",
    color=INK
)

fig.text(
    0.09,
    0.88,
    "Average difference between team offensive profiles "
    "across 11 play types",
    fontsize=13,
    color=MUTED
)

fig.text(
    0.09,
    0.835,
    "Lower values indicate greater tactical similarity",
    fontsize=11,
    color=BLUE,
    fontweight="bold"
)

fig.text(
    0.09,
    0.065,
    "Source: NBA / Synergy Sports | "
    "30 teams and 435 unique team pairs per season",
    fontsize=10,
    color=MUTED
)

fig.text(
    0.09,
    0.035,
    "Method: Mean pairwise total variation distance "
    "on a 0–100 scale. Vertical axis starts at 8.",
    fontsize=10,
    color=MUTED
)


# ==========================================
# 7. SAVE VISUALIZATION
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
