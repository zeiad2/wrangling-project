
############# IMPORTS #############

from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import hashlib
import csv
import time

import requests
import yaml
from bs4 import BeautifulSoup


############# PROJECT CONFIGURATION #############

# Project root
ROOT = Path(__file__).resolve().parent.parent

# Load configuration
CONFIG_PATH = ROOT / "config.yaml"

with open(CONFIG_PATH, "r", encoding="utf-8") as file:
    config = yaml.safe_load(file)


# Common paths
RAW_FOLDER = ROOT / config["paths"]["raw"]
MANIFEST_PATH = RAW_FOLDER / "MANIFEST.csv"

# Create raw folder if it does not exist
RAW_FOLDER.mkdir(parents=True, exist_ok=True)


############# MANIFEST FUNCTIONS #############

MANIFEST_FIELDS = [
    "file",
    "source_url",
    "retrieved_at_utc",
    "sha256",
    "rows",
    "notes"
]


def ensure_manifest_header():
    """
    Make sure MANIFEST.csv exists and contains
    the correct header.
    """

    if not MANIFEST_PATH.exists() or MANIFEST_PATH.stat().st_size == 0:

        with open(
            MANIFEST_PATH,
            "w",
            encoding="utf-8",
            newline=""
        ) as file:

            writer = csv.writer(file)
            writer.writerow(MANIFEST_FIELDS)

        return

    with open(
        MANIFEST_PATH,
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        existing_rows = list(csv.reader(file))

    if not existing_rows or existing_rows[0] != MANIFEST_FIELDS:

        with open(
            MANIFEST_PATH,
            "w",
            encoding="utf-8",
            newline=""
        ) as file:

            writer = csv.writer(file)
            writer.writerow(MANIFEST_FIELDS)
            writer.writerows(existing_rows)

        print("Manifest header added successfully.")


def calculate_sha256(file_path):
    """Calculate SHA256 hash for a file."""

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for chunk in iter(lambda: file.read(8192), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def update_manifest(file_path, source_url, rows, notes):
    """
    Add file information to MANIFEST.csv.
    Avoid duplicate file records.
    """

    ensure_manifest_header()

    # Check existing records
    with open(
        MANIFEST_PATH,
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        existing_files = {
            row["file"]
            for row in reader
            if row.get("file")
        }

    # Avoid duplicate records
    if file_path.name in existing_files:

        print(
            f"Already registered in manifest: {file_path.name}"
        )

        return

    # Prepare manifest record
    row = {
        "file": file_path.name,
        "source_url": source_url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": calculate_sha256(file_path),
        "rows": rows,
        "notes": notes
    }

    # Append record
    with open(
        MANIFEST_PATH,
        "a",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=MANIFEST_FIELDS
        )

        writer.writerow(row)

    print(
        f"Manifest updated successfully: {file_path.name}"
    )


############# COMMON DOWNLOAD FUNCTION #############

def download_file(url, output_path):
    """Download a file with timeout and retry handling."""

    output_path.parent.mkdir(parents=True, exist_ok=True)

    headers = {
        "User-Agent": config["download"]["user_agent"]
    }

    retries = config["download"]["max_retries"]
    timeout = config["download"]["timeout"]
    wait_time = config["download"]["retry_wait_seconds"]

    for attempt in range(1, retries + 1):

        try:

            response = requests.get(
                url,
                headers=headers,
                timeout=timeout
            )

            response.raise_for_status()

            output_path.write_bytes(response.content)

            print(
                f"Downloaded successfully: {output_path.name}"
            )

            return

        except requests.RequestException as error:

            print(f"Attempt {attempt} failed: {error}")

            if attempt == retries:
                raise

            time.sleep(wait_time * attempt)


############# FOOTBALL-DATA.CO.UK #############

def count_csv_rows(file_path):
    """Count data rows excluding the header."""

    with open(
        file_path,
        "r",
        encoding="latin-1",
        newline=""
    ) as file:

        total_rows = sum(
            1 for _ in csv.reader(file)
        )

    return max(total_rows - 1, 0)


def download_football_data():

    print("\n========== FOOTBALL-DATA DOWNLOAD ==========")

    source = config["sources"]["football_data"]

    url = source["url"]
    league_code = source["league_code"]
    season = source["season"]

    today = datetime.now(timezone.utc).strftime("%Y%m%d")

    filename = (
        f"football_data_{league_code}_{season}_{today}.csv"
    )

    output_path = RAW_FOLDER / filename

    # Check whether the file already exists
    if output_path.exists():

        print(f"Raw snapshot already exists: {filename}")

        rows = count_csv_rows(output_path)

        update_manifest(
            output_path,
            url,
            rows,
            f"Raw English Premier League results, season {season}"
        )

        return

    # Download original CSV
    download_file(url, output_path)

    # Count rows
    rows = count_csv_rows(output_path)

    # Update manifest
    update_manifest(
        output_path,
        url,
        rows,
        f"Raw English Premier League results, season {season}"
    )

    print(f"Football-Data rows: {rows}")
    print(f"Saved to: {output_path}")


############# WIKIPEDIA FUNCTIONS #############

def check_robots_permission(url, user_agent):
    """
    Check whether robots.txt allows access
    to the Wikipedia page.
    """

    print("\nChecking Wikipedia robots.txt...")

    parsed_url = urlparse(url)

    robots_url = (
        f"{parsed_url.scheme}://{parsed_url.netloc}/robots.txt"
    )

    response = requests.get(
        robots_url,
        headers={"User-Agent": user_agent},
        timeout=30
    )

    print("Robots URL:", robots_url)
    print("Robots HTTP status:", response.status_code)

    response.raise_for_status()

    robot_parser = RobotFileParser()

    robot_parser.set_url(robots_url)

    robot_parser.parse(
        response.text.splitlines()
    )

    allowed = robot_parser.can_fetch(
        user_agent,
        url
    )

    print("Is page allowed?", allowed)

    if not allowed:

        raise PermissionError(
            "Wikipedia robots.txt does not allow this page."
        )


def count_results_grid_rows(html_content):
    """
    Count data rows in the Wikipedia Results table,
    excluding its header.
    """

    soup = BeautifulSoup(
        html_content,
        "html.parser"
    )

    results_heading = soup.find(
        id="Results"
    )

    if results_heading is None:

        print("Warning: Results section was not found.")

        return 0

    results_table = results_heading.find_next(
        "table",
        class_="wikitable"
    )

    if results_table is None:

        print("Warning: Results table was not found.")

        return 0

    rows = results_table.find_all("tr")

    return max(len(rows) - 1, 0)


############# WIKIPEDIA DOWNLOAD #############

def download_egyptian_wikipedia():

    print("\n========== WIKIPEDIA DOWNLOAD ==========")

    source = config["sources"]["egyptian_league"]

    download_settings = config["download"]

    url = source["url"]
    season = source["season"]

    user_agent = download_settings["user_agent"]
    timeout = download_settings["timeout"]
    max_retries = download_settings["max_retries"]
    retry_wait = download_settings["retry_wait_seconds"]

    today = datetime.now(timezone.utc).strftime("%Y%m%d")

    season_filename = season.replace("-", "_")

    filename = (
        f"wikipedia_egyptian_league_{season_filename}_{today}.html"
    )

    file_path = RAW_FOLDER / filename

    notes = (
        f"Raw Egyptian Premier League Wikipedia page, season {season}"
    )

    # Check whether file already exists
    if file_path.exists():

        print(f"Raw snapshot already exists: {filename}")

        html_content = file_path.read_text(
            encoding="utf-8"
        )

        rows = count_results_grid_rows(html_content)

        # Register existing file if missing from manifest
        update_manifest(
            file_path,
            url,
            rows,
            notes
        )

        return

    print("Wikipedia file does not exist. Starting download...")

    # Step 1: Check robots.txt
    check_robots_permission(
        url,
        user_agent
    )

    # Step 2: Download Wikipedia page
    for attempt in range(1, max_retries + 1):

        try:

            print(
                f"Wikipedia download attempt {attempt}/{max_retries}"
            )

            time.sleep(1)

            response = requests.get(
                url,
                headers={"User-Agent": user_agent},
                timeout=timeout
            )

            print(
                "Wikipedia HTTP status:",
                response.status_code
            )

            response.raise_for_status()

            # Step 3: Save HTML file
            file_path.write_text(
                response.text,
                encoding="utf-8"
            )

            print("Wikipedia page downloaded successfully!")

            print("Saved file:", file_path)

            print(
                "File size:",
                file_path.stat().st_size,
                "bytes"
            )

            # Step 4: Count results table rows
            rows = count_results_grid_rows(
                response.text
            )

            # Step 5: Update MANIFEST.csv
            update_manifest(
                file_path,
                url,
                rows,
                notes
            )

            print("Wikipedia rows:", rows)

            break

        except requests.RequestException as error:

            print("Wikipedia download failed:", error)

            if attempt == max_retries:
                raise

            print(
                f"Waiting {retry_wait} seconds before retry..."
            )

            time.sleep(retry_wait)


############# MAIN EXECUTION #############

if __name__ == "__main__":

    print("\n======================================")
    print("FOOTBALL DATA WRANGLING - INGESTION")
    print("======================================")

    # Step 1: Download European league data
    download_football_data()

    # Step 2: Download Egyptian league data
    download_egyptian_wikipedia()

    print("\n======================================")
    print("INGESTION PROCESS COMPLETED")
    print("======================================")

