
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import logging


# ==========================================
# PROJECT PATHS
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = ROOT / "data" / "raw"
INTERIM_DIR = ROOT / "data" / "interim"
REPORTS_DIR = ROOT / "reports"

INTERIM_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# LOGGING
# ==========================================

logging.basicConfig(
    filename=ROOT / "logs" / "dates.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

(ROOT / "logs").mkdir(parents=True, exist_ok=True)


# ==========================================
# SEASON DATE FORMATS
# ==========================================

SEASON_DATE_FORMATS = {
    "2324": "%d/%m/%Y"
}


# ==========================================
# PROCESS EUROPEAN DATES
# ==========================================

def process_dates():

    all_failures = []

    for season, date_format in SEASON_DATE_FORMATS.items():

        pattern = f"football_data_E0_{season}_*.csv"

        files = sorted(RAW_DIR.rglob(pattern))

        if not files:
            print(f"No raw file found for season {season}")
            logging.warning(
                f"No raw file found for season {season}"
            )
            continue

        # Use the latest downloaded snapshot
        input_file = files[-1]

        print(f"\nProcessing: {input_file.name}")

        try:

            df = pd.read_csv(input_file)

            if "Date" not in df.columns:
                raise ValueError("Date column is missing")

            # Preserve original date
            df["Date_raw"] = df["Date"].astype("string")

            # Parse dates explicitly
            parsed_dates = pd.to_datetime(
                df["Date_raw"],
                format=date_format,
                errors="coerce"
            )

            # Identify invalid dates
            failed = parsed_dates.isna() & (
                df["Date_raw"].notna()
                & df["Date_raw"].str.strip().ne("")
            )

            if failed.any():

                failures = df.loc[failed].copy()

                failures["reject_reason"] = (
                    "Date could not be parsed using "
                    + date_format
                )

                all_failures.append(failures)

                logging.warning(
                    f"{failed.sum()} date parsing failures "
                    f"in season {season}"
                )

            # Add cleaned date
            df["Date"] = parsed_dates.dt.strftime("%Y-%m-%d")

            # Add season
            df["Season"] = season

            # Add date status
            df["date_unknown"] = df["Date"].isna()

            # Save cleaned data
            output_file = (
                INTERIM_DIR
                / f"football_data_E0_{season}_dates.csv"
            )

            df.to_csv(
                output_file,
                index=False,
                encoding="utf-8-sig"
            )

            logging.info(
                f"Processed season {season}: "
                f"{len(df)} rows"
            )

            print("Saved:", output_file)
            print("Total matches:", len(df))
            print("Valid dates:", df["Date"].notna().sum())
            print("Failed dates:", failed.sum())

        except Exception as error:

            logging.error(
                f"Failed processing season {season}: {error}"
            )

            print("ERROR:", error)

    # Save rejected date records
    if all_failures:

        rejected_df = pd.concat(
            all_failures,
            ignore_index=True
        )

        rejected_file = (
            ROOT / "data" / "rejected"
            / "date_parse_failures.csv"
        )

        rejected_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        rejected_df.to_csv(
            rejected_file,
            index=False,
            encoding="utf-8-sig"
        )

        print("\nRejected dates saved:", rejected_file)

    print("\nDates processing completed.")


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":
    process_dates()
