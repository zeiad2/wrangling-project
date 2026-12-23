# Visualization Notes
## Football League Results & Team Dataset

The six figures in `reports/figures/` were generated from the integrated match dataset and the Egyptian team-season table.

### Figure 1 — Total Goals by League
**File:** `01_total_goals_by_league.png`

- Compares the total number of goals scored across the English and Egyptian leagues.
- Uses the sum of home goals and away goals for each league.
- Interpretation should account for the different match counts in the two datasets.

### Figure 2 — Match Results Distribution
**File:** `02_match_results_distribution.png`

- Shows the number of Home Win, Away Win, and Draw results.
- Uses the `Result` column in the integrated match dataset.
- Helps compare the distribution of match outcomes in the combined data.

### Figure 3 — Distribution of Goals per Match
**File:** `03_goals_distribution.png`

- Shows how frequently different total-goal counts occur in a match.
- Total goals are calculated as `HomeGoals + AwayGoals`.
- The histogram describes the distribution across the available matches.

### Figure 4 — Top 10 Egyptian Premier League Teams
**File:** `04_egyptian_top_10_teams.png`

- Displays the ten highest-ranked teams by points in the Egyptian 2023/24 standings.
- Uses `egyptian_team_season.csv`.
- The chart is based on league standings, not TheSportsDB metadata coverage.

### Figure 5 — Home Goals vs Away Goals
**File:** `05_home_vs_away_goals.png`

- Each point represents a match.
- The horizontal axis shows home-team goals; the vertical axis shows away-team goals.
- League color distinguishes English and Egyptian matches.
- Helps inspect scoring patterns and the relationship between home and away scores.

### Figure 6 — Average Goals per Match by League
**File:** `06_average_goals_by_league.png`

- Compares the mean total goals per match in each league.
- Calculated as the average of `HomeGoals + AwayGoals` grouped by league.
- Unlike total goals, this measure accounts for the different number of matches in each league.

### Important interpretation note
The Egyptian match dates are unavailable in the extracted source. Therefore, these figures do not present chronological or time-series trends. All figures are descriptive summaries of the available 2023/24 records.
