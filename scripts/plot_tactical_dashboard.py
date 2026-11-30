
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from matplotlib.patches import (
    Rectangle,
    Circle,
    Arc,
    FancyArrowPatch,
    FancyBboxPatch
)

from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, PercentFormatter


# ==========================================
# 1. PROJECT SETUP
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

SEASONS = [
    f"{y}-{(y + 1) % 100:02d}"
    for y in range(2014, 2026)
]

ORANGE = "#B66A2C"
BLUE = "#246D9E"

INK = "#172C40"
MUTED = "#596C7E"
BG = "#F2F5F8"
EDGE = "#D8E1E9"

WOOD = "#F5EBDD"
COURTLINE = "#B4A48E"
DEF = "#758394"


# ==========================================
# 2. SELECTED PLAY TYPES
# ==========================================

# Each row pairs an interior-oriented
# and a perimeter-capable category.

PLAYS = [
    (
        "Postup",
        "Post-up",
        "Establish position near the basket.",
        ORANGE
    ),
    (
        "Spotup",
        "Spot-up",
        "Receive a pass in a scoring position.",
        BLUE
    ),
    (
        "Cut",
        "Cut",
        "Move off the ball toward the rim.",
        ORANGE
    ),
    (
        "OffScreen",
        "Off-screen",
        "Use an off-ball screen to get open.",
        BLUE
    ),
    (
        "OffRebound",
        "Putback",
        "Finish after an offensive rebound.",
        ORANGE
    ),
    (
        "Handoff",
        "Handoff",
        "Exchange the ball to create an opening.",
        BLUE
    ),
]


# ==========================================
# 3. LOAD AND VALIDATE DATA
# ==========================================

def load_data(path):

    df = pd.read_csv(path)

    required = {
        "Season",
        "TEAM_ID",
        "Play_Type_Code",
        "POSS_PCT"
    }

    if not required.issubset(df.columns):

        raise ValueError(
            f"Missing columns: "
            f"{sorted(required - set(df.columns))}"
        )

    codes = [p[0] for p in PLAYS]

    df = df.loc[
        df.Season.isin(SEASONS)
        & df.Play_Type_Code.isin(codes)
    ].copy()

    df["POSS_PCT"] = pd.to_numeric(
        df.POSS_PCT,
        errors="coerce"
    )

    if (
        df.TEAM_ID.isna().any()
        or not df.POSS_PCT.between(0, 1).all()
    ):

        raise ValueError(
            "Missing team IDs or invalid POSS_PCT fractions."
        )

    keys = ["Season", "Play_Type_Code"]

    if df.duplicated(keys + ["TEAM_ID"]).any():

        raise ValueError(
            "Duplicate team/play/season records."
        )

    expected = pd.MultiIndex.from_product(
        [SEASONS, codes],
        names=keys
    )

    coverage = (
        df.groupby(keys)
        .TEAM_ID.nunique()
        .reindex(expected, fill_value=0)
    )

    if not coverage.eq(30).all():

        raise ValueError(
            f"Incomplete team coverage:\n"
            f"{coverage[coverage.ne(30)]}"
        )

    print("Data validation passed!")
    print(f"Team-play-season records: {len(df)}")

    # Equal-weighted mean of team frequencies.

    return (
        df.groupby(keys)
        .POSS_PCT.mean()
        .mul(100)
        .unstack("Play_Type_Code")
        .reindex(SEASONS)
    )


# ==========================================
# 4. DRAW THE HALF COURT
# ==========================================

def draw_court(ax):

    # Court boundary

    ax.add_patch(
        Rectangle(
            (-25, 0),
            50,
            47,
            facecolor=WOOD,
            edgecolor=COURTLINE,
            lw=1.1
        )
    )

    # Paint

    ax.add_patch(
        Rectangle(
            (-8, 0),
            16,
            19,
            facecolor="#EBDCC5",
            edgecolor=COURTLINE,
            lw=0.9
        )
    )

    # Free-throw circle

    ax.add_patch(
        Circle(
            (0, 19),
            6,
            fill=False,
            ec=COURTLINE,
            lw=0.9
        )
    )

    # Basket

    ax.add_patch(
        Circle(
            (0, 5.25),
            0.75,
            fill=False,
            ec=ORANGE,
            lw=1.4
        )
    )

    # Backboard

    ax.plot(
        [-3, 3],
        [4, 4],
        color=COURTLINE,
        lw=1.4
    )

    # Restricted area

    ax.add_patch(
        Arc(
            (0, 5.25),
            8,
            8,
            theta1=0,
            theta2=180,
            color=COURTLINE,
            lw=0.8
        )
    )

    # Three-point line

    r = 23.75

    a = np.degrees(
        np.arccos(22 / r)
    )

    y = 5.25 + np.sqrt(
        r * r - 22 * 22
    )

    for x in (-22, 22):

        ax.plot(
            [x, x],
            [0, y],
            color=COURTLINE,
            lw=1
        )

    ax.add_patch(
        Arc(
            (0, 5.25),
            2 * r,
            2 * r,
            theta1=a,
            theta2=180 - a,
            color=COURTLINE,
            lw=1
        )
    )

    ax.set(
        xlim=(-26, 26),
        ylim=(48, -1),
        aspect="equal"
    )

    ax.axis("off")


# ==========================================
# 5. TACTICAL DIAGRAM HELPERS
# ==========================================

def player(ax, xy, number, color):

    ax.add_patch(
        Circle(
            xy,
            1.9,
            fc=color,
            ec="white",
            lw=0.9,
            zorder=6
        )
    )

    ax.text(
        *xy,
        str(number),
        color="white",
        fontsize=8,
        weight="bold",
        ha="center",
        va="center",
        zorder=7
    )


def defender(ax, xy):

    player(ax, xy, "X", DEF)


def arrow(
    ax,
    start,
    end,
    color,
    style="-",
    curve=0
):

    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=12,
            linewidth=1.8,
            linestyle=style,
            color=color,
            connectionstyle=f"arc3,rad={curve}",
            shrinkA=5,
            shrinkB=4,
            zorder=4
        )
    )


def screen(ax, x, y, color):

    ax.plot(
        [x - 2, x + 2],
        [y, y],
        color=color,
        lw=2.4,
        zorder=5
    )

    ax.plot(
        [x, x],
        [y, y + 2.5],
        color=color,
        lw=1.8,
        zorder=5
    )


# ==========================================
# 6. DRAW INDIVIDUAL PLAYS
# ==========================================

def draw_play(ax, code, color):

    draw_court(ax)

    # --------------------------------------
    # POST-UP
    # --------------------------------------

    if code == "Postup":

        player(ax, (18, 27), 1, color)
        player(ax, (10, 10), 5, color)

        defender(ax, (6, 9))

        arrow(
            ax,
            (18, 27),
            (10, 10),
            color,
            "--"
        )

        arrow(
            ax,
            (10, 10),
            (5, 15),
            color,
            curve=-0.25
        )

        arrow(
            ax,
            (5, 15),
            (0, 5.25),
            color,
            ":"
        )

    # --------------------------------------
    # CUT
    # --------------------------------------

    elif code == "Cut":

        player(ax, (-15, 30), 1, color)
        player(ax, (21, 23), 2, color)

        defender(ax, (16, 25))

        arrow(
            ax,
            (21, 23),
            (5, 9),
            color,
            curve=0.3
        )

        arrow(
            ax,
            (-15, 30),
            (5, 9),
            color,
            "--"
        )

        arrow(
            ax,
            (5, 9),
            (0, 5.25),
            color,
            ":"
        )

    # --------------------------------------
    # PUTBACK
    # --------------------------------------

    elif code == "OffRebound":

        player(ax, (-19, 28), 2, color)
        player(ax, (7, 11), 5, color)

        defender(ax, (-5, 9))

        arrow(
            ax,
            (-19, 28),
            (0, 5.25),
            DEF,
            ":"
        )

        arrow(
            ax,
            (0, 5.25),
            (7, 11),
            DEF,
            "--",
            0.35
        )

        arrow(
            ax,
            (7, 11),
            (0, 5.25),
            color,
            ":",
            0.35
        )

    # --------------------------------------
    # SPOT-UP
    # --------------------------------------

    elif code == "Spotup":

        player(ax, (-5, 24), 1, color)
        player(ax, (23.5, 8), 2, color)

        defender(ax, (-2, 17))
        defender(ax, (5, 12))

        arrow(
            ax,
            (-5, 24),
            (23.5, 8),
            color,
            "--"
        )

        arrow(
            ax,
            (23.5, 8),
            (0, 5.25),
            color,
            ":",
            0.12
        )

    # --------------------------------------
    # OFF-SCREEN
    # --------------------------------------

    elif code == "OffScreen":

        player(ax, (-10, 34), 1, color)
        player(ax, (12, 9), 2, color)
        player(ax, (15, 19), 5, color)

        defender(ax, (9, 13))

        screen(ax, 15, 22, color)

        arrow(
            ax,
            (12, 9),
            (22, 25),
            color,
            curve=-0.35
        )

        arrow(
            ax,
            (-10, 34),
            (22, 25),
            color,
            "--"
        )

        arrow(
            ax,
            (22, 25),
            (0, 5.25),
            color,
            ":",
            0.12
        )

    # --------------------------------------
    # HANDOFF
    # --------------------------------------

    elif code == "Handoff":

        player(ax, (9, 25), 5, color)
        player(ax, (23, 17), 2, color)

        defender(ax, (19, 19))

        arrow(
            ax,
            (23, 17),
            (11, 28),
            color,
            curve=0.1
        )

        arrow(
            ax,
            (9, 25),
            (11, 28),
            color,
            "--"
        )

        arrow(
            ax,
            (11, 28),
            (-1, 32),
            color,
            curve=-0.2
        )

        arrow(
            ax,
            (-1, 32),
            (0, 5.25),
            color,
            ":"
        )


# ==========================================
# 7. CREATE THE DASHBOARD
# ==========================================

def build_dashboard(summary):

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10
    })

    fig = plt.figure(
        figsize=(18, 12.6),
        facecolor=BG
    )

    # Main heading

    fig.text(
        0.05,
        0.968,
        "NBA OFFENSE  /  TACTICAL EVOLUTION",
        fontsize=11,
        color=MUTED,
        weight="bold",
        va="top"
    )

    fig.text(
        0.05,
        0.938,
        "Six ways NBA possessions end",
        fontsize=29,
        color=INK,
        weight="bold",
        va="top"
    )

    fig.text(
        0.05,
        0.894,
        "2014–15 to 2025–26  |  "
        "Regular-season possession frequency",
        fontsize=13,
        color=MUTED,
        va="top"
    )

    # --------------------------------------
    # COLUMN HEADINGS
    # --------------------------------------

    for x, label, color in [
        (0.05, "INTERIOR-ORIENTED", ORANGE),
        (0.515, "PERIMETER-CAPABLE", BLUE)
    ]:

        fig.text(
            x,
            0.848,
            label,
            fontsize=14,
            color=color,
            weight="bold",
            va="bottom"
        )

        fig.add_artist(
            Line2D(
                [x, x + 0.435],
                [0.839, 0.839],
                transform=fig.transFigure,
                color=color,
                lw=2
            )
        )

    # --------------------------------------
    # INDIVIDUAL DASHBOARD PANELS
    # --------------------------------------

    for i, (code, name, description, color) in enumerate(PLAYS):

        col = i % 2
        row = i // 2

        left = [0.05, 0.515][col]
        bottom = [0.602, 0.352, 0.102][row]

        w = 0.435
        h = 0.226

        values = summary[code].to_numpy()

        change = values[-1] - values[0]

        # White panel background

        fig.add_artist(
            FancyBboxPatch(
                (left, bottom),
                w,
                h,
                boxstyle=(
                    "round,pad=0.003,"
                    "rounding_size=0.009"
                ),
                transform=fig.transFigure,
                fc="white",
                ec=EDGE,
                lw=1,
                zorder=-1
            )
        )

        # Play name

        fig.text(
            left + 0.016,
            bottom + h - 0.017,
            name,
            fontsize=20,
            weight="bold",
            color=INK,
            va="top"
        )

        # Description

        fig.text(
            left + 0.016,
            bottom + h - 0.047,
            description,
            fontsize=10.5,
            color=MUTED,
            va="top"
        )

        # Percentage-point change

        fig.text(
            left + w - 0.016,
            bottom + h - 0.018,
            f"{change:+.2f} pp",
            fontsize=18,
            color=color,
            weight="bold",
            ha="right",
            va="top"
        )

        fig.text(
            left + w - 0.016,
            bottom + h - 0.044,
            "change since 2014–15",
            fontsize=9,
            color=MUTED,
            ha="right",
            va="top"
        )

        # ----------------------------------
        # COURT DIAGRAM
        # ----------------------------------

        ax_court = fig.add_axes([
            left + 0.012,
            bottom + 0.020,
            0.137,
            0.143
        ])

        draw_play(
            ax_court,
            code,
            color
        )

        # ----------------------------------
        # HISTORICAL LINE CHART
        # ----------------------------------

        ax = fig.add_axes([
            left + 0.191,
            bottom + 0.034,
            0.225,
            0.119
        ])

        x = np.arange(len(values))

        ax.fill_between(
            x,
            values,
            color=color,
            alpha=0.09
        )

        ax.plot(
            x,
            values,
            color=color,
            lw=2.3,
            marker="o",
            ms=3.4
        )

        # Highlight first and final seasons

        ax.scatter(
            [0, 11],
            values[[0, 11]],
            color=color,
            s=49,
            edgecolor="white",
            linewidth=1,
            zorder=4
        )

        # Endpoint annotations

        for j in [0, 11]:

            ax.annotate(
                f"{values[j]:.1f}%",
                (j, values[j]),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
                fontsize=10,
                color=color,
                weight="bold"
            )

        # Zero-based vertical axis

        upper = max(
            5,
            np.ceil(
                values.max() * 1.30 / 5
            ) * 5
        )

        ax.set(
            xlim=(-0.8, 11.8),
            ylim=(0, upper)
        )

        ax.set_xticks(
            [0, 3, 6, 9, 11],
            [
                "14–15",
                "17–18",
                "20–21",
                "23–24",
                "25–26"
            ]
        )

        ax.yaxis.set_major_locator(
            MaxNLocator(
                nbins=3,
                integer=True
            )
        )

        ax.yaxis.set_major_formatter(
            PercentFormatter(
                xmax=100,
                decimals=0
            )
        )

        ax.tick_params(
            axis="both",
            colors=MUTED,
            labelsize=9,
            length=0,
            pad=5
        )

        ax.grid(
            axis="y",
            color=EDGE,
            lw=0.7
        )

        ax.set_axisbelow(True)

        for spine in [
            "top",
            "right",
            "left"
        ]:

            ax.spines[spine].set_visible(False)

        ax.spines["bottom"].set_color(EDGE)

        fig.text(
            left + 0.191,
            bottom + 0.166,
            "Share of classified possessions",
            fontsize=9,
            color=MUTED,
            va="center"
        )

        print(
            f"{name:<12} "
            f"{values[0]:6.2f}% -> "
            f"{values[-1]:6.2f}%  "
            f"({change:+.2f} pp)"
        )

    # ======================================
    # 8. SHARED LEGEND
    # ======================================

    legend = [
        Line2D(
            [0],
            [0],
            color=INK,
            lw=1.8,
            ls=ls,
            label=label
        )
        for ls, label in [
            ("-", "Player movement"),
            ("--", "Pass / ball movement"),
            (":", "Shot")
        ]
    ]

    legend += [
        Line2D(
            [0],
            [0],
            marker="o",
            ls="",
            color=DEF,
            ms=7,
            label="Defender"
        ),
        Line2D(
            [0],
            [0],
            marker="|",
            ls="",
            color=INK,
            ms=10,
            label="Screen (T)"
        )
    ]

    fig.legend(
        handles=legend,
        loc="center",
        bbox_to_anchor=(0.5, 0.075),
        ncol=5,
        frameon=False,
        fontsize=10,
        handlelength=2.4
    )

    # ======================================
    # 9. SOURCE AND METHODOLOGY
    # ======================================

    fig.text(
        0.05,
        0.041,
        "Source: NBA / Synergy Sports. "
        "Equal-weighted mean of team-reported "
        "possession frequencies; 30 teams per season.",
        fontsize=10,
        color=MUTED
    )

    fig.text(
        0.05,
        0.022,
        "Illustrative diagrams, not tracked plays. "
        "Categories describe possession endings, "
        "not exclusive 2PT/3PT outcomes. "
        "Individual zero-based chart scales; "
        "pp = percentage points.",
        fontsize=9.5,
        color=MUTED
    )

    return fig


# ==========================================
# 10. EXECUTE AND SAVE
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        type=Path,
        default=(
            ROOT
            / "data"
            / "historical_playtypes.csv"
        )
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=(
            ROOT
            / "visualizations"
            / "tactical_evolution_dashboard.png"
        )
    )

    parser.add_argument(
        "--no-show",
        action="store_true"
    )

    args = parser.parse_args()

    summary = load_data(args.input)

    print("\nTACTICAL EVOLUTION SUMMARY")
    print("=" * 60)

    fig = build_dashboard(summary)

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fig.savefig(
        args.output,
        dpi=300,
        facecolor=BG
    )

    print(f"\nSaved: {args.output}")

    if not args.no_show:

        plt.show()

    plt.close(fig)


if __name__ == "__main__":

    main()
