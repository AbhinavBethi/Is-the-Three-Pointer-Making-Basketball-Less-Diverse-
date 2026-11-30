
import time
from pathlib import Path

import pandas as pd
from nba_api.stats.endpoints import leaguedashteamshotlocations


# Project folders
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

historical_file = DATA_DIR / "seasonal_three_point_rates.csv"
output_file = DATA_DIR / "historical_shot_zones.csv"

# Previously collected official NBA game-log totals
historical = pd.read_csv(historical_file)

# Resume previously downloaded seasons
if output_file.exists():
    results = pd.read_csv(output_file)
else:
    results = pd.DataFrame()

completed = (
    set(results["Season"])
    if not results.empty
    else set()
)

# Start after the problematic 1996-97 season
seasons = [
    f"{year}-{(year + 1) % 100:02d}"
    for year in range(1997, 2026)
]


for season in seasons:

    if season in completed:
        print(f"Already saved: {season}")
        continue

    print(f"\nFetching {season}...")

    response = leaguedashteamshotlocations.LeagueDashTeamShotLocations(
        season=season,
        season_type_all_star="Regular Season",
        distance_range="By Zone",
        per_mode_detailed="Totals",
        timeout=60
    )

    df = response.get_data_frames()[0]

    if df.empty:
        raise ValueError(f"No data returned for {season}")

    if df[("", "TEAM_ID")].duplicated().any():
        raise ValueError(f"Duplicate teams in {season}")

    # Calculate shot attempts by category
    paint = (
        df[("Restricted Area", "FGA")].sum()
        + df[("In The Paint (Non-RA)", "FGA")].sum()
    )

    midrange = df[("Mid-Range", "FGA")].sum()

    three_point = (
        df[("Left Corner 3", "FGA")].sum()
        + df[("Right Corner 3", "FGA")].sum()
        + df[("Above the Break 3", "FGA")].sum()
        + df[("Backcourt", "FGA")].sum()
    )

    total = paint + midrange + three_point

    # Compare against official game-log totals
    match = historical.loc[
        historical["Season"] == season
    ]

    if len(match) != 1:
        raise ValueError(f"Missing game-log totals: {season}")

    official_fga = int(match.iloc[0]["FGA"])
    official_3pa = int(match.iloc[0]["3PA"])

    fga_diff = int(total - official_fga)
    three_diff = int(three_point - official_3pa)

    fga_error_pct = abs(fga_diff) / official_fga * 100
    three_error_pct = abs(three_diff) / official_3pa * 100

    # Conservative screening threshold
    valid = (
        fga_error_pct <= 0.5
        and three_error_pct <= 0.5
    )

    new_row = pd.DataFrame([{
        "Season": season,
        "Paint": int(paint),
        "Midrange": int(midrange),
        "Three_Point": int(three_point),
        "Total_FGA": int(total),
        "Paint_Rate": paint / total * 100,
        "Midrange_Rate": midrange / total * 100,
        "Three_Point_Rate": three_point / total * 100,
        "FGA_Difference": fga_diff,
        "3PA_Difference": three_diff,
        "FGA_Error_Pct": fga_error_pct,
        "3PA_Error_Pct": three_error_pct,
        "Valid": bool(valid)
    }])

    results = pd.concat(
        [results, new_row],
        ignore_index=True
    )

    # Save after every season
    results.to_csv(output_file, index=False)

    status = "PASS" if valid else "REVIEW"

    print(
        f"{season}: "
        f"Paint {paint / total * 100:.1f}% | "
        f"Midrange {midrange / total * 100:.1f}% | "
        f"3PT {three_point / total * 100:.1f}%"
    )

    print(
        f"Validation: {status} "
        f"(FGA difference: {fga_diff}, "
        f"3PA difference: {three_diff})"
    )

    time.sleep(2)


# Final validation summary
print("\nHISTORICAL DATA COLLECTION COMPLETE")

print(f"Seasons collected: {len(results)}")

flagged = results[
    results["Valid"].astype(str).str.lower() != "true"
]

print(f"Seasons flagged for review: {len(flagged)}")

if not flagged.empty:
    print(
        flagged[
            ["Season", "FGA_Difference", "3PA_Difference"]
        ].to_string(index=False)
    )
