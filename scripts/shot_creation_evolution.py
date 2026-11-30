
import time
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from nba_api.stats.endpoints import (
    leaguedashptstats,
    leaguedashteamstats
)


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data"
VIS_DIR = ROOT / "visualizations"

DATA_DIR.mkdir(exist_ok=True)
VIS_DIR.mkdir(exist_ok=True)

RAW_FILE = DATA_DIR / "shot_creation_team_seasons.csv"

SUMMARY_FILE = (
    DATA_DIR / "shot_creation_seasonal_averages.csv"
)

GRAPH_FILE = (
    VIS_DIR / "shot_creation_evolution.png"
)

SEASONS = [
    f"{year}-{(year + 1) % 100:02d}"
    for year in range(2014, 2026)
]


# ==========================================
# 2. API REQUEST WITH RETRIES
# ==========================================

def fetch_data(request_function):

    for attempt in range(3):

        try:

            response = request_function()
            df = response.get_data_frames()[0]

            if df.empty:
                raise ValueError("Empty API response")

            time.sleep(3)

            return df

        except Exception as error:

            print(
                f"Attempt {attempt + 1} failed: {error}"
            )

            if attempt == 2:
                raise

            time.sleep(10)


# ==========================================
# 3. VALIDATE TEAM DATA
# ==========================================

def validate_data(df, columns, label):

    missing = [
        col for col in columns
        if col not in df.columns
    ]

    if missing:

        print("Available columns:")
        print(df.columns.tolist())

        raise ValueError(
            f"{label}: Missing columns {missing}"
        )

    df = df[columns].copy()

    for col in columns:

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

    if df.isna().any().any():
        raise ValueError(f"{label}: Missing values")

    if len(df) != 30:
        raise ValueError(
            f"{label}: Expected 30 teams, got {len(df)}"
        )

    if df["TEAM_ID"].duplicated().any():
        raise ValueError(f"{label}: Duplicate teams")

    if (df < 0).any().any():
        raise ValueError(f"{label}: Negative values")

    return df


# ==========================================
# 4. LOAD SAVED PROGRESS
# ==========================================

if RAW_FILE.exists():

    all_data = pd.read_csv(RAW_FILE)

    completed = set(all_data["Season"])

else:

    all_data = pd.DataFrame()
    completed = set()


# ==========================================
# 5. COLLECT HISTORICAL DATA
# ==========================================

for season in SEASONS:

    if season in completed:

        print(f"Already saved: {season}")
        continue

    print("\n" + "=" * 55)
    print(f"COLLECTING {season}")
    print("=" * 55)

    # --------------------------------------
    # A. Catch-and-shoot statistics
    # --------------------------------------

    print("Fetching catch-and-shoot data...")

    catch = fetch_data(
        lambda: leaguedashptstats.LeagueDashPtStats(
            season=season,
            season_type_all_star="Regular Season",
            player_or_team="Team",
            pt_measure_type="CatchShoot",
            per_mode_simple="Totals",
            timeout=60
        )
    )

    catch = validate_data(
        catch,
        ["TEAM_ID", "GP", "CATCH_SHOOT_FG3A"],
        "Catch-and-shoot"
    )

    catch = catch.rename(
        columns={
            "GP": "Catch_GP",
            "CATCH_SHOOT_FG3A": "CatchShoot_3PA"
        }
    )

    # --------------------------------------
    # B. Pull-up statistics
    # --------------------------------------

    print("Fetching pull-up data...")

    pull = fetch_data(
        lambda: leaguedashptstats.LeagueDashPtStats(
            season=season,
            season_type_all_star="Regular Season",
            player_or_team="Team",
            pt_measure_type="PullUpShot",
            per_mode_simple="Totals",
            timeout=60
        )
    )

    pull = validate_data(
        pull,
        ["TEAM_ID", "GP", "PULL_UP_FG3A"],
        "Pull-up"
    )

    pull = pull.rename(
        columns={
            "GP": "Pull_GP",
            "PULL_UP_FG3A": "PullUp_3PA"
        }
    )

    # --------------------------------------
    # C. Traditional three-point statistics
    # --------------------------------------

    print("Fetching traditional team statistics...")

    official = fetch_data(
        lambda: leaguedashteamstats.LeagueDashTeamStats(
            season=season,
            season_type_all_star="Regular Season",
            per_mode_detailed="Totals",
            measure_type_detailed_defense="Base",
            timeout=60
        )
    )

    official = validate_data(
        official,
        ["TEAM_ID", "GP", "FG3A"],
        "Traditional statistics"
    )

    official = official.rename(
        columns={
            "FG3A": "Total_3PA"
        }
    )

    # --------------------------------------
    # D. Merge datasets
    # --------------------------------------

    merged = official.merge(
        catch,
        on="TEAM_ID",
        validate="one_to_one"
    )

    merged = merged.merge(
        pull,
        on="TEAM_ID",
        validate="one_to_one"
    )

    if len(merged) != 30:
        raise ValueError(
            f"Team matching failed for {season}"
        )

    if (merged["GP"] <= 0).any():
        raise ValueError("Invalid team game totals")

    merged["Season"] = season

    merged["Classified_3PA"] = (
        merged["CatchShoot_3PA"]
        + merged["PullUp_3PA"]
    )

    # --------------------------------------
    # E. Check statistical consistency
    # --------------------------------------

    total = merged["Total_3PA"].sum()

    classified = merged["Classified_3PA"].sum()

    if total <= 0:
        raise ValueError("Invalid official 3PA total")

    coverage = classified / total * 100

    print(f"\nOfficial 3PA: {total:,.0f}")
    print(f"Catch + pull-up 3PA: {classified:,.0f}")
    print(f"Classification coverage: {coverage:.2f}%")

    # Allow a small discrepancy between sources.
    if coverage > 100.5:

        raise ValueError(
            f"Tracking totals exceed official totals "
            f"for {season}"
        )

    game_mismatch = (
        merged["Catch_GP"].ne(merged["GP"])
        | merged["Pull_GP"].ne(merged["GP"])
    )

    if game_mismatch.any():

        print(
            f"WARNING: Tracking game counts differ "
            f"for {game_mismatch.sum()} teams."
        )

    # --------------------------------------
    # F. Save progress
    # --------------------------------------

    all_data = pd.concat(
        [all_data, merged],
        ignore_index=True
    )

    temp_file = RAW_FILE.with_suffix(".tmp")

    all_data.to_csv(temp_file, index=False)

    temp_file.replace(RAW_FILE)

    print(f"Saved {season}")


# ==========================================
# 6. VALIDATE COMPLETE DATASET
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


# ==========================================
# 7. CALCULATE LEAGUE-WIDE AVERAGES
# ==========================================

summary = (
    all_data.groupby(
        "Season",
        as_index=False
    )
    .agg(
        Team_Games=("GP", "sum"),
        Catch_Games=("Catch_GP", "sum"),
        Pull_Games=("Pull_GP", "sum"),
        CatchShoot_3PA=("CatchShoot_3PA", "sum"),
        PullUp_3PA=("PullUp_3PA", "sum"),
        Total_3PA=("Total_3PA", "sum")
    )
)

summary["CatchShoot_PerGame"] = (
    summary["CatchShoot_3PA"]
    / summary["Team_Games"]
)

summary["PullUp_PerGame"] = (
    summary["PullUp_3PA"]
    / summary["Team_Games"]
)

summary["Total_3PA_PerGame"] = (
    summary["Total_3PA"]
    / summary["Team_Games"]
)

summary["CatchShoot_Share"] = (
    summary["CatchShoot_3PA"]
    / summary["Total_3PA"]
    * 100
)

summary["PullUp_Share"] = (
    summary["PullUp_3PA"]
    / summary["Total_3PA"]
    * 100
)

summary["Classification_Coverage"] = (
    summary["CatchShoot_Share"]
    + summary["PullUp_Share"]
)

summary["Catch_Game_Coverage"] = (
    summary["Catch_Games"]
    / summary["Team_Games"]
    * 100
)

summary["Pull_Game_Coverage"] = (
    summary["Pull_Games"]
    / summary["Team_Games"]
    * 100
)

summary["Game_Mismatch_Teams"] = (
    summary["Season"].map(
        all_data.assign(
            mismatch=(
                all_data["Catch_GP"].ne(all_data["GP"])
                | all_data["Pull_GP"].ne(all_data["GP"])
            )
        ).groupby("Season")["mismatch"].sum()
    )
)

summary = summary.sort_values("Season")

summary.to_csv(
    SUMMARY_FILE,
    index=False
)


# ==========================================
# 8. DISPLAY RESULTS
# ==========================================

print("\nTHREE-POINT SHOT CREATION")

display_columns = [
    "Season",
    "CatchShoot_PerGame",
    "PullUp_PerGame",
    "Total_3PA_PerGame",
    "CatchShoot_Share",
    "PullUp_Share",
    "Classification_Coverage"
]

print(
    summary[display_columns]
    .round(2)
    .to_string(index=False)
)

print("\nTRACKING GAME COVERAGE")

print(
    summary[
        [
            "Season",
            "Catch_Game_Coverage",
            "Pull_Game_Coverage",
            "Game_Mismatch_Teams"
        ]
    ]
    .round(2)
    .to_string(index=False)
)


# ==========================================
# 9. CALCULATE GROWTH
# ==========================================

first = summary.iloc[0]
last = summary.iloc[-1]

catch_change = (
    last["CatchShoot_PerGame"]
    - first["CatchShoot_PerGame"]
)

pull_change = (
    last["PullUp_PerGame"]
    - first["PullUp_PerGame"]
)

total_change = (
    last["Total_3PA_PerGame"]
    - first["Total_3PA_PerGame"]
)

print("\nCHANGE BETWEEN FIRST AND LAST SEASONS")

print(
    f"Catch-and-shoot: {catch_change:+.2f} "
    "attempts per team game"
)

print(
    f"Pull-up: {pull_change:+.2f} "
    "attempts per team game"
)

print(
    f"Overall three-point attempts: "
    f"{total_change:+.2f} per team game"
)


# ==========================================
# 10. CREATE GROUPED BAR CHART
# ==========================================

fig, ax = plt.subplots(figsize=(15, 8))

x = np.arange(len(summary))
width = 0.38

catch_bars = ax.bar(
    x - width / 2,
    summary["CatchShoot_PerGame"],
    width,
    color="#2878B5",
    label="Catch-and-shoot threes"
)

pull_bars = ax.bar(
    x + width / 2,
    summary["PullUp_PerGame"],
    width,
    color="#E69F46",
    label="Pull-up threes"
)

ax.bar_label(
    catch_bars,
    fmt="%.1f",
    padding=4,
    fontsize=9
)

ax.bar_label(
    pull_bars,
    fmt="%.1f",
    padding=4,
    fontsize=9
)

ax.set_xticks(x)

ax.set_xticklabels(
    summary["Season"],
    rotation=40,
    ha="right"
)

ax.set_title(
    "How NBA Teams Create Three-Point Attempts",
    fontsize=19,
    fontweight="bold",
    pad=22
)

ax.set_ylabel(
    "Three-Point Attempts per Team Game",
    fontsize=12
)

ax.set_xlabel("Regular Season", fontsize=12)

ax.legend(
    loc="upper left",
    fontsize=11,
    frameon=False
)

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.25
)

ax.set_axisbelow(True)

max_value = summary[
    ["CatchShoot_PerGame", "PullUp_PerGame"]
].max().max()

ax.set_ylim(0, max_value * 1.22)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# Flag seasons with inconsistent game coverage.
incomplete = summary[
    summary["Game_Mismatch_Teams"] > 0
]

if not incomplete.empty:

    coverage_note = (
        "CAUTION: Tracking game coverage differs "
        "from official game counts in some seasons."
    )

else:

    coverage_note = (
        "Tracking and official team game counts match."
    )

fig.text(
    0.5,
    0.025,
    "Source: NBA Player Tracking and Traditional Statistics\n"
    "Tracked attempts divided by official team games | "
    "Not all three-point attempts are necessarily classified\n"
    + coverage_note,
    ha="center",
    fontsize=10,
    color="gray"
)

plt.tight_layout(rect=[0, 0.10, 1, 1])

plt.savefig(
    GRAPH_FILE,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

print(f"\nRaw data saved: {RAW_FILE}")
print(f"Summary saved: {SUMMARY_FILE}")
print(f"Visualization saved: {GRAPH_FILE}")
print("\nAnalysis complete!")
