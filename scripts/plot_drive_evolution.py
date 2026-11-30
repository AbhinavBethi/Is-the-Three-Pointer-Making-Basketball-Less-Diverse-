
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
VIS_DIR = ROOT / "visualizations"

VIS_DIR.mkdir(exist_ok=True)

df = pd.read_csv(
    DATA_DIR / "seasonal_drive_averages.csv"
)

df = df.sort_values("Season").reset_index(drop=True)

df = df[
    df["Coverage_Passed"].astype(str)
    .str.lower().eq("true")
].reset_index(drop=True)

x = np.arange(len(df))

primary = df["Season"] <= "2023-24"
review = df["Season"] >= "2024-25"

review_start = df.index[
    df["Season"] == "2024-25"
][0]

passing_break = df.index[
    df["Season"] == "2018-19"
][0]


# ==========================================
# 2. CREATE FIGURE
# ==========================================

fig, (ax1, ax2) = plt.subplots(
    2,
    1,
    figsize=(15, 11),
    sharex=True
)

drive_color = "#2878B5"
pass_color = "#E69F46"
shot_color = "#2A9D8F"
assist_color = "#9467BD"


# ==========================================
# 3. PLOTTING FUNCTION
# ==========================================

def plot_metric(
    ax,
    column,
    label,
    color,
    passing_metric=False
):

    # Avoid connecting passing statistics
    # across the possible 2018-19 break.

    if passing_metric:

        early = (
            primary
            & (df["Season"] < "2018-19")
        )

        later = (
            primary
            & (df["Season"] >= "2018-19")
        )

        ax.plot(
            x[early],
            df.loc[early, column],
            color=color,
            marker="o",
            linewidth=2.5,
            markersize=6,
            label=label
        )

        ax.plot(
            x[later],
            df.loc[later, column],
            color=color,
            marker="o",
            linewidth=2.5,
            markersize=6
        )

    else:

        ax.plot(
            x[primary],
            df.loc[primary, column],
            color=color,
            marker="o",
            linewidth=2.5,
            markersize=6,
            label=label
        )

    # Recent seasons are displayed separately.

    ax.scatter(
        x[review],
        df.loc[review, column],
        facecolors="none",
        edgecolors=color,
        linewidths=2,
        s=85,
        zorder=5
    )

    # Label selected seasons.

    selected = [
        "2014-15",
        "2023-24",
        "2024-25",
        "2025-26"
    ]

    for i, row in df.iterrows():

        if row["Season"] in selected:

            ax.annotate(
                f"{row[column]:.1f}",
                (i, row[column]),
                xytext=(0, 10),
                textcoords="offset points",
                ha="center",
                fontsize=9,
                color=color,
                fontweight="bold"
            )


# ==========================================
# 4. CHART 1: PENETRATION VOLUME
# ==========================================

plot_metric(
    ax1,
    "Drives_PerGame",
    "Drives per game",
    drive_color
)

plot_metric(
    ax1,
    "Drive_Passes_PerGame",
    "Passes from drives per game",
    pass_color,
    passing_metric=True
)

ax1.set_title(
    "A. Frequency of Interior Penetration",
    loc="left",
    fontsize=15,
    fontweight="bold",
    pad=15
)

ax1.set_ylabel(
    "Events per Tracked Team Game",
    fontsize=11
)

ax1.set_ylim(
    0,
    df["Drives_PerGame"].max() * 1.18
)


# ==========================================
# 5. CHART 2: DRIVE OUTCOMES
# ==========================================

plot_metric(
    ax2,
    "Passes_Per100_Drives",
    "Passes",
    pass_color,
    passing_metric=True
)

plot_metric(
    ax2,
    "FGA_Per100_Drives",
    "Field-goal attempts",
    shot_color
)

plot_metric(
    ax2,
    "Assists_Per100_Drives",
    "Assists",
    assist_color
)

ax2.set_title(
    "B. Recorded Actions per 100 Drives",
    loc="left",
    fontsize=15,
    fontweight="bold",
    pad=15
)

ax2.set_ylabel(
    "Events per 100 Drives",
    fontsize=11
)

ax2.set_ylim(0, 60)


# ==========================================
# 6. MARK POSSIBLE DATA DISCONTINUITIES
# ==========================================

review_handle = Line2D(
    [0],
    [0],
    marker="o",
    color="gray",
    markerfacecolor="none",
    linestyle="None",
    markersize=8,
    label="Recent seasons requiring review"
)

for ax in [ax1, ax2]:

    # Shade the recent seasons.

    ax.axvspan(
        review_start - 0.5,
        len(df) - 0.5,
        color="#D38B50",
        alpha=0.10
    )

    # Mark the possible passing-data break.

    ax.axvline(
        passing_break - 0.5,
        color="gray",
        linestyle=":",
        linewidth=1.5
    )

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.2
    )

    ax.set_axisbelow(True)

    handles, labels = ax.get_legend_handles_labels()

    ax.legend(
        handles=handles + [review_handle],
        loc="upper left",
        frameon=False,
        fontsize=10
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.set_xlim(-0.5, len(df) - 0.5)


# ==========================================
# 7. FORMAT FIGURE
# ==========================================

ax2.set_xticks(x)

ax2.set_xticklabels(
    df["Season"],
    rotation=40,
    ha="right"
)

ax2.set_xlabel(
    "Regular Season",
    fontsize=12
)

fig.suptitle(
    "How Interior Penetration Has Evolved in the NBA",
    fontsize=21,
    fontweight="bold",
    y=0.97
)

fig.text(
    0.5,
    0.025,
    "Source: NBA Player Tracking | Regular season | "
    "Per-game rates use tracked team games\n"
    "Dotted vertical line: possible passing-data "
    "discontinuity in 2018-19\n"
    "Shaded region: unexplained discontinuity from "
    "2024-25 onward | Recent values shown separately\n"
    "Passes and assists are not necessarily perimeter "
    "passes or three-point opportunities.",
    ha="center",
    fontsize=10,
    color="gray"
)

plt.tight_layout(
    rect=[0, 0.12, 1, 0.94]
)


# ==========================================
# 8. SAVE VISUALIZATION
# ==========================================

output = VIS_DIR / "drive_evolution.png"

plt.savefig(
    output,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

print(f"\nVisualization saved: {output}")
print("Analysis complete!")
