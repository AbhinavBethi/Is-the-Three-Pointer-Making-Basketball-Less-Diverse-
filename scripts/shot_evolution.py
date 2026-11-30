
import time
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
from nba_api.stats.endpoints import leaguegamelog


# -------------------------------
# 1. Project folders
# -------------------------------

DATA_DIR = Path("data")
VIS_DIR = Path("visualizations")

DATA_DIR.mkdir(exist_ok=True)
VIS_DIR.mkdir(exist_ok=True)

season_file = DATA_DIR / "seasonal_three_point_rates.csv"

# 1990-91 through 2025-26
seasons = [
    f"{year}-{(year + 1) % 100:02d}"
    for year in range(1990, 2026)
]


# -------------------------------
# 2. Load previously saved data
# -------------------------------

if season_file.exists():
    data = pd.read_csv(season_file)
else:
    data = pd.DataFrame(
        columns=["Season", "FGA", "3PA", "3PA_Rate"]
    )

completed = set(data["Season"])


# -------------------------------
# 3. Fetch missing seasons
# -------------------------------

for season in seasons:

    if season in completed:
        print(f"Already saved: {season}")
        continue

    print(f"Fetching {season}...")

    response = leaguegamelog.LeagueGameLog(
        season=season,
        season_type_all_star="Regular Season",
        player_or_team_abbreviation="T",
        timeout=60
    )

    df = response.get_data_frames()[0]

    if df.empty:
        raise ValueError(f"No data returned for {season}")

    if df.duplicated(["GAME_ID", "TEAM_ID"]).any():
        raise ValueError(f"Duplicate records for {season}")

    total_fga = int(df["FGA"].sum())
    total_3pa = int(df["FG3A"].sum())

    if total_fga <= 0 or total_3pa > total_fga:
        raise ValueError(f"Invalid shot totals for {season}")

    rate = (total_3pa / total_fga) * 100

    new_row = pd.DataFrame([{
        "Season": season,
        "FGA": total_fga,
        "3PA": total_3pa,
        "3PA_Rate": rate
    }])

    data = pd.concat([data, new_row], ignore_index=True)

    # Save after every successful season
    data.to_csv(season_file, index=False)

    print(f"  Three-point attempt rate: {rate:.2f}%")

    # Be considerate of NBA API request limits
    time.sleep(2)



# -------------------------------
# 4. Calculate decade averages
# -------------------------------

data = data.sort_values("Season").reset_index(drop=True)

# Calculate two-point attempts and their share
data["2PA"] = data["FGA"] - data["3PA"]
data["2PA_Rate"] = (data["2PA"] / data["FGA"]) * 100

# Assign each season to its decade
data["Decade"] = data["Season"].str[:3] + "0s"

# Save the updated season-level dataset
data.to_csv(season_file, index=False)

# Average seasonal rates within each decade
decades = (
    data.groupby("Decade", sort=True)
    .agg(
        Avg_2PA_Rate=("2PA_Rate", "mean"),
        Avg_3PA_Rate=("3PA_Rate", "mean"),
        Seasons=("Season", "count")
    )
    .reset_index()
)

decades.to_csv(
    DATA_DIR / "decade_shot_attempt_rates.csv",
    index=False
)

print("\nNBA SHOT SELECTION BY DECADE")
print(decades.to_string(index=False))


# -------------------------------
# 5. Visualize 2PA vs 3PA
# -------------------------------

fig, ax = plt.subplots(figsize=(11, 6))

labels = decades["Decade"].replace({
    "2020s": "2020s (to date)"
})

x = range(len(decades))

# Two-point attempt trend
ax.plot(
    x,
    decades["Avg_2PA_Rate"],
    marker="o",
    linewidth=2.5,
    markersize=9,
    label="Two-Point Attempts"
)

# Three-point attempt trend
ax.plot(
    x,
    decades["Avg_3PA_Rate"],
    marker="o",
    linewidth=2.5,
    markersize=9,
    label="Three-Point Attempts"
)

# Add percentage labels
for i, row in decades.iterrows():

    ax.annotate(
        f"{row['Avg_2PA_Rate']:.1f}%",
        (i, row["Avg_2PA_Rate"]),
        xytext=(0, 12),
        textcoords="offset points",
        ha="center",
        fontsize=11
    )

    ax.annotate(
        f"{row['Avg_3PA_Rate']:.1f}%",
        (i, row["Avg_3PA_Rate"]),
        xytext=(0, -20),
        textcoords="offset points",
        ha="center",
        fontsize=11
    )

ax.set_title(
    "The Evolution of NBA Shot Selection (1990–2026)",
    fontsize=16,
    pad=20
)

ax.set_xlabel("Decade")
ax.set_ylabel("Share of Total Field-Goal Attempts (%)")

ax.set_xticks(list(x))
ax.set_xticklabels(labels)

ax.set_ylim(0, 100)

ax.legend(loc="upper right")
ax.grid(alpha=0.25)

plt.tight_layout()

plt.savefig(
    VIS_DIR / "two_vs_three_point_attempts_by_decade.png",
    dpi=300
)

plt.show()

print("\nAnalysis complete!")

