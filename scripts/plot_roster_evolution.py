
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# --------------------------------
# 1. Project paths
# --------------------------------

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data"
VIS_DIR = ROOT / "visualizations"

VIS_DIR.mkdir(exist_ok=True)

# Load our existing decade-level dataset
data = pd.read_csv(
    DATA_DIR / "roster_decade_averages.csv"
)

data = data.sort_values("Decade").reset_index(drop=True)

print("\nNBA ROSTER EVOLUTION BY DECADE")
print(data.round(2).to_string(index=False))


# --------------------------------
# 2. Create the line graph
# --------------------------------

fig, ax = plt.subplots(figsize=(13, 7))

x = list(range(len(data)))

# Each line represents the average number of
# rotation players meeting a 3PA volume threshold.
series = [
    (
        "Shooters_2plus",
        "Players attempting 2+ threes per 36 min",
        "#2A9D8F"
    ),
    (
        "Shooters_4plus",
        "Players attempting 4+ threes per 36 min",
        "#E76F51"
    ),
    (
        "Shooters_6plus",
        "Players attempting 6+ threes per 36 min",
        "#457BCE"
    )
]

for column, label, color in series:

    values = data[column].tolist()

    ax.plot(
        x,
        values,
        marker="o",
        linewidth=3,
        markersize=9,
        color=color,
        label=label
    )

    # Display player counts above each point
    for i, value in enumerate(values):
        ax.annotate(
            f"{value:.2f}",
            (i, value),
            xytext=(0, 12),
            textcoords="offset points",
            ha="center",
            fontsize=11,
            color=color,
            fontweight="bold"
        )


# --------------------------------
# 3. Format decade labels
# --------------------------------

labels = []

for _, row in data.iterrows():

    decade = row["Decade"]
    count = int(row["Seasons"])

    if decade == "2020s":
        labels.append(
            f"2020s to date\n({count} seasons)"
        )
    else:
        labels.append(
            f"{decade}\n({count} seasons)"
        )

ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=11)


# --------------------------------
# 4. Titles, labels and legend
# --------------------------------

ax.set_title(
    "How Many NBA Rotation Players Regularly Attempt Threes?",
    fontsize=17,
    fontweight="bold",
    pad=22
)

ax.set_xlabel(
    "Decade",
    fontsize=12
)

ax.set_ylabel(
    "Average Number of Qualifying Players per Team",
    fontsize=12
)

ax.set_ylim(0, 12)

ax.legend(
    fontsize=10,
    loc="upper left",
    frameon=True
)

ax.grid(alpha=0.25)
ax.set_axisbelow(True)


# --------------------------------
# 5. Explain the methodology
# --------------------------------

fig.text(
    0.5,
    0.025,
    "Rotation players: 15+ MPG and 25%+ of team games | "
    "3PA per 36 minutes | Categories overlap",
    ha="center",
    fontsize=9,
    color="gray"
)


# --------------------------------
# 6. Save visualization
# --------------------------------

plt.tight_layout(rect=[0, 0.07, 1, 1])

output_path = (
    VIS_DIR / "roster_shooting_volume_by_decade.png"
)

plt.savefig(
    output_path,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

print(f"\nVisualization saved to: {output_path}")
print("Analysis complete!")
