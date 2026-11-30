
import time
from pathlib import Path

import pandas as pd

from nba_api.stats.endpoints import leaguedashptstats


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

RAW_FILE = DATA_DIR / "historical_drives.csv"
SUMMARY_FILE = DATA_DIR / "seasonal_drive_averages.csv"

SEASONS = [
    f"{year}-{(year + 1) % 100:02d}"
    for year in range(2014, 2026)
]

# Minimum acceptable tracking coverage
MIN_LEAGUE_COVERAGE = 99.0
MIN_TEAM_COVERAGE = 95.0

COLUMNS = [
    "TEAM_ID",
    "GP",
    "DRIVES",
    "DRIVE_FGA",
    "DRIVE_PASSES",
    "DRIVE_AST"
]


# ==========================================
# 2. LOAD OFFICIAL GAME COUNTS
# ==========================================

official = pd.read_csv(
    DATA_DIR / "shot_creation_team_seasons.csv"
)

official = official[
    ["Season", "TEAM_ID", "GP"]
].rename(
    columns={"GP": "Official_GP"}
)

if official.duplicated(
    ["Season", "TEAM_ID"]
).any():
    raise ValueError("Duplicate official team records")

if official["Official_GP"].isna().any():
    raise ValueError("Missing official game counts")

if (official["Official_GP"] <= 0).any():
    raise ValueError("Invalid official game counts")


# ==========================================
# 3. LOAD SAVED PROGRESS
# ==========================================

if RAW_FILE.exists():

    all_data = pd.read_csv(RAW_FILE)
    completed = set(all_data["Season"])

    print(
        f"Found {len(completed)} completed seasons."
    )

else:

    all_data = pd.DataFrame()
    completed = set()


# ==========================================
# 4. COLLECT DRIVE STATISTICS
# ==========================================

for season in SEASONS:

    if season in completed:

        print(f"Already saved: {season}")
        continue

    print("\n" + "=" * 55)
    print(f"Fetching drive data for {season}")
    print("=" * 55)

    # Retry temporary API failures
    for attempt in range(3):

        try:

            response = leaguedashptstats.LeagueDashPtStats(
                season=season,
                season_type_all_star="Regular Season",
                player_or_team="Team",
                pt_measure_type="Drives",
                per_mode_simple="Totals",
                timeout=60
            )

            df = response.get_data_frames()[0]

            if df.empty:
                raise ValueError("Empty API response")

            break

        except Exception as error:

            print(
                f"Attempt {attempt + 1} failed: {error}"
            )

            if attempt == 2:
                raise

            time.sleep(10)


    # ======================================
    # 5. VALIDATE API RESPONSE
    # ======================================

    missing = [
        col for col in COLUMNS
        if col not in df.columns
    ]

    if missing:

        print("Available columns:")
        print(df.columns.tolist())

        raise ValueError(
            f"Missing columns: {missing}"
        )

    df = df[COLUMNS].copy()

    df = df.apply(
        pd.to_numeric,
        errors="coerce"
    )

    if df.isna().any().any():
        raise ValueError("Missing numeric values")

    if (df < 0).any().any():
        raise ValueError("Negative statistics")

    if len(df) != 30:
        raise ValueError("Expected 30 teams")

    if df["TEAM_ID"].duplicated().any():
        raise ValueError("Duplicate team records")

    if (df["GP"] <= 0).any():
        raise ValueError("Invalid tracked game counts")

    if (df["DRIVES"] <= 0).any():
        raise ValueError("Invalid drive counts")

    df["Season"] = season


    # ======================================
    # 6. MATCH OFFICIAL GAME COUNTS
    # ======================================

    df = df.merge(
        official,
        on=["Season", "TEAM_ID"],
        how="left",
        validate="one_to_one"
    )

    if df["Official_GP"].isna().any():
        raise ValueError("Missing official game counts")

    if (df["GP"] > df["Official_GP"]).any():

        raise ValueError(
            f"Tracked games exceed official games: {season}"
        )

    # Calculate team-level coverage
    df["Tracking_Coverage"] = (
        df["GP"]
        / df["Official_GP"]
        * 100
    )

    df["Missing_Games"] = (
        df["Official_GP"] - df["GP"]
    )

    # Calculate league-wide coverage
    tracked_games = df["GP"].sum()
    official_games = df["Official_GP"].sum()

    coverage = (
        tracked_games / official_games * 100
    )

    minimum_team_coverage = (
        df["Tracking_Coverage"].min()
    )

    mismatch = df["Missing_Games"] > 0

    print(f"Official team games: {official_games}")
    print(f"Tracked team games: {tracked_games}")

    print(
        f"Missing team games: "
        f"{official_games - tracked_games}"
    )

    print(
        f"Teams with incomplete coverage: "
        f"{mismatch.sum()}"
    )

    print(f"League coverage: {coverage:.2f}%")

    print(
        f"Minimum team coverage: "
        f"{minimum_team_coverage:.2f}%"
    )

    if (
        coverage < MIN_LEAGUE_COVERAGE
        or minimum_team_coverage < MIN_TEAM_COVERAGE
    ):

        print(
            "WARNING: Coverage below research threshold."
        )

        print(
            "Saving season for review, but excluding "
            "it from main comparisons."
        )

    else:

        print("Coverage validation passed.")

    print(
        f"Total drives: {df['DRIVES'].sum():,.0f}"
    )

    print(
        f"Drives per tracked team game: "
        f"{df['DRIVES'].sum() / tracked_games:.2f}"
    )


    # ======================================
    # 7. SAVE SEASON DATA
    # ======================================

    all_data = pd.concat(
        [all_data, df],
        ignore_index=True
    )

    temp_file = RAW_FILE.with_suffix(".tmp")

    all_data.to_csv(
        temp_file,
        index=False
    )

    temp_file.replace(RAW_FILE)

    completed.add(season)

    print(f"Saved {season}")

    time.sleep(3)


# ==========================================
# 8. VALIDATE COMPLETE DATASET
# ==========================================

if set(all_data["Season"]) != set(SEASONS):
    raise ValueError("Incomplete season coverage")

if all_data.duplicated(
    ["Season", "TEAM_ID"]
).any():
    raise ValueError("Duplicate team-season records")

if not all_data.groupby(
    "Season"
)["TEAM_ID"].nunique().eq(30).all():

    raise ValueError("Incomplete team coverage")

if (all_data["GP"] <= 0).any():
    raise ValueError("Invalid tracked game counts")

if (all_data["Official_GP"] <= 0).any():
    raise ValueError("Invalid official game counts")

if (all_data["GP"] > all_data["Official_GP"]).any():
    raise ValueError("Invalid tracking coverage")

if (all_data["DRIVES"] <= 0).any():
    raise ValueError("Invalid drive counts")

# Recalculate coverage for all saved seasons
all_data["Tracking_Coverage"] = (
    all_data["GP"]
    / all_data["Official_GP"]
    * 100
)

all_data["Missing_Games"] = (
    all_data["Official_GP"] - all_data["GP"]
)


# ==========================================
# 9. CALCULATE SEASONAL TOTALS
# ==========================================

summary = (
    all_data.groupby(
        "Season",
        as_index=False
    )
    .agg(
        Official_Games=("Official_GP", "sum"),
        Tracked_Games=("GP", "sum"),
        Missing_Games=("Missing_Games", "sum"),
        Min_Team_Coverage=("Tracking_Coverage", "min"),
        Drives=("DRIVES", "sum"),
        Drive_FGA=("DRIVE_FGA", "sum"),
        Drive_Passes=("DRIVE_PASSES", "sum"),
        Drive_Assists=("DRIVE_AST", "sum")
    )
)

summary["Tracking_Coverage"] = (
    summary["Tracked_Games"]
    / summary["Official_Games"]
    * 100
)

summary["Coverage_Passed"] = (
    (summary["Tracking_Coverage"] >= MIN_LEAGUE_COVERAGE)
    & (summary["Min_Team_Coverage"] >= MIN_TEAM_COVERAGE)
)


# ==========================================
# 10. CALCULATE TACTICAL METRICS
# ==========================================

# Use tracked games rather than official games

summary["Drives_PerGame"] = (
    summary["Drives"]
    / summary["Tracked_Games"]
)

summary["Drive_Passes_PerGame"] = (
    summary["Drive_Passes"]
    / summary["Tracked_Games"]
)

summary["Drive_Assists_PerGame"] = (
    summary["Drive_Assists"]
    / summary["Tracked_Games"]
)

# Normalize by total drives

summary["Passes_Per100_Drives"] = (
    summary["Drive_Passes"]
    / summary["Drives"]
    * 100
)

summary["Assists_Per100_Drives"] = (
    summary["Drive_Assists"]
    / summary["Drives"]
    * 100
)

summary["FGA_Per100_Drives"] = (
    summary["Drive_FGA"]
    / summary["Drives"]
    * 100
)

summary = summary.sort_values("Season")

summary.to_csv(
    SUMMARY_FILE,
    index=False
)


# ==========================================
# 11. DISPLAY COVERAGE RESULTS
# ==========================================

print("\n" + "=" * 75)
print("TRACKING DATA COVERAGE")
print("=" * 75)

coverage_columns = [
    "Season",
    "Official_Games",
    "Tracked_Games",
    "Missing_Games",
    "Tracking_Coverage",
    "Min_Team_Coverage",
    "Coverage_Passed"
]

print(
    summary[coverage_columns]
    .round(2)
    .to_string(index=False)
)


# ==========================================
# 12. DISPLAY TACTICAL RESULTS
# ==========================================

display_columns = [
    "Season",
    "Drives_PerGame",
    "Drive_Passes_PerGame",
    "Drive_Assists_PerGame",
    "Passes_Per100_Drives",
    "Assists_Per100_Drives",
    "FGA_Per100_Drives"
]

# Only use seasons that pass coverage checks
valid = summary[
    summary["Coverage_Passed"]
].copy()

print("\n" + "=" * 75)
print("NBA DRIVE EVOLUTION")
print("=" * 75)

print(
    valid[display_columns]
    .round(2)
    .to_string(index=False)
)

excluded = summary.loc[
    ~summary["Coverage_Passed"],
    "Season"
].tolist()

if excluded:

    print("\nSeasons requiring further review:")
    print(excluded)


# ==========================================
# 13. COMPARE FIRST AND LAST VALID SEASONS
# ==========================================

if len(valid) >= 2:

    first = valid.iloc[0]
    last = valid.iloc[-1]

    print(
        f"\nCHANGE: "
        f"{first['Season']} TO {last['Season']}"
    )

    for column in display_columns[1:]:

        change = (
            last[column] - first[column]
        )

        print(f"{column}: {change:+.2f}")

else:

    print(
        "\nInsufficient validated seasons "
        "for historical comparison."
    )


print(f"\nRaw data saved: {RAW_FILE}")
print(f"Summary saved: {SUMMARY_FILE}")

print("\nAnalysis complete!")
