
from pathlib import Path
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "data/interim/integrated_matches.csv"
REPORT_DIR = ROOT / "reports"

REPORT_FILE = REPORT_DIR / "validation_report.csv"


def main():
    print("Loading integrated matches...")
    df = pd.read_csv(INPUT_FILE)

    results = []

    def add_check(name, passed, details):
        results.append({
            "Check": name,
            "Status": "PASS" if passed else "FAIL",
            "Details": details
        })

    # 1. Total number of matches
    add_check(
        "Total matches",
        len(df) == 686,
        f"Found {len(df)} matches; expected 686"
    )

    # 2. Unique Match IDs
    duplicate_ids = df["Match_ID"].duplicated().sum()

    add_check(
        "Unique Match IDs",
        duplicate_ids == 0,
        f"Duplicate IDs: {duplicate_ids}"
    )

    # 3. Missing team names
    missing_teams = df[["HomeTeam", "AwayTeam"]].isna().sum().sum()

    add_check(
        "No missing team names",
        missing_teams == 0,
        f"Missing team values: {missing_teams}"
    )

    # 4. Non-negative numeric scores
    home_goals = pd.to_numeric(df["HomeGoals"], errors="coerce")
    away_goals = pd.to_numeric(df["AwayGoals"], errors="coerce")

    invalid_scores = (
        home_goals.isna()
        | away_goals.isna()
        | (home_goals < 0)
        | (away_goals < 0)
        | (home_goals % 1 != 0)
        | (away_goals % 1 != 0)
    )

    add_check(
        "Valid scores",
        invalid_scores.sum() == 0,
        f"Invalid score rows: {invalid_scores.sum()}"
    )

    # 5. Result matches the scores
    expected_results = []

    for home, away in zip(home_goals, away_goals):
        if pd.isna(home) or pd.isna(away):
            expected_results.append(None)
        elif home > away:
            expected_results.append("H")
        elif home < away:
            expected_results.append("A")
        else:
            expected_results.append("D")

    result_mismatches = (
        df["Result"].fillna("").astype(str).to_numpy()
        != pd.Series(expected_results).fillna("").astype(str).to_numpy()
    )

    add_check(
        "Result consistency",
        result_mismatches.sum() == 0,
        f"Incorrect results: {result_mismatches.sum()}"
    )

    # 6. Valid league names
    valid_leagues = {
        "Egyptian Premier League",
        "English Premier League"
    }

    invalid_leagues = ~df["League"].isin(valid_leagues)

    add_check(
        "Valid league names",
        invalid_leagues.sum() == 0,
        f"Invalid league values: {invalid_leagues.sum()}"
    )

    # 7. Valid season
    invalid_seasons = df["Season"] != "2023/2024"

    add_check(
        "Valid season",
        invalid_seasons.sum() == 0,
        f"Invalid season rows: {invalid_seasons.sum()}"
    )

    # 8. DateUnknown consistency
    dates = pd.to_datetime(df["Date"], errors="coerce")

    unknown_flags = (
        df["DateUnknown"].astype(str).str.strip().str.lower()
        .isin(["true", "1", "yes"])
    )

    inconsistent_dates = (
        (unknown_flags & dates.notna())
        | (~unknown_flags & dates.isna())
    )

    add_check(
        "DateUnknown consistency",
        inconsistent_dates.sum() == 0,
        f"Inconsistent date flags: {inconsistent_dates.sum()}"
    )

    # 9. Expected match count per league
    league_counts = df["League"].value_counts()

    egypt_count = league_counts.get("Egyptian Premier League", 0)
    england_count = league_counts.get("English Premier League", 0)

    league_counts_valid = (
        egypt_count == 306 and england_count == 380
    )

    add_check(
        "League match counts",
        league_counts_valid,
        f"Egyptian: {egypt_count}, English: {england_count}"
    )

    # 10. Source consistency
    expected_sources = {
        "Egyptian Premier League": "Wikipedia",
        "English Premier League": "Football-Data.co.uk"
    }

    invalid_sources = pd.Series(False, index=df.index)

    for league, source in expected_sources.items():
        invalid_sources |= (
            (df["League"] == league)
            & (df["Source"] != source)
        )

    add_check(
        "Source consistency",
        invalid_sources.sum() == 0,
        f"Incorrect source rows: {invalid_sources.sum()}"
    )

    # Save report
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = pd.DataFrame(results)

    report.to_csv(
        REPORT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    # Print report
    print("\n========== VALIDATION REPORT ==========")
    print(report.to_string(index=False))

    passed = (report["Status"] == "PASS").sum()
    failed = (report["Status"] == "FAIL").sum()

    print("\n========== FINAL SUMMARY ==========")
    print("Total checks:", len(report))
    print("Passed:", passed)
    print("Failed:", failed)

    if failed == 0:
        print("\nAll validation checks passed!")
    else:
        print("\nSome validation checks failed. Review the report.")

    print("\nReport saved:", REPORT_FILE)


if __name__ == "__main__":
    main()
