
import time
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

from nba_api.stats.endpoints import leaguegamelog, playerindex


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
VIS_DIR = ROOT / "visualizations"

DATA_DIR.mkdir(exist_ok=True)
VIS_DIR.mkdir(exist_ok=True)

PLAYER_FILE = DATA_DIR / "position_rotation_players.csv"
SUMMARY_FILE = DATA_DIR / "position_decade_averages.csv"
GRAPH_FILE = VIS_DIR / "position_shooting_heatmap.png"

SEASONS = [
    f"{year}-{(year + 1) % 100:02d}"
    for year in range(1990, 2026)
]


# ==========================================
# 2. HELPER FUNCTIONS
# ==========================================

def convert_minutes(value):
    if pd.isna(value):
        return float("nan")

    value = str(value).strip()

    if not value:
        return float("nan")

    if ":" in value:
        try:
            minutes, seconds = value.split(":")[:2]
            return float(minutes) + float(seconds) / 60
        except ValueError:
            return float("nan")

    return pd.to_numeric(value, errors="coerce")


def clean_game_logs(df, season):
    """
    Remove inactive records with missing statistics.
    Never fill missing statistics for players
    who actually recorded playing activity.
    """

    df = df.copy()

    df["MIN"] = df["MIN"].apply(convert_minutes)

    df["FG3A"] = pd.to_numeric(
        df["FG3A"], errors="coerce"
    )

    missing_mask = df[["MIN", "FG3A"]].isna().any(axis=1)

    if not missing_mask.any():
        return df

    print(f"\nMissing statistics found in {season}:")

    print(
        df[["MIN", "FG3A"]]
        .isna()
        .sum()
        .to_string()
    )

    print("\nAffected records:")

    print(
        df.loc[
            missing_mask,
            ["PLAYER_NAME", "GAME_ID", "MIN", "FG3A", "FGA", "PTS"]
        ]
        .head(10)
        .to_string(index=False)
    )

    activity_columns = [
        "FGA", "FGM", "FTA", "FTM",
        "PTS", "REB", "AST",
        "STL", "BLK", "TOV", "PF"
    ]

    activity = df[activity_columns].apply(
        pd.to_numeric,
        errors="coerce"
    )

    # No recorded activity in any available
    # box-score statistic.
    no_activity = (
        activity.fillna(0)
        .eq(0)
        .all(axis=1)
    )

    # CORRECTION:
    # Include players with exactly zero minutes,
    # not just players with missing minutes.
    inactive = (
        df["MIN"].isna()
        | df["MIN"].eq(0)
    ) & no_activity

    safe_to_exclude = missing_mask & inactive

    unresolved = missing_mask & ~safe_to_exclude

    if unresolved.any():
        print("\nRecords requiring investigation:")

        print(
            df.loc[
                unresolved,
                ["PLAYER_NAME", "GAME_ID", "MIN", "FG3A", "FGA", "PTS"]
            ]
            .head(15)
            .to_string(index=False)
        )

        raise ValueError(
            f"Unresolved missing statistics in {season}"
        )

    print(
        f"Excluding {safe_to_exclude.sum()} "
        "inactive record(s)."
    )

    return df.loc[~safe_to_exclude].copy()


# ==========================================
# 3. FETCH PLAYER POSITIONS
# ==========================================

print("Fetching historical player positions...")

response = playerindex.PlayerIndex(
    season="2024-25",
    historical_nullable=1,
    timeout=60
)

positions = response.get_data_frames()[0]

if "PERSON_ID" in positions.columns:
    id_column = "PERSON_ID"
elif "PLAYER_ID" in positions.columns:
    id_column = "PLAYER_ID"
else:
    raise ValueError("Player ID column not found")

positions = positions[
    [id_column, "POSITION"]
].copy()

positions = positions.rename(
    columns={id_column: "PLAYER_ID"}
)

positions["PLAYER_ID"] = pd.to_numeric(
    positions["PLAYER_ID"],
    errors="coerce"
)

positions = positions.dropna(
    subset=["PLAYER_ID"]
).drop_duplicates("PLAYER_ID")

position_map = {
    "G": "Guard",
    "F": "Forward",
    "C": "Center"
}

# For hybrid positions, use the first listed role.
# G-F = Guard; F-C = Forward; C-F = Center.
positions["Position_Group"] = (
    positions["POSITION"]
    .fillna("")
    .astype(str)
    .str.strip()
    .str.upper()
    .str[0]
    .map(position_map)
)

print("Position records available:", len(positions))


# ==========================================
# 4. LOAD SAVED PROGRESS
# ==========================================

if PLAYER_FILE.exists():
    all_players = pd.read_csv(PLAYER_FILE)
    completed = set(all_players["Season"])

    print(
        f"\nFound {len(completed)} previously "
        "completed seasons."
    )
else:
    all_players = pd.DataFrame()
    completed = set()


# ==========================================
# 5. COLLECT HISTORICAL DATA
# ==========================================

for season in SEASONS:

    if season in completed:
        print(f"Already saved: {season}")
        continue

    print(f"\nFetching {season}...")

    response = leaguegamelog.LeagueGameLog(
        season=season,
        season_type_all_star="Regular Season",
        player_or_team_abbreviation="P",
        timeout=60
    )

    df = response.get_data_frames()[0]

    if df.empty:
        raise ValueError(f"No game logs for {season}")

    if df.duplicated(
        ["GAME_ID", "PLAYER_ID", "TEAM_ID"]
    ).any():
        raise ValueError(
            f"Duplicate player-game records in {season}"
        )

    # Count team games BEFORE excluding inactive
    # records, preserving the original schedule.
    team_games = (
        df.groupby("TEAM_ID")["GAME_ID"]
        .nunique()
        .rename("Team_Games")
        .reset_index()
    )

    df = clean_game_logs(df, season)

    # Aggregate player-team-season statistics.
    players = (
        df.groupby(
            ["TEAM_ID", "PLAYER_ID"],
            as_index=False
        )
        .agg(
            Games=("GAME_ID", "nunique"),
            Minutes=("MIN", "sum"),
            Three_Attempts=("FG3A", "sum")
        )
    )

    players = players.merge(
        team_games,
        on="TEAM_ID",
        validate="many_to_one"
    )

    players = players.merge(
        positions[
            ["PLAYER_ID", "POSITION", "Position_Group"]
        ],
        on="PLAYER_ID",
        how="left",
        validate="many_to_one"
    )

    players["MPG"] = (
        players["Minutes"] / players["Games"]
    )

    players["3PA_Per36"] = (
        players["Three_Attempts"]
        / players["Minutes"].replace(0, float("nan"))
        * 36
    )

    # Same rotation definition as our earlier study.
    rotation = players[
        (players["Games"] / players["Team_Games"] >= 0.25)
        & (players["MPG"] >= 15)
    ].copy()

    rotation["Season"] = season

    rotation["Regular_4plus"] = (
        rotation["3PA_Per36"] >= 4
    ).astype(int)

    print(
        "Rotation player-team records:",
        len(rotation)
    )

    print(
        "Unknown positions:",
        rotation["Position_Group"].isna().sum()
    )

    all_players = pd.concat(
        [all_players, rotation],
        ignore_index=True
    )

    # Save progress after every season.
    all_players.to_csv(
        PLAYER_FILE,
        index=False
    )

    time.sleep(2)


# ==========================================
# 6. VALIDATE THE COMPLETE DATASET
# ==========================================

missing_seasons = set(SEASONS) - set(all_players["Season"])

if missing_seasons:
    raise ValueError(
        f"Missing seasons: {sorted(missing_seasons)}"
    )

unknown_count = all_players["Position_Group"].isna().sum()

unknown_pct = (
    unknown_count / len(all_players) * 100
)

print("\nPOSITION COVERAGE")
print("Rotation records:", len(all_players))
print("Unknown positions:", unknown_count)
print(f"Unknown percentage: {unknown_pct:.2f}%")

if unknown_pct > 5:
    raise ValueError(
        "Position coverage is insufficient for analysis."
    )


# ==========================================
# 7. CALCULATE POSITIONAL SHOOTING RATES
# ==========================================

valid = all_players.dropna(
    subset=["Position_Group"]
).copy()

valid["Decade"] = (
    valid["Season"].str[:3] + "0s"
)

# Calculate the percentage within each season.
season_summary = (
    valid.groupby(
        ["Season", "Decade", "Position_Group"],
        as_index=False
    )
    .agg(
        Rotation_Players=("PLAYER_ID", "count"),
        Regular_Shooters=("Regular_4plus", "sum")
    )
)

season_summary["Shooter_Pct"] = (
    season_summary["Regular_Shooters"]
    / season_summary["Rotation_Players"]
    * 100
)

# Average the seasonal percentages by decade.
decades = (
    season_summary.groupby(
        ["Decade", "Position_Group"],
        as_index=False
    )
    .agg(
        Shooter_Pct=("Shooter_Pct", "mean"),
        Seasons=("Season", "nunique")
    )
)

decades.to_csv(
    SUMMARY_FILE,
    index=False
)

print("\nTHREE-POINT SHOOTING BY POSITION")
print(decades.round(2).to_string(index=False))


# ==========================================
# 8. PREPARE HEATMAP
# ==========================================

position_order = [
    "Guard",
    "Forward",
    "Center"
]

decade_order = [
    "1990s",
    "2000s",
    "2010s",
    "2020s"
]

heatmap_data = (
    decades.pivot(
        index="Position_Group",
        columns="Decade",
        values="Shooter_Pct"
    )
    .reindex(
        index=position_order,
        columns=decade_order
    )
)

if heatmap_data.isna().any().any():
    raise ValueError(
        "Missing position/decade combinations."
    )


# ==========================================
# 9. CREATE THE HEATMAP
# ==========================================

fig, ax = plt.subplots(figsize=(11, 6))

image = ax.imshow(
    heatmap_data.to_numpy(),
    cmap="YlGnBu",
    aspect="auto",
    vmin=0,
    vmax=100
)

ax.set_xticks(range(len(decade_order)))

ax.set_xticklabels(
    [
        "1990s",
        "2000s",
        "2010s",
        "2020s (to date)"
    ],
    fontsize=12
)

ax.set_yticks(range(len(position_order)))

ax.set_yticklabels(
    position_order,
    fontsize=12
)

for i in range(len(position_order)):
    for j in range(len(decade_order)):

        value = heatmap_data.iloc[i, j]

        ax.text(
            j,
            i,
            f"{value:.1f}%",
            ha="center",
            va="center",
            fontsize=15,
            fontweight="bold",
            color=(
                "white" if value >= 50
                else "#17202A"
            )
        )

colorbar = fig.colorbar(
    image,
    ax=ax,
    shrink=0.85,
    pad=0.025
)

colorbar.set_label(
    "Percentage of Rotation Players",
    fontsize=11
)

ax.set_title(
    "How Three-Point Shooting Spread Across NBA Positions",
    fontsize=16,
    fontweight="bold",
    pad=22
)

ax.set_xlabel("Decade", fontsize=12)

ax.set_ylabel(
    "Listed Primary Position",
    fontsize=12
)

fig.text(
    0.5,
    0.035,
    "Percentage of rotation players attempting 4+ threes per 36 minutes\n"
    "Rotation: 15+ MPG and 25%+ of team games | "
    "2020s include six seasons",
    ha="center",
    fontsize=9,
    color="gray"
)

plt.tight_layout(rect=[0, 0.10, 1, 1])

plt.savefig(
    GRAPH_FILE,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

print(f"\nHeatmap saved to: {GRAPH_FILE}")
print("Analysis complete!")
