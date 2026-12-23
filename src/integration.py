
from pathlib import Path
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent

EGYPT_FILE = ROOT / "data/interim/egyptian_league_2023_24_matches.csv"
ENGLAND_FILE = ROOT / "data/interim/football_data_E0_2324_dates.csv"

OUTPUT_FILE = ROOT / "data/interim/integrated_matches.csv"


def check_columns(df, required_columns, source_name):
    missing = [col for col in required_columns if col not in df.columns]

    if missing:
        raise ValueError(
            f"{source_name} is missing columns: {missing}"
        )


def calculate_result(home_goals, away_goals):
    if pd.isna(home_goals) or pd.isna(away_goals):
        return None

    if home_goals > away_goals:
        return "H"
    elif home_goals < away_goals:
        return "A"
    return "D"


def prepare_egyptian_data():
    print("Loading Egyptian matches...")
    df = pd.read_csv(EGYPT_FILE)

    required = [
        "Date", "HomeTeam", "AwayTeam",
        "HomeGoals", "AwayGoals", "DateUnknown", "Source"
    ]
    check_columns(df, required, "Egyptian data")

    result = pd.DataFrame()

    result["Date"] = pd.to_datetime(
        df["Date"], errors="coerce"
    ).dt.strftime("%Y-%m-%d")

    result["HomeTeam"] = df["HomeTeam"].astype(str).str.strip()
    result["AwayTeam"] = df["AwayTeam"].astype(str).str.strip()

    result["HomeGoals"] = pd.to_numeric(
        df["HomeGoals"], errors="coerce"
    )
    result["AwayGoals"] = pd.to_numeric(
        df["AwayGoals"], errors="coerce"
    )

    result["Result"] = [
        calculate_result(h, a)
        for h, a in zip(result["HomeGoals"], result["AwayGoals"])
    ]

    original_unknown = (
        df["DateUnknown"].astype(str).str.strip().str.lower()
        .isin(["true", "1", "yes"])
    )

    result["DateUnknown"] = original_unknown | result["Date"].isna()

    result["Source"] = df["Source"].fillna("Wikipedia")

    # Add constant columns after creating the rows
    result["League"] = "Egyptian Premier League"
    result["Season"] = "2023/2024"

    return result


def prepare_english_data():
    print("Loading English matches...")
    df = pd.read_csv(ENGLAND_FILE)

    required = [
        "Date", "HomeTeam", "AwayTeam",
        "FTHG", "FTAG", "date_unknown"
    ]
    check_columns(df, required, "English data")

    result = pd.DataFrame()

    result["Date"] = pd.to_datetime(
        df["Date"], errors="coerce"
    ).dt.strftime("%Y-%m-%d")

    result["HomeTeam"] = df["HomeTeam"].astype(str).str.strip()
    result["AwayTeam"] = df["AwayTeam"].astype(str).str.strip()

    result["HomeGoals"] = pd.to_numeric(
        df["FTHG"], errors="coerce"
    )
    result["AwayGoals"] = pd.to_numeric(
        df["FTAG"], errors="coerce"
    )

    result["Result"] = [
        calculate_result(h, a)
        for h, a in zip(result["HomeGoals"], result["AwayGoals"])
    ]

    original_unknown = (
        df["date_unknown"].astype(str).str.strip().str.lower()
        .isin(["true", "1", "yes"])
    )

    result["DateUnknown"] = original_unknown | result["Date"].isna()

    result["Source"] = "Football-Data.co.uk"

    # Add constant columns after creating the rows
    result["League"] = "English Premier League"
    result["Season"] = "2023/2024"

    return result


def main():
    egypt = prepare_egyptian_data()
    england = prepare_english_data()

    print("\nCombining datasets...")

    combined = pd.concat(
        [egypt, england],
        ignore_index=True
    )

    # Generate IDs according to the league
    egypt_counter = 0
    england_counter = 0
    match_ids = []

    for league in combined["League"]:
        if league == "Egyptian Premier League":
            egypt_counter += 1
            match_ids.append(f"EGY_2324_{egypt_counter:04d}")
        else:
            england_counter += 1
            match_ids.append(f"ENG_2324_{england_counter:04d}")

    combined.insert(0, "Match_ID", match_ids)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    combined.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("\n========== INTEGRATION SUMMARY ==========")
    print("Total matches:", len(combined))

    print("\nMatches by league:")
    print(combined["League"].value_counts().to_string())

    print("\nMatches with unknown dates:",
          combined["DateUnknown"].sum())

    print("Matches with known dates:",
          (~combined["DateUnknown"]).sum())

    print("\nMissing scores:")
    print(
        combined[["HomeGoals", "AwayGoals"]]
        .isna()
        .any(axis=1)
        .sum()
    )

    print("\nDuplicate Match IDs:",
          combined["Match_ID"].duplicated().sum())

    print("\nPreview:")
    print(combined.head(5).to_string(index=False))

    print("\nSaved:", OUTPUT_FILE)


if __name__ == "__main__":
    main()

