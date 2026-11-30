
import time
from pathlib import Path

import pandas as pd

from nba_api.stats.endpoints import synergyplaytypes


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

DATA_DIR.mkdir(exist_ok=True)

RAW_FILE = DATA_DIR / "historical_playtypes.csv"

SUMMARY_FILE = (
    DATA_DIR / "seasonal_playtype_averages.csv"
)

SEASONS = [
    f"{year}-{(year + 1) % 100:02d}"
    for year in range(2014, 2026)
]

PLAY_TYPES = {
    "Isolation": "Isolation",
    "Transition": "Transition",
    "PRBallHandler": "Pick & Roll - Ball Handler",
    "PRRollman": "Pick & Roll - Roll Man",
    "Postup": "Post-up",
    "Spotup": "Spot-up",
    "Handoff": "Handoff",
    "Cut": "Cut",
    "OffScreen": "Off-screen",
    "OffRebound": "Putback",
    "Misc": "Miscellaneous"
}


# ==========================================
# 2. LOAD SAVED PROGRESS
# ==========================================

if RAW_FILE.exists():

    all_data = pd.read_csv(RAW_FILE)

    completed = set(
        zip(
            all_data["Season"],
            all_data["Play_Type_Code"]
        )
    )

    print(
        f"Found {len(completed)} completed requests."
    )

else:

    all_data = pd.DataFrame()
    completed = set()


# ==========================================
# 3. FETCH PLAY-TYPE DATA
# ==========================================

total_requests = len(SEASONS) * len(PLAY_TYPES)

for season in SEASONS:

    print("\n" + "=" * 60)
    print(f"SEASON: {season}")
    print("=" * 60)

    for play_code, play_name in PLAY_TYPES.items():

        if (season, play_code) in completed:

            print(f"Already saved: {play_name}")
            continue

        print(
            f"\n[{len(completed) + 1}/{total_requests}] "
            f"Fetching {season} - {play_name}"
        )

        # Retry temporary API failures.
        for attempt in range(3):

            try:

                response = (
                    synergyplaytypes.SynergyPlayTypes(
                        league_id="00",
                        per_mode_simple="Totals",
                        player_or_team_abbreviation="T",
                        season=season,
                        season_type_all_star="Regular Season",
                        play_type_nullable=play_code,
                        type_grouping_nullable="offensive",
                        timeout=60
                    )
                )

                df = response.get_data_frames()[0]

                if df.empty:

                    raise ValueError(
                        "No data returned."
                    )

                break

            except Exception as error:

                print(
                    f"Attempt {attempt + 1} failed: "
                    f"{error}"
                )

                if attempt == 2:

                    raise RuntimeError(
                        f"Unable to collect "
                        f"{season} - {play_name}"
                    ) from error

                time.sleep(10)


        # ==================================
        # 4. VALIDATE API RESPONSE
        # ==================================

        required_columns = [
            "TEAM_ID",
            "TEAM_NAME",
            "PLAY_TYPE",
            "GP",
            "POSS",
            "POSS_PCT",
            "FGA",
            "FGM",
            "PTS",
            "PPP"
        ]

        missing_columns = [
            column
            for column in required_columns
            if column not in df.columns
        ]

        if missing_columns:

            raise ValueError(
                f"Missing columns: {missing_columns}"
            )

        df = df[required_columns].copy()

        if len(df) != 30:

            raise ValueError(
                f"Expected 30 team records, "
                f"received {len(df)} for "
                f"{season} - {play_name}"
            )

        if df["TEAM_ID"].isna().any():

            raise ValueError("Missing team identifiers.")

        if df["TEAM_ID"].duplicated().any():

            raise ValueError(
                "Duplicate team records detected."
            )

        returned_types = set(
            df["PLAY_TYPE"].astype(str).str.lower()
        )

        if returned_types != {play_code.lower()}:

            raise ValueError(
                f"Unexpected play types: {returned_types}"
            )

        numeric_columns = [
            "GP",
            "POSS",
            "POSS_PCT",
            "FGA",
            "FGM",
            "PTS",
            "PPP"
        ]

        for column in numeric_columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        if df[numeric_columns].isna().any().any():

            raise ValueError(
                f"Missing numeric data: "
                f"{season} - {play_name}"
            )

        if (df[numeric_columns] < 0).any().any():

            raise ValueError(
                "Negative statistics detected."
            )

        if not df["POSS_PCT"].between(0, 1).all():

            raise ValueError(
                "Invalid possession frequency."
            )


        # ==================================
        # 5. SAVE DATA
        # ==================================

        df["Season"] = season
        df["Play_Type_Code"] = play_code
        df["Play_Type_Name"] = play_name

        all_data = pd.concat(
            [all_data, df],
            ignore_index=True
        )

        # Save after every successful request.
        # Temporary file prevents partial CSV writes.
        temp_file = RAW_FILE.with_suffix(".tmp")

        all_data.to_csv(
            temp_file,
            index=False
        )

        temp_file.replace(RAW_FILE)

        completed.add((season, play_code))

        print(f"Team records: {len(df)}")

        print(
            f"Average team frequency: "
            f"{df['POSS_PCT'].mean() * 100:.2f}%"
        )

        time.sleep(3)


# ==========================================
# 6. VALIDATE COMPLETE DATASET
# ==========================================

print("\n" + "=" * 60)
print("DATASET VALIDATION")
print("=" * 60)

expected_requests = {
    (season, play_code)
    for season in SEASONS
    for play_code in PLAY_TYPES
}

missing_requests = expected_requests - completed

if missing_requests:

    raise ValueError(
        f"Missing requests: {missing_requests}"
    )

expected_records = (
    len(SEASONS) * len(PLAY_TYPES) * 30
)

print(f"Expected records: {expected_records}")
print(f"Collected records: {len(all_data)}")

if len(all_data) != expected_records:

    raise ValueError(
        "Unexpected total number of records."
    )

if all_data.duplicated(
    ["Season", "TEAM_ID", "Play_Type_Code"]
).any():

    raise ValueError(
        "Duplicate team-season-play-type records."
    )


# Every team should have all 11 play types.

coverage = (
    all_data.groupby(
        ["Season", "TEAM_ID"]
    )["Play_Type_Code"]
    .nunique()
)

if not coverage.eq(len(PLAY_TYPES)).all():

    raise ValueError(
        "Incomplete team play-type coverage."
    )


# Check whether the reported play-type
# frequencies approximately sum to 100%.

frequency_check = (
    all_data.groupby(
        ["Season", "TEAM_ID"]
    )["POSS_PCT"]
    .sum()
)

print("\nPossession frequency validation:")

print(
    f"Minimum total: "
    f"{frequency_check.min() * 100:.2f}%"
)

print(
    f"Maximum total: "
    f"{frequency_check.max() * 100:.2f}%"
)

print(
    f"Average total: "
    f"{frequency_check.mean() * 100:.2f}%"
)

# Allow a small tolerance for rounding.

invalid = frequency_check[
    ~frequency_check.between(0.98, 1.02)
]

if not invalid.empty:

    print("\nUnexpected frequency totals:")
    print(invalid.head(20))

    raise ValueError(
        "Play-type frequencies require review."
    )


# ==========================================
# 7. CALCULATE LEAGUE-WIDE PLAY-TYPE SHARE
# ==========================================

season_summary = (
    all_data.groupby(
        [
            "Season",
            "Play_Type_Code",
            "Play_Type_Name"
        ],
        as_index=False
    )
    .agg(
        Possessions=("POSS", "sum"),
        Average_Team_Frequency=("POSS_PCT", "mean"),
        Teams=("TEAM_ID", "nunique")
    )
)

season_totals = (
    season_summary.groupby("Season")["Possessions"]
    .transform("sum")
)

# Percentage of all classified possessions
# belonging to each play type.

season_summary["Possession_Share"] = (
    season_summary["Possessions"]
    / season_totals
    * 100
)

season_summary["Average_Team_Frequency"] *= 100

season_summary.to_csv(
    SUMMARY_FILE,
    index=False
)


# ==========================================
# 8. DISPLAY RESULTS
# ==========================================

comparison = season_summary.pivot(
    index="Play_Type_Name",
    columns="Season",
    values="Possession_Share"
)

comparison["Change_pp"] = (
    comparison["2025-26"]
    - comparison["2014-15"]
)

comparison = comparison.sort_values(
    "Change_pp",
    ascending=False
)

print("\n" + "=" * 60)
print("NBA OFFENSIVE PLAY-TYPE EVOLUTION")
print("=" * 60)

print(
    comparison[
        ["2014-15", "2025-26", "Change_pp"]
    ]
    .round(2)
    .to_string()
)

print("\nAll seasonal play-type percentages:")

print(
    comparison.round(2).to_string()
)

print(f"\nRaw data saved: {RAW_FILE}")
print(f"Summary saved: {SUMMARY_FILE}")

print("\nAnalysis complete!")
