
from pathlib import Path
import re

import pandas as pd
from bs4 import BeautifulSoup


# ==========================================
# 1. Project paths
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = ROOT / "data" / "raw"
INTERIM_DIR = ROOT / "data" / "interim"
REJECTED_DIR = ROOT / "data" / "rejected"
LOG_DIR = ROOT / "logs"

INTERIM_DIR.mkdir(parents=True, exist_ok=True)
REJECTED_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. Find Wikipedia HTML file
# ==========================================

def get_wikipedia_file():

    files = sorted(
        RAW_DIR.glob("wikipedia_egyptian_league_2023_24_*.html")
    )

    if not files:
        raise FileNotFoundError(
            "No Wikipedia HTML file found in data/raw"
        )

    return files[-1]


# ==========================================
# 3. Extract score from a cell
# ==========================================

def extract_score(cell_text):

    if not cell_text:
        return None

    text = cell_text.strip()

    # Normalize different dash characters
    text = (
        text.replace("−", "–")
            .replace("-", "–")
            .replace("—", "–")
    )

    # Extract score such as 2–1 or 1–1
    match = re.search(r"(\d+)\s*–\s*(\d+)", text)

    if match:
        home_goals = int(match.group(1))
        away_goals = int(match.group(2))

        return home_goals, away_goals

    return None


# ==========================================
# 4. Extract matches from Wikipedia matrix
# ==========================================

def extract_matches(html_file):

    print(f"Processing: {html_file.name}")

    with open(html_file, "r", encoding="utf-8") as file:
        html_content = file.read()

    soup = BeautifulSoup(html_content, "html.parser")

    # Find the results matrix table
    results_table = None

    for table in soup.find_all("table"):

        first_row = table.find("tr")

        if not first_row:
            continue

        first_cell = first_row.find(["th", "td"])

        if not first_cell:
            continue

        header_text = first_cell.get_text(" ", strip=True)

        if "Home" in header_text and "Away" in header_text:
            results_table = table
            break

    if results_table is None:
        raise ValueError("Wikipedia results matrix table was not found.")

    rows = results_table.find_all("tr")

    # Get only actual team rows.
    # Their first cells contain the full team names.
    team_rows = []

    for row in rows[1:]:

        cells = row.find_all(["th", "td"], recursive=False)

        if not cells:
            continue

        first_cell = cells[0]

        if first_cell.name == "th":
            team_name = first_cell.get_text(" ", strip=True)

            if team_name:
                team_rows.append((row, team_name))

    # IMPORTANT:
    # Use full names from row headers instead of column abbreviations.
    teams = [team_name for row, team_name in team_rows]

    print(f"Teams found: {len(teams)}")

    if len(teams) != 18:
        raise ValueError(
            f"Expected 18 teams, but found {len(teams)}. "
            "Check the Wikipedia results table."
        )

    matches = []

    for row_index, (row, home_team) in enumerate(team_rows):

        cells = row.find_all(["th", "td"], recursive=False)

        # First cell is the home team name.
        # Remaining cells follow the same order as the team rows.
        result_cells = cells[1:]

        if len(result_cells) != len(teams):
            raise ValueError(
                f"Incorrect number of result cells for {home_team}: "
                f"expected {len(teams)}, found {len(result_cells)}"
            )

        for col_index, cell in enumerate(result_cells):

            away_team = teams[col_index]

            # Skip matches where a team plays against itself.
            if row_index == col_index:
                continue

            cell_text = cell.get_text(" ", strip=True)

            score = extract_score(cell_text)

            # Ignore cells without a valid score.
            if score is None:
                continue

            home_goals, away_goals = score

            matches.append({
                "Season": "2023-24",
                "Date": pd.NaT,
                "HomeTeam": home_team,
                "AwayTeam": away_team,
                "HomeGoals": home_goals,
                "AwayGoals": away_goals,
                "DateUnknown": True,
                "Source": "Wikipedia"
            })

    matches_df = pd.DataFrame(matches)

    return matches_df, teams


# ==========================================
# 5. Build team season table
# ==========================================

def build_team_table(matches_df, teams):

    team_statistics = []

    for team in teams:

        home_matches = matches_df[
            matches_df["HomeTeam"] == team
        ]

        away_matches = matches_df[
            matches_df["AwayTeam"] == team
        ]

        # Matches played
        played = len(home_matches) + len(away_matches)

        # Goals scored
        goals_for = (
            home_matches["HomeGoals"].sum()
            + away_matches["AwayGoals"].sum()
        )

        # Goals conceded
        goals_against = (
            home_matches["AwayGoals"].sum()
            + away_matches["HomeGoals"].sum()
        )

        # Home results
        home_wins = (
            home_matches["HomeGoals"] > home_matches["AwayGoals"]
        ).sum()

        home_draws = (
            home_matches["HomeGoals"] == home_matches["AwayGoals"]
        ).sum()

        home_losses = (
            home_matches["HomeGoals"] < home_matches["AwayGoals"]
        ).sum()

        # Away results
        away_wins = (
            away_matches["AwayGoals"] > away_matches["HomeGoals"]
        ).sum()

        away_draws = (
            away_matches["AwayGoals"] == away_matches["HomeGoals"]
        ).sum()

        away_losses = (
            away_matches["AwayGoals"] < away_matches["HomeGoals"]
        ).sum()

        wins = int(home_wins + away_wins)
        draws = int(home_draws + away_draws)
        losses = int(home_losses + away_losses)

        # Points calculation
        points = wins * 3 + draws

        goal_difference = int(goals_for - goals_against)

        team_statistics.append({
            "Team": team,
            "Played": played,
            "Wins": wins,
            "Draws": draws,
            "Losses": losses,
            "GF": int(goals_for),
            "GA": int(goals_against),
            "GD": goal_difference,
            "Points": points,
            "RecentForm": "N/A - match dates unavailable"
        })

    team_df = pd.DataFrame(team_statistics)

    # Sort league table
    team_df = team_df.sort_values(
        by=["Points", "GD", "GF"],
        ascending=[False, False, False]
    ).reset_index(drop=True)

    team_df.insert(
        0,
        "Position",
        range(1, len(team_df) + 1)
    )

    return team_df


# ==========================================
# 6. Main execution
# ==========================================

def main():

    try:

        # Find input file
        html_file = get_wikipedia_file()

        # Extract matches
        matches_df, teams = extract_matches(html_file)

        # Build team table
        team_df = build_team_table(matches_df, teams)

        # Output paths
        matches_output = (
            INTERIM_DIR / "egyptian_league_2023_24_matches.csv"
        )

        team_output = (
            INTERIM_DIR / "egyptian_league_2023_24_team_table.csv"
        )

        # Save results
        matches_df.to_csv(
            matches_output,
            index=False,
            encoding="utf-8-sig"
        )

        team_df.to_csv(
            team_output,
            index=False,
            encoding="utf-8-sig"
        )

        # Print summary
        print("\n========== TRANSFORMATION SUMMARY ==========")

        print(f"Matches extracted: {len(matches_df)}")
        print(f"Teams extracted: {len(teams)}")

        print(f"\nMatches saved: {matches_output}")
        print(f"Team table saved: {team_output}")

        print("\nTop 5 teams:")

        print(
            team_df[
                ["Position", "Team", "Played", "Points"]
            ].head(5).to_string(index=False)
        )

        print("\nMatches played per team:")

        print(
            team_df[
                ["Team", "Played"]
            ].to_string(index=False)
        )

        print("\nTransformation completed successfully.")

    except Exception as error:

        print("\nTransformation failed!")
        print(f"Error: {error}")

        raise


if __name__ == "__main__":
    main()

