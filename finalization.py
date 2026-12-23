
from pathlib import Path
import shutil
import pandas as pd

# Project paths
ROOT = Path(__file__).resolve().parent.parent
INTERIM = ROOT / "data" / "interim"
FINAL = ROOT / "data" / "final"

FINAL.mkdir(parents=True, exist_ok=True)

# Datasets to include in final delivery
datasets = {
    "integrated_matches.csv": {
        "description": "Integrated football match results from English and Egyptian leagues."
    },
    "egyptian_team_season.csv": {
        "description": "Egyptian league team season statistics with available TheSportsDB metadata."
    },
    "egyptian_league_2023_24_team_table.csv": {
        "description": "Egyptian Premier League 2023/2024 final team standings."
    }
}

# Column descriptions
descriptions = {
    "Match_ID": "Unique identifier assigned to each match.",
    "Date": "Match date. Missing for Egyptian matches because the source did not provide dates.",
    "HomeTeam": "Name of the home team.",
    "AwayTeam": "Name of the away team.",
    "HomeGoals": "Number of goals scored by the home team.",
    "AwayGoals": "Number of goals scored by the away team.",
    "Result": "Match result: H for home win, D for draw, A for away win.",
    "DateUnknown": "Indicates whether the match date is unavailable.",
    "Source": "Source used to obtain the match data.",
    "League": "Name of the football league.",
    "Season": "Football season.",
    "Position": "Final league position of the team.",
    "Team": "Team name.",
    "Played": "Total matches played.",
    "Wins": "Total wins.",
    "Draws": "Total draws.",
    "Losses": "Total losses.",
    "GF": "Goals scored by the team.",
    "GA": "Goals conceded by the team.",
    "GD": "Goal difference (goals scored minus goals conceded).",
    "Points": "Total league points.",
    "RecentForm": "Recent team form. Unavailable when match dates are missing.",
    "TheSportsDB_Name": "Team name returned by TheSportsDB.",
    "Team_ID": "Internal team identifier used in this project.",
    "TheSportsDB_ID": "Team identifier provided by TheSportsDB.",
    "Mapping_Status": "Status of matching the team to TheSportsDB.",
    "Metadata_Status": "Availability status of external team metadata."
}

# Build final datasets and data dictionary
dictionary_rows = []

for filename, info in datasets.items():
    source_path = INTERIM / filename
    output_path = FINAL / filename

    if not source_path.exists():
        raise FileNotFoundError(f"Missing input file: {source_path}")

    # Read and copy dataset
    df = pd.read_csv(source_path)
    shutil.copy2(source_path, output_path)

    print(f"Copied: {filename} | Rows: {len(df)} | Columns: {len(df.columns)}")

    # Add column documentation
    for column in df.columns:
        missing = int(df[column].isna().sum())

        notes = ""
        if missing > 0:
            notes = f"{missing} missing values"

        if column == "Date" and filename == "integrated_matches.csv":
            notes = "Missing dates are expected for Egyptian league matches."

        if column in ["TheSportsDB_Name", "Team_ID",
                      "TheSportsDB_ID", "Mapping_Status"]:
            notes = "Missing for teams without a confirmed TheSportsDB match."

        dictionary_rows.append({
            "Dataset": filename,
            "Column": column,
            "Data_Type": str(df[column].dtype),
            "Description": descriptions.get(column, "Description not yet specified."),
            "Missing_Values": missing,
            "Notes": notes
        })

# Save data dictionary
dictionary = pd.DataFrame(dictionary_rows)

dictionary_path = FINAL / "data_dictionary.csv"
dictionary.to_csv(dictionary_path, index=False, encoding="utf-8-sig")

print("\n========== FINALIZATION SUMMARY ==========")
print("Final datasets:", len(datasets))
print("Total documented columns:", len(dictionary))
print("Data dictionary:", dictionary_path)
print("Final folder:", FINAL)
print("Finalization completed successfully.")
