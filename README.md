# Is the Three-Pointer Making Basketball Less Diverse?

A data-driven investigation into the evolution of NBA basketball from
1990–91 to 2025–26, exploring how the rise of the three-pointer has
accompanied changes in shot selection, roster construction, offensive
tactics and tactical diversity.

## Project Overview

The three-pointer has become an increasingly important part of modern
basketball. But has this evolution come at the expense of offensive
diversity?

This research examines historical NBA data across 36 regular seasons
to investigate how offensive basketball has evolved, whether teams
are becoming tactically similar, and whether individual offenses are
becoming increasingly concentrated around a smaller selection of
preferred play types.

Rather than attempting to validate a predetermined narrative, this
project focuses on drawing conclusions from observed statistical trends.

## Research Questions

- How has NBA shot selection evolved across decades?
- Has the rise of the three-pointer come at the expense of the midrange?
- How has three-point shooting changed roster construction?
- How have shooting responsibilities evolved across player positions?
- Which offensive play types have gained or lost prominence?
- Are NBA teams becoming increasingly similar in their offensive approaches?
- Are individual NBA offenses becoming less diverse?

## Key Findings

| Metric | Earlier Period | Latest Period |
|---|---:|---:|
| Three-point attempt share | 14.9% | 40.2% |
| Midrange attempt share | 37.7% | 11.4% |
| Rotation players attempting 4+ threes per 36 minutes (per team) | 1.57 | 8.36 |
| Guards attempting 4+ threes per 36 minutes | 28.7% | 82.5% |
| Forwards attempting 4+ threes per 36 minutes | 10.0% | 70.1% |
| Centers attempting 4+ threes per 36 minutes | 2.1% | 26.6% |
| Post-up possession share | 8.5% | 3.4% |
| Spot-up possession share | 19.2% | 24.3% |
| Offensive diversity score | 94.30 | 89.56 |
| Top three play types' possession share | 48.49% | 58.19% |

Shot selection and roster statistics compare the 1990s with the
2020s through 2025–26. Midrange data begins in 1998–99 following
data validation. Tactical statistics compare 2014–15 with 2025–26.

## Research and Visualizations

### 1. The Rise of the Three-Pointer

![Two vs Three Point Attempts](visualizations/two_vs_three_point_attempts_by_decade.png)

Three-point attempts have grown from 14.9% of total field goal attempts
in the 1990s to 40.2% in the 2020s, demonstrating a substantial shift
in NBA shot selection.

### 2. The Disappearing Midrange

![Shot Zone Evolution](visualizations/paint_midrange_three_point_evolution.png)

The midrange has experienced a relative decline of approximately 69.8%
in its share of field goal attempts, while the proportion of attempts
from the paint has remained relatively stable.

This suggests that the rise of three-point shooting has primarily
coincided with a decline in midrange attempts rather than the
disappearance of interior scoring opportunities.

### 3. The Transformation of NBA Rosters

![Roster Evolution](visualizations/roster_shooting_volume_by_decade.png)

The average number of rotation players attempting at least four
three-pointers per 36 minutes has increased from 1.57 to 8.36 per team.

Three-point shooting has evolved from being a specialised skill to
becoming an increasingly widespread responsibility across NBA rosters.

### 4. The Evolution of Positional Responsibilities

![Positional Shooting Evolution](visualizations/position_shooting_heatmap.png)

Three-point shooting volume has increased across all three primary
position groups.

Forwards experienced the largest percentage-point increase in the
proportion of rotation players attempting at least four threes per
36 minutes, growing from 10.0% to 70.1%.

The percentage of centers meeting this threshold in the modern NBA
is now approaching that of guards in the 1990s.

### 5. The Evolution of Offensive Tactics

![Offensive Play Type Evolution](visualizations/playtype_evolution_dumbbell.png)

An analysis of 11 offensive play types between 2014–15 and 2025–26
reveals significant changes in possession-ending tendencies.

- Spot-up: +5.09 percentage points
- Transition: +4.66 percentage points
- Handoff: +0.71 percentage points
- Off-screen: -1.39 percentage points
- Pick-and-roll (roll man): -1.44 percentage points
- Post-up: -5.12 percentage points

The nearly identical magnitude of the growth in spot-ups and the
decline in post-ups highlights the changing offensive tendencies
of NBA teams, although it does not establish direct replacement.

### 6. Interior-Oriented vs Perimeter-Capable Actions

![Tactical Evolution Dashboard](visualizations/tactical_evolution_dashboard.png)

A closer examination of six possession-ending play types:

**Interior-oriented:**
- Post-up
- Cut
- Putback

**Perimeter-capable:**
- Spot-up
- Off-screen
- Handoff

While traditional post-up possessions have experienced a considerable
decline, not every perimeter-capable action has benefited from the
three-point revolution.

The diagrams represent illustrative basketball actions rather than
individually tracked offensive sequences.

### 7. How Teams Create Three-Point Opportunities

![Shot Creation Evolution](visualizations/shot_creation_evolution.png)

Catch-and-shoot three-point attempts have increased from 17.0 to
26.5 per team per game, while pull-up three-point attempts have
increased from 5.0 to 9.9.

Catch-and-shoot attempts have remained the more frequently used
method throughout the study period, accounting for approximately
66% of the combined growth across these two shot-creation categories.

### 8. Are NBA Teams Becoming More Tactically Similar?

![Tactical Convergence](visualizations/tactical_convergence.png)

Tactical similarity was measured by comparing the offensive
possession distributions of all 30 NBA teams across 11 play types,
producing 435 unique team comparisons per season.

Average tactical distance declined from 11.59 in 2018–19 to 9.13
in 2023–24, indicating increasing similarity between teams.

However, this trend has reversed in recent seasons, with tactical
distance recovering to 10.42 in 2025–26.

This challenges the assumption that NBA teams are continuously
becoming more tactically similar.

### 9. Are Individual NBA Offenses Losing Diversity?

![Offensive Diversity](visualizations/offensive_diversity.png)

Using normalised Shannon entropy and possession concentration,
this analysis examines how evenly individual teams distribute
their possessions across different offensive play types.

- Offensive diversity declined from 94.30 to 89.56.
- The average possession share of each team's three most frequently
  used play types increased from 48.49% to 58.19%.
- Offensive diversity declined in every season of the study period.

Despite the recent recovery in tactical differences between teams,
individual offenses continue to become increasingly concentrated
around their preferred actions.

## Methodology

### Data Collection

Historical NBA data was collected programmatically using Python
and the `nba_api` library.

The research incorporates:

- Historical team and player game logs
- Field goal attempts and shot distribution
- Player positions and rotation statistics
- Offensive play-type possession frequencies
- Catch-and-shoot and pull-up tracking statistics

### Data Coverage

| Analysis | Period |
|---|---|
| Shot selection | 1990–91 to 2025–26 |
| Shot zones | 1998–99 to 2025–26 |
| Roster construction | 1990–91 to 2025–26 |
| Positional shooting | 1990–91 to 2025–26 |
| Offensive play types | 2014–15 to 2025–26 |
| Shot creation | 2014–15 to 2025–26 |
| Tactical convergence | 2014–15 to 2025–26 |
| Offensive diversity | 2014–15 to 2025–26 |

### Statistical Techniques

#### Shot Attempt Distribution

Three-point attempt rate is calculated as:

`3PA Share = (3PA / FGA) × 100`

#### Rotation Player Classification

A player qualifies as a rotation player if they:

- Average at least 15 minutes per game with their team.
- Appear in at least 25% of their team's games.

Shooting volume is standardised using three-point attempts per
36 minutes to account for differences in playing time.

`3PA per 36 = (Total 3PA / Total Minutes) × 36`

Players are evaluated across three overlapping shooting thresholds:

- At least 2 three-point attempts per 36 minutes
- At least 4 three-point attempts per 36 minutes
- At least 6 three-point attempts per 36 minutes

#### Tactical Convergence

Pairwise total variation distance is used to measure the difference
between teams' offensive possession distributions.

For two normalised offensive profiles, P and Q:

`TVD(P, Q) = 0.5 × Σ |P(i) - Q(i)| × 100`

Lower values indicate greater tactical similarity between teams.

#### Offensive Diversity

Normalised Shannon entropy measures how evenly teams distribute
their possessions across 11 offensive play types.

`H = -Σ p(i) × ln(p(i))`

`Normalised Entropy = (H / ln(11)) × 100`

A score of 100 represents an equal distribution across all play types,
while a score of 0 represents complete concentration in one play type.

#### Offensive Concentration

Offensive concentration is measured using the combined possession
share of each team's three most frequently used play types.

This provides a complementary measure of offensive diversity.

### Data Validation

The research incorporates validation procedures including:

- Cross-referencing shot-zone statistics with official game-log totals
- Identifying missing and duplicate observations
- Validating team coverage across seasons
- Checking possession-frequency distributions
- Comparing tracking data coverage with official games played
- Excluding historical shot-zone observations that fail validation

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Data collection and statistical analysis |
| Pandas | Data cleaning, aggregation and transformation |
| NumPy | Mathematical and statistical computations |
| Matplotlib | Data visualization |
| NBA API | Historical NBA data collection |
| Git and GitHub | Version control and research documentation |

## Repository Structure

```text
Is-the-Three-Pointer-Making-Basketball-Less-Diverse-/
│
├── data/
│   └── Historical and processed research datasets
│
├── scripts/
│   └── Data collection, validation, analysis and visualization
│
├── visualizations/
│   └── Research charts and tactical dashboards
│
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Usage

Clone the repository:

```bash
git clone https://github.com/AbhinavBethi/Is-the-Three-Pointer-Making-Basketball-Less-Diverse-.git

cd Is-the-Three-Pointer-Making-Basketball-Less-Diverse-
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Example analysis commands, executed from the project root:

```bash
python scripts/shot_evolution.py
python scripts/roster_evolution.py
python scripts/position_evolution.py
python scripts/playtype_evolution.py
python scripts/shot_creation_evolution.py
python scripts/tactical_convergence.py
python scripts/offensive_diversity.py
```

Some scripts require previously collected datasets. Data collection
scripts should be executed before their dependent analyses and
visualization scripts.

Historical data collection may take considerable time due to NBA API
request limits, timeouts and endpoint availability.

## Research Limitations

- Offensive play types describe classified possession-ending actions,
  not complete offensive sequences or every tactical action performed.
- Tactical data is limited to the 2014–15 season onward.
- The 2020s include six completed seasons rather than a full decade.
- Player positions are based on listed primary positions rather than
  possession-level positional assignments.
- Shooting volume does not necessarily indicate shooting proficiency.
- The tactical dumbbell chart uses possession-weighted league shares,
  while the six-play dashboard uses equally weighted team frequencies.
  Small differences between their values are therefore expected.
- Tactical similarity and offensive concentration do not directly
  establish possession-level predictability.
- The research identifies historical trends and associations rather
  than establishing a causal relationship between three-point shooting
  and declining offensive diversity.

## Conclusion

The evolution of the three-pointer has accompanied a fundamental
transformation in NBA shot selection, roster construction and
offensive tactics.

However, the relationship between three-point shooting and offensive
diversity is more complicated than the assumption that every NBA
team is beginning to play the same way.

While recent seasons have shown a recovery in tactical differences
between teams, individual offenses have continued to become more
concentrated around their preferred play types.

The modern NBA may therefore be moving towards offensive
specialisation rather than league-wide offensive uniformity.

## Data Sources

- [NBA Official Statistics](https://www.nba.com/stats)
- [NBA Play Type Statistics](https://www.nba.com/stats/teams/playtype)
- [NBA API](https://github.com/swar/nba_api)
- Synergy Sports play-type data accessed through NBA Stats

Underlying NBA and Synergy Sports data remains subject to the
respective providers' terms and usage restrictions.

This is an independent sports analytics research project and is not
affiliated with the NBA or Synergy Sports.

## Publication

Read the complete article on Substack:

[Is the Three-Pointer Making Basketball Less Diverse?](https://abhinavbethi.substack.com/p/is-the-three-pointer-making-basketball?r=6xl3o7&utm_campaign=post&utm_medium=web&showWelcomeOnShare=true)

## Author

**Bethi Abhinav**

Independent Sports Analytics Researcher

- [GitHub](https://github.com/AbhinavBethi)
- [LinkedIn](https://www.linkedin.com/in/bethi-abhinav)
- [Substack](https://abhinavbethi.substack.com/)

---

If you found this research interesting, feel free to explore the
analysis, share feedback or contribute to the discussion.
