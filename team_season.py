
from pathlib import Path
import pandas as pd


# Project root
ROOT = Path(__file__).resolve().parent.parent

# Input files
TABLE_FILE = ROOT / "data/interim/egyptian_league_2023_24_team_table.csv"
MAPPING_FILE = ROOT / "data/interim/team_name_mapping.csv"

# Output file
OUTPUT_FILE = ROOT / "data/interim/egyptian_team_season.csv"


def main():
    print("Loading Egyptian league table...")
    table = pd.read_csv(TABLE_FILE)

    print("Loading team name mapping...")
    mapping = pd.read_csv(MAPPING_FILE)

    # Keep confirmed mappings only
    mapping = mapping[
        mapping["Mapping_Status"].astype(str).str.strip() == "Matched"
    ].copy()

    # Select relevant mapping columns
    mapping = mapping[
        [
            "Original_Team_Name",
            "TheSportsDB_Name",
            "Team_ID",
            "TheSportsDB_ID",
            "Mapping_Status"
        ]
    ]

    # Merge team statistics with metadata
    result = table.merge(
        mapping,
        left_on="Team",
        right_on="Original_Team_Name",
        how="left"
    )

    # Add season and league
    result["Season"] = "2023/2024"
    result["League"] = "Egyptian Premier League"

    # Mark metadata availability
    result["Metadata_Status"] = result["TheSportsDB_ID"].apply(
        lambda x: "Matched" if pd.notna(x) else "Not Available"
    )

    # Remove duplicate team-name column
    result.drop(columns=["Original_Team_Name"], inplace=True)

    # Save result
    result.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    # Summary
    print("\n========== TEAM SEASON SUMMARY ==========")
    print("Total teams:", len(result))
    print(
        "Matched teams:",
        (result["Metadata_Status"] == "Matched").sum()
    )
    print(
        "Teams without API metadata:",
        (result["Metadata_Status"] == "Not Available").sum()
    )

    print("\n========== PREVIEW ==========")
    print(result.head(10).to_string(index=False))

    print("\nSaved:", OUTPUT_FILE)


if __name__ == "__main__":
    main()

