
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


# =========================
# Project paths
# =========================

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data" / "interim"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

FIGURES_DIR.mkdir(parents=True, exist_ok=True)


# =========================
# Load datasets
# =========================

matches = pd.read_csv(DATA_DIR / "integrated_matches.csv")

egyptian_teams = pd.read_csv(
    DATA_DIR / "egyptian_team_season.csv"
)

# Create total goals column
matches["TotalGoals"] = (
    matches["HomeGoals"] + matches["AwayGoals"]
)

# Clean plotting style
sns.set_theme(style="whitegrid")


# =========================
# Helper function
# =========================

def save_chart(filename):
    plt.tight_layout()
    plt.savefig(
        FIGURES_DIR / filename,
        dpi=300,
        bbox_inches="tight"
    )
    plt.close()
    print(f"Saved: {filename}")


# =========================
# 1. Total Goals by League
# =========================

goals_by_league = (
    matches.groupby("League")["TotalGoals"]
    .sum()
    .reset_index()
)

plt.figure(figsize=(9, 5))

sns.barplot(
    data=goals_by_league,
    x="League",
    y="TotalGoals"
)

plt.title("Total Goals by League")
plt.xlabel("League")
plt.ylabel("Total Goals")
plt.xticks(rotation=10)

save_chart("01_total_goals_by_league.png")


# =========================
# 2. Match Results Distribution
# =========================

results = (
    matches["Result"]
    .value_counts()
    .reset_index()
)

results.columns = ["Result", "Count"]

plt.figure(figsize=(8, 5))

sns.barplot(
    data=results,
    x="Result",
    y="Count"
)

plt.title("Match Results Distribution")
plt.xlabel("Match Result")
plt.ylabel("Number of Matches")

save_chart("02_match_results_distribution.png")


# =========================
# 3. Goals Distribution
# =========================

plt.figure(figsize=(9, 5))

sns.histplot(
    data=matches,
    x="TotalGoals",
    bins=10,
    kde=True
)

plt.title("Distribution of Goals per Match")
plt.xlabel("Total Goals in a Match")
plt.ylabel("Number of Matches")

save_chart("03_goals_distribution.png")


# =========================
# 4. Egyptian League Top 10 Teams
# =========================

top_teams = (
    egyptian_teams
    .sort_values("Points", ascending=False)
    .head(10)
    .sort_values("Points", ascending=True)
)

plt.figure(figsize=(10, 7))

sns.barplot(
    data=top_teams,
    x="Points",
    y="Team"
)

plt.title("Top 10 Egyptian Premier League Teams - 2023/24")
plt.xlabel("Points")
plt.ylabel("Team")

save_chart("04_egyptian_top_10_teams.png")


# =========================
# 5. Home Goals vs Away Goals
# =========================

plt.figure(figsize=(8, 6))

sns.scatterplot(
    data=matches,
    x="HomeGoals",
    y="AwayGoals",
    hue="League",
    alpha=0.7
)

plt.title("Home Goals vs Away Goals")
plt.xlabel("Home Team Goals")
plt.ylabel("Away Team Goals")

save_chart("05_home_vs_away_goals.png")


# =========================
# 6. Average Goals per Match by League
# =========================

avg_goals = (
    matches.groupby("League")["TotalGoals"]
    .mean()
    .reset_index()
)

plt.figure(figsize=(9, 5))

sns.barplot(
    data=avg_goals,
    x="League",
    y="TotalGoals"
)

plt.title("Average Goals per Match by League")
plt.xlabel("League")
plt.ylabel("Average Goals")

save_chart("06_average_goals_by_league.png")


# =========================
# Final summary
# =========================

print("\n========== VISUALIZATION SUMMARY ==========")
print("Total charts created: 6")
print(f"Output folder: {FIGURES_DIR}")
print("\nAll visualizations completed successfully!")
