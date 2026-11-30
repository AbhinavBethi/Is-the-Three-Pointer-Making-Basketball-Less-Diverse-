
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

source_file = DATA_DIR / "historical_shot_zones.csv"


# --------------------------------
# 2. Load and filter data
# --------------------------------

data = pd.read_csv(source_file)

# Include only seasons that passed
# our preliminary validation screening.
valid_mask = (
    data["Valid"]
    .astype(str)
    .str.lower()
    .eq("true")
)

excluded = data.loc[~valid_mask, "Season"].tolist()
data = data.loc[valid_mask].copy()

if data.empty:
    raise ValueError("No validated seasons available")

print("Excluded seasons:", excluded)

# Assign each season to a decade
data["Decade"] = data["Season"].str[:3] + "0s"


# --------------------------------
# 3. Calculate decade averages
# --------------------------------

decades = (
    data.groupby("Decade")
    .agg(
        Paint=("Paint_Rate", "mean"),
        Midrange=("Midrange_Rate", "mean"),
        Three_Point=("Three_Point_Rate", "mean"),
        Seasons=("Season", "count")
    )
    .reset_index()
    .sort_values("Decade")
)

# Save our new decade-level dataset
decades.to_csv(
    DATA_DIR / "decade_shot_zones.csv",
    index=False
)

print("\nSHOT DISTRIBUTION BY DECADE")
print(decades.round(2).to_string(index=False))


# --------------------------------
# 4. Create the line graph
# --------------------------------

fig, ax = plt.subplots(figsize=(12, 7))

x = list(range(len(decades)))

series = [
    ("Paint", "Paint Attempts", "#2A9D8F"),
    ("Midrange", "Midrange Attempts", "#E76F51"),
    ("Three_Point", "Three-Point Attempts", "#457BCE")
]

for column, label, color in series:

    values = decades[column].tolist()

    ax.plot(
        x,
        values,
        marker="o",
        linewidth=3,
        markersize=9,
        color=color,
        label=label
    )

    # Label each decade average
    for i, value in enumerate(values):

        ax.annotate(
            f"{value:.1f}%",
            (i, value),
            xytext=(0, 10),
            textcoords="offset points",
            ha="center",
            fontsize=10,
            color=color,
            fontweight="bold"
        )


# --------------------------------
# 5. Format the visualization
# --------------------------------

labels = []

for _, row in decades.iterrows():

    decade = row["Decade"]
    count = int(row["Seasons"])

    if decade == "1990s":
        labels.append(f"Late 1990s\n({count} seasons)")

    elif decade == "2020s":
        labels.append(f"2020s to date\n({count} seasons)")

    else:
        labels.append(f"{decade}\n({count} seasons)")

ax.set_xticks(x)
ax.set_xticklabels(labels)

ax.set_title(
    "The Evolution of NBA Shot Selection",
    fontsize=17,
    fontweight="bold",
    pad=20
)

ax.set_xlabel("Decade", fontsize=12)

ax.set_ylabel(
    "Share of Total Field-Goal Attempts (%)",
    fontsize=12
)

ax.set_ylim(0, 60)
ax.set_yticks(range(0, 61, 10))

ax.legend(fontsize=11, loc="upper right")
ax.grid(alpha=0.25)

ax.set_axisbelow(True)

fig.text(
    0.5,
    0.02,
    "Regular season | Equal-weighted seasonal averages | "
    "1997-98 excluded after validation screening",
    ha="center",
    fontsize=9,
    color="gray"
)

plt.tight_layout(rect=[0, 0.06, 1, 1])

plt.savefig(
    VIS_DIR / "paint_midrange_three_point_evolution.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()

print("\nVisualization saved successfully!")
