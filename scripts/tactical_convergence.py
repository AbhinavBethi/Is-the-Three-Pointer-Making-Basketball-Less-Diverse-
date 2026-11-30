from pathlib import Path

import numpy as np
import pandas as pd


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

results = []

for season in SEASONS:

    season_df = df[df["Season"] == season]

    # Create an offensive profile for each team

    profiles = season_df.pivot(
        index="TEAM_ID",
        columns="Play_Type_Code",
        values="POSS"
    )

    profiles = profiles.reindex(
        columns=PLAY_TYPES
    )

    # Validate coverage

    if profiles.shape != (30, 11):
        raise ValueError(
            f"Incomplete coverage: {season}"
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

    # Convert possessions into shares

    values = values / values.sum(
        axis=1, keepdims=True
    )

    # Calculate tactical distance between teams

    distances = (
        np.abs(
            values[:, None, :] -
            values[None, :, :]
        ).sum(axis=2) / 2
    ) * 100

    # Keep only unique team pairs

    pairs = distances[
        np.triu_indices(len(values), k=1)
    ]

    results.append({
        "Season": season,
        "Teams": len(values),
        "Team_Pairs": len(pairs),
        "Mean_Tactical_Distance": pairs.mean(),
        "Median_Tactical_Distance": np.median(pairs),
        "Minimum_Distance": pairs.min(),
        "Maximum_Distance": pairs.max()
    })


summary = pd.DataFrame(results)

summary.to_csv(
    ROOT / "data" / "tactical_convergence.csv",
    index=False
)

print("\nNBA TACTICAL CONVERGENCE")
print("=" * 80)

print(
    summary.round(2).to_string(index=False)
)

print("\nAnalysis completed successfully.")