
import time
from pathlib import Path

import pandas as pd
from nba_api.stats.endpoints import leaguegamelog


# --------------------------------
# 1. Project setup
# --------------------------------

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

DATA_DIR.mkdir(exist_ok=True)

output_file = DATA_DIR / "roster_team_seasons.csv"

seasons = [
    f"{year}-{(year + 1) % 100:02d}"
    for year in range(1990, 2026)
]

# Resume if interrupted
if output_file.exists():
    results = pd.read_csv(output_file)
else:
    results = pd.DataFrame()

completed = (
    set(results["Season"])
    if not results.empty
    else set()
)


# --------------------------------
# 2. Fetch historical player data
# --------------------------------

for season in seasons:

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
        raise ValueError(f"No data returned: {season}")

    if df.duplicated(
        ["GAME_ID", "PLAYER_ID", "TEAM_ID"]
    ).any():
        raise ValueError(f"Duplicate records: {season}")

    df["MIN"] = pd.to_numeric(df["MIN"])
    df["FG3A"] = pd.to_numeric(df["FG3A"])

    # Count games played by each team
    team_games = (
        df.groupby("TEAM_ID")["GAME_ID"]
        .nunique()
        .rename("Team_Games")
        .reset_index()
    )

    # Aggregate player-game records
    players = (
        df.groupby(
            ["TEAM_ID", "TEAM_ABBREVIATION", "PLAYER_ID"],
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

    players["MPG"] = (
        players["Minutes"] / players["Games"]
    )

    players["3PA_Per36"] = (
        players["Three_Attempts"]
        / players["Minutes"].replace(0, float("nan"))
        * 36
    )

    # Rotation player definition
    rotation = players[
        (players["Games"] / players["Team_Games"] >= 0.25)
        & (players["MPG"] >= 15)
    ].copy()

    # Different three-point volume thresholds
    for threshold in [2, 4, 6]:
        rotation[f"Shooters_{threshold}plus"] = (
            rotation["3PA_Per36"] >= threshold
        ).astype(int)

    # Team-level summary
    teams = (
        rotation.groupby(
            ["TEAM_ID", "TEAM_ABBREVIATION"],
            as_index=False
        )
        .agg(
            Rotation_Players=("PLAYER_ID", "count"),
            Shooters_2plus=("Shooters_2plus", "sum"),
            Shooters_4plus=("Shooters_4plus", "sum"),
            Shooters_6plus=("Shooters_6plus", "sum")
        )
    )

    teams["Season"] = season

    if teams["TEAM_ID"].nunique() != df["TEAM_ID"].nunique():
        raise ValueError(f"Missing team rotation: {season}")

    results = pd.concat(
        [results, teams],
        ignore_index=True
    )

    # Save after each successful season
    results.to_csv(output_file, index=False)

    print(
        f"{season}: "
        f"2+ shooters = {teams['Shooters_2plus'].mean():.2f} | "
        f"4+ shooters = {teams['Shooters_4plus'].mean():.2f} | "
        f"6+ shooters = {teams['Shooters_6plus'].mean():.2f}"
    )

    time.sleep(2)


# --------------------------------
# 3. Calculate season averages
# --------------------------------

season_averages = (
    results.groupby("Season", as_index=False)
    .agg(
        Rotation_Players=("Rotation_Players", "mean"),
        Shooters_2plus=("Shooters_2plus", "mean"),
        Shooters_4plus=("Shooters_4plus", "mean"),
        Shooters_6plus=("Shooters_6plus", "mean")
    )
)

season_averages["Decade"] = (
    season_averages["Season"].str[:3] + "0s"
)

season_averages.to_csv(
    DATA_DIR / "roster_season_averages.csv",
    index=False
)


# --------------------------------
# 4. Calculate decade averages
# --------------------------------

decades = (
    season_averages.groupby("Decade", as_index=False)
    .agg(
        Rotation_Players=("Rotation_Players", "mean"),
        Shooters_2plus=("Shooters_2plus", "mean"),
        Shooters_4plus=("Shooters_4plus", "mean"),
        Shooters_6plus=("Shooters_6plus", "mean"),
        Seasons=("Season", "count")
    )
)

decades.to_csv(
    DATA_DIR / "roster_decade_averages.csv",
    index=False
)

print("\nNBA ROSTER EVOLUTION BY DECADE")
print(decades.round(2).to_string(index=False))

print("\nSeasons collected:", len(season_averages))
print("Analysis complete!")
