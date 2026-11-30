from pathlib import Path

import numpy as np
import pandas as pd


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

df = pd.read_csv(
    ROOT / "data" / "historical_playtypes.csv"
)

PLAY_TYPES = [
    "Isolation",
    "Transition",
    "PRBallHandler",
    "PRRollman",
    "Postup",
    "Spotup",
    "Handoff",
    "Cut",
    "OffScreen",
    "OffRebound",
    "Misc"
]

SEASONS = [
    f"{y}-{(y + 1) % 100:02d}"
    for y in range(2014, 2026)
]

team_results = []


# ==========================================
# 2. ANALYSE EACH SEASON
# ==========================================

for season in SEASONS:

    season_df = df[df["Season"] == season]

    profiles = season_df.pivot(
        index=["TEAM_ID", "TEAM_NAME"],
        columns="Play_Type_Code",
        values="POSS"
    )

    profiles = profiles.reindex(
        columns=PLAY_TYPES
    )

    # Validate data

    if profiles.shape != (30, 11):
        raise ValueError(
            f"Incomplete data: {season}"
        )

    values = profiles.to_numpy(dtype=float)

    if (
        not np.isfinite(values).all()
        or (values < 0).any()
        or (values.sum(axis=1) <= 0).any()
    ):
        raise ValueError(
            f"Invalid possessions: {season}"
        )


    # ======================================
    # 3. CALCULATE TEAM-LEVEL METRICS
    # ======================================

    for (team_id, team_name), row in profiles.iterrows():

        possessions = row.to_numpy(dtype=float)

        probabilities = (
            possessions / possessions.sum()
        )

        # Shannon entropy
        # Ignore zero probabilities

        positive = probabilities[
            probabilities > 0
        ]

        entropy = -np.sum(
            positive * np.log(positive)
        )

        # Normalize entropy to a 0-100 scale

        normalized_entropy = (
            entropy / np.log(len(PLAY_TYPES))
        ) * 100

        # Effective number of play types

        effective_play_types = np.exp(entropy)

        # Concentration of offensive possessions

        sorted_shares = np.sort(
            probabilities
        )[::-1]

        top_1_share = sorted_shares[0] * 100

        top_3_share = (
            sorted_shares[:3].sum() * 100
        )

        team_results.append({
            "Season": season,
            "TEAM_ID": team_id,
            "TEAM_NAME": team_name,
            "Normalized_Entropy": normalized_entropy,
            "Effective_Play_Types": effective_play_types,
            "Top_1_Play_Share": top_1_share,
            "Top_3_Play_Share": top_3_share,
            "Most_Used_Play": PLAY_TYPES[
                np.argmax(probabilities)
            ]
        })


# ==========================================
# 4. CREATE SEASONAL SUMMARY
# ==========================================

team_df = pd.DataFrame(team_results)

summary = team_df.groupby(
    "Season"
).agg(
    Teams=("TEAM_ID", "nunique"),

    Mean_Entropy=(
        "Normalized_Entropy", "mean"
    ),

    Minimum_Entropy=(
        "Normalized_Entropy", "min"
    ),

    Maximum_Entropy=(
        "Normalized_Entropy", "max"
    ),

    Mean_Effective_Play_Types=(
        "Effective_Play_Types", "mean"
    ),

    Mean_Top_1_Share=(
        "Top_1_Play_Share", "mean"
    ),

    Mean_Top_3_Share=(
        "Top_3_Play_Share", "mean"
    )

).reset_index()


# ==========================================
# 5. SAVE RESULTS
# ==========================================

team_df.to_csv(
    ROOT / "data" / "offensive_diversity_team_seasons.csv",
    index=False
)

summary.to_csv(
    ROOT / "data" / "offensive_diversity_seasonal.csv",
    index=False
)


# ==========================================
# 6. DISPLAY RESULTS
# ==========================================

print("\nNBA OFFENSIVE DIVERSITY")
print("=" * 100)

print(
    summary.round(2).to_string(index=False)
)

print("\nAnalysis completed successfully.")