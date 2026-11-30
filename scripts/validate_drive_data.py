
import time
from pathlib import Path

import pandas as pd

from nba_api.stats.endpoints import leaguedashptstats


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

teams = pd.read_csv(
    DATA_DIR / "historical_drives.csv"
)

SEASONS = [
    "2017-18",
    "2018-19",
    "2023-24",
    "2024-25",
    "2025-26"
]

METRICS = [
    "DRIVES",
    "DRIVE_PASSES",
    "DRIVE_AST",
    "DRIVE_FGA"
]


# ==========================================
# 2. EXAMINE TEAM-LEVEL DISTRIBUTIONS
# ==========================================

teams["Drives_PerGame"] = (
    teams["DRIVES"] / teams["GP"]
)

teams["Passes_Per100_Drives"] = (
    teams["DRIVE_PASSES"]
    / teams["DRIVES"]
    * 100
)

distribution = (
    teams.groupby("Season")
    .agg(
        Minimum_Drives=("Drives_PerGame", "min"),
        Median_Drives=("Drives_PerGame", "median"),
        Maximum_Drives=("Drives_PerGame", "max"),
        Std_Deviation=("Drives_PerGame", "std")
    )
)

print("\nTEAM DRIVE DISTRIBUTION")

print(
    distribution.round(2).to_string()
)


# ==========================================
# 3. COMPARE INDIVIDUAL TEAM CHANGES
# ==========================================

comparison = teams.pivot(
    index="TEAM_ID",
    columns="Season",
    values="Drives_PerGame"
)

comparison["Change_2024"] = (
    comparison["2024-25"]
    - comparison["2023-24"]
)

comparison = comparison.sort_values(
    "Change_2024",
    ascending=False
)

print("\nTEAM-LEVEL CHANGE: 2023-24 TO 2024-25")

print(
    comparison[
        [
            "2023-24",
            "2024-25",
            "Change_2024"
        ]
    ].round(2).to_string()
)

print(
    "\nTeams recording more drives:",
    (comparison["Change_2024"] > 0).sum()
)

print(
    "Teams recording at least 10 additional drives:",
    (comparison["Change_2024"] >= 10).sum()
)

print(
    "Teams recording at least 20 additional drives:",
    (comparison["Change_2024"] >= 20).sum()
)


# ==========================================
# 4. CROSS-CHECK PLAYER-LEVEL STATISTICS
# ==========================================

results = []

for season in SEASONS:

    print(f"\nFetching player data: {season}")

    for attempt in range(3):

        try:

            response = (
                leaguedashptstats.LeagueDashPtStats(
                    season=season,
                    season_type_all_star="Regular Season",
                    player_or_team="Player",
                    pt_measure_type="Drives",
                    per_mode_simple="Totals",
                    timeout=60
                )
            )

            players = response.get_data_frames()[0]

            if players.empty:
                raise ValueError("Empty API response")

            break

        except Exception as error:

            print(
                f"Attempt {attempt + 1} failed: {error}"
            )

            if attempt == 2:
                raise

            time.sleep(10)

    required = ["PLAYER_ID"] + METRICS

    missing = [
        col for col in required
        if col not in players.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns: {missing}"
        )

    if players["PLAYER_ID"].isna().any():
        raise ValueError("Missing player identifiers")

    if players["PLAYER_ID"].duplicated().any():
        raise ValueError(
            "Duplicate player records require review"
        )

    for metric in METRICS:

        players[metric] = pd.to_numeric(
            players[metric],
            errors="coerce"
        )

    if players[METRICS].isna().any().any():
        raise ValueError("Missing player statistics")

    if (players[METRICS] < 0).any().any():
        raise ValueError("Negative player statistics")

    print(f"Player records: {len(players)}")

    season_teams = teams[
        teams["Season"] == season
    ]

    for metric in METRICS:

        team_total = season_teams[metric].sum()
        player_total = players[metric].sum()

        if team_total <= 0:
            raise ValueError("Invalid team total")

        difference = player_total - team_total

        difference_pct = (
            difference / team_total * 100
        )

        results.append({
            "Season": season,
            "Metric": metric,
            "Team_Total": team_total,
            "Player_Total": player_total,
            "Difference": difference,
            "Difference_Pct": difference_pct
        })

    time.sleep(3)


# ==========================================
# 5. DISPLAY AND SAVE VALIDATION
# ==========================================

validation = pd.DataFrame(results)

print("\nPLAYER VS TEAM STATISTICS")

print(
    validation.round(2).to_string(index=False)
)

validation.to_csv(
    DATA_DIR / "drive_data_validation.csv",
    index=False
)

print("\nValidation complete!")
