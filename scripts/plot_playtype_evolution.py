
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data"
VIS_DIR = ROOT / "visualizations"

VIS_DIR.mkdir(exist_ok=True)

DATA_FILE = DATA_DIR / "seasonal_playtype_averages.csv"

OUTPUT_FILE = VIS_DIR / "playtype_evolution_dumbbell.png"

START_SEASON = "2014-15"
END_SEASON = "2025-26"


# ==========================================
# 2. LOAD DATA
# ==========================================

if not DATA_FILE.exists():
    raise FileNotFoundError(
        "Complete playtype_evolution.py first."
    )

df = pd.read_csv(DATA_FILE)

comparison = df.pivot(
    index="Play_Type_Name",
    columns="Season",
    values="Possession_Share"
)

comparison = comparison[
    [START_SEASON, END_SEASON]
].copy()

if len(comparison) != 11 or comparison.isna().any().any():
    raise ValueError("Incomplete play-type data.")

comparison["Change"] = (
    comparison[END_SEASON]
    - comparison[START_SEASON]
)

comparison = comparison.sort_values(
    "Change",
    ascending=False
)

print("\nOFFENSIVE PLAY-TYPE EVOLUTION")
print(comparison.round(2).to_string())


# ==========================================
# 3. CREATE DUMBBELL CHART
# ==========================================

fig, ax = plt.subplots(figsize=(14, 9))

start_color = "#D38B50"
end_color = "#2878B5"

y_positions = range(len(comparison))

for i, (play_type, row) in enumerate(
    comparison.iterrows()
):

    start = row[START_SEASON]
    end = row[END_SEASON]
    change = row["Change"]

    # Connecting line
    ax.plot(
        [start, end],
        [i, i],
        color="#B0B0B0",
        linewidth=3,
        zorder=1
    )

    # Starting season
    ax.scatter(
        start,
        i,
        color=start_color,
        s=120,
        zorder=3,
        label=START_SEASON if i == 0 else None
    )

    # Ending season
    ax.scatter(
        end,
        i,
        color=end_color,
        s=120,
        zorder=3,
        label=END_SEASON if i == 0 else None
    )

    # Starting percentage
    ax.annotate(
        f"{start:.1f}%",
        (start, i),
        xytext=(0, 12),
        textcoords="offset points",
        ha="center",
        fontsize=10,
        color=start_color,
        fontweight="bold"
    )

    # Ending percentage
    ax.annotate(
        f"{end:.1f}%",
        (end, i),
        xytext=(0, -19),
        textcoords="offset points",
        ha="center",
        fontsize=10,
        color=end_color,
        fontweight="bold"
    )

    # Percentage-point change
    change_color = (
        "#27864B" if change > 0
        else "#B94444" if change < 0
        else "#666666"
    )

    ax.text(
        1.03,
        i,
        f"{change:+.2f} pp",
        transform=ax.get_yaxis_transform(),
        va="center",
        ha="left",
        fontsize=11,
        color=change_color,
        fontweight="bold",
        clip_on=False
    )


# ==========================================
# 4. FORMAT AXES
# ==========================================

ax.set_yticks(list(y_positions))

ax.set_yticklabels(
    comparison.index,
    fontsize=11
)

ax.invert_yaxis()

max_value = comparison[
    [START_SEASON, END_SEASON]
].max().max()

ax.set_xlim(0, max_value + 3)

ax.set_xlabel(
    "Share of Classified Offensive Possessions (%)",
    fontsize=12
)

ax.set_title(
    "How NBA Offensive Play Types Have Evolved",
    fontsize=19,
    fontweight="bold",
    pad=55
)

ax.text(
    0.5,
    1.025,
    "2014-15 vs. 2025-26 Regular Seasons",
    transform=ax.transAxes,
    ha="center",
    fontsize=12,
    color="gray"
)

ax.text(
    1.03,
    1.025,
    "Change",
    transform=ax.transAxes,
    fontsize=11,
    fontweight="bold"
)

ax.legend(
    loc="upper center",
    bbox_to_anchor=(0.5, -0.10),
    ncol=2,
    frameon=False,
    fontsize=11
)

ax.grid(
    axis="x",
    alpha=0.2,
    linestyle="--"
)

ax.set_axisbelow(True)

for spine in ["top", "right", "left"]:
    ax.spines[spine].set_visible(False)

ax.tick_params(axis="y", length=0)


# ==========================================
# 5. METHODOLOGY
# ==========================================

fig.text(
    0.5,
    0.025,
    "Source: NBA / Synergy Sports | "
    "Regular season | 30 teams per season\n"
    "Possession-ending play-type classifications | "
    "pp = percentage points",
    ha="center",
    fontsize=10,
    color="gray"
)

fig.subplots_adjust(
    left=0.23,
    right=0.86,
    top=0.83,
    bottom=0.19
)


# ==========================================
# 6. SAVE VISUALIZATION
# ==========================================

plt.savefig(
    OUTPUT_FILE,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

print(f"\nVisualization saved: {OUTPUT_FILE}")
print("Analysis complete!")
