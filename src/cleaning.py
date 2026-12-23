

from pathlib import Path
import csv
import json
import re
import unicodedata
from difflib import SequenceMatcher


# ==========================================
# PROJECT PATHS
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

MATCHES_FILE = (
    ROOT / "data" / "interim"
    / "egyptian_league_2023_24_matches.csv"
)

TABLE_FILE = (
    ROOT / "data" / "interim"
    / "egyptian_league_2023_24_team_table.csv"
)

API_FILE = (
    ROOT / "data" / "raw"
    / "thesportsdb_egyptian_teams_20261207.json"
)

OUTPUT_DIR = ROOT / "data" / "interim"

MAPPING_FILE = OUTPUT_DIR / "team_name_mapping.csv"
REVIEW_FILE = OUTPUT_DIR / "team_name_mapping_review.csv"
UNMATCHED_FILE = OUTPUT_DIR / "unmatched_teams.csv"


# ==========================================
# NAME NORMALIZATION
# ==========================================

def normalize_name(name):

    if not name:
        return ""

    name = str(name).strip().lower()

    name = unicodedata.normalize("NFKD", name)

    name = "".join(
        char for char in name
        if not unicodedata.combining(char)
    )

    name = name.replace("&", " and ")
    name = name.replace("al-", "al ")
    name = name.replace("el-", "el ")

    name = re.sub(r"[^a-z0-9\s]", " ", name)
    name = re.sub(r"\s+", " ", name).strip()

    return name


def create_team_id(team_name):

    normalized = normalize_name(team_name)

    slug = re.sub(r"[^a-z0-9]+", "_", normalized)
    slug = slug.strip("_").upper()

    return f"EGY_{slug}"


# ==========================================
# CSV HELPERS
# ==========================================

def read_csv(file_path):

    if not file_path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    with open(
        file_path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def find_column(rows, possible_names):

    if not rows:
        return None

    columns = rows[0].keys()

    normalized_columns = {
        normalize_name(column): column
        for column in columns
    }

    for name in possible_names:

        key = normalize_name(name)

        if key in normalized_columns:
            return normalized_columns[key]

    return None


# ==========================================
# GET EGYPTIAN TEAMS
# ==========================================

def get_egyptian_teams():

    matches = read_csv(MATCHES_FILE)
    table = read_csv(TABLE_FILE)

    home_column = find_column(
        matches,
        ["HomeTeam", "Home Team", "Home", "Team 1"]
    )

    away_column = find_column(
        matches,
        ["AwayTeam", "Away Team", "Away", "Team 2"]
    )

    table_team_column = find_column(
        table,
        ["Team", "Team Name", "Club"]
    )

    if not home_column or not away_column:
        raise ValueError(
            "Could not identify home/away team columns. "
            f"Available columns: {list(matches[0].keys())}"
        )

    if not table_team_column:
        raise ValueError(
            "Could not identify the team column in the table. "
            f"Available columns: {list(table[0].keys())}"
        )

    teams = set()

    for row in matches:

        home = row.get(home_column, "").strip()
        away = row.get(away_column, "").strip()

        if home:
            teams.add(home)

        if away:
            teams.add(away)

    for row in table:

        team = row.get(table_team_column, "").strip()

        if team:
            teams.add(team)

    return sorted(teams)


# ==========================================
# LOAD THESPORTSDB DATA
# ==========================================

def load_api_teams():

    if not API_FILE.exists():
        raise FileNotFoundError(
            f"TheSportsDB file not found: {API_FILE}"
        )

    with open(
        API_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        data = json.load(file)

    api_teams = data.get("teams", [])

    if not isinstance(api_teams, list):
        raise ValueError(
            "Unexpected TheSportsDB JSON structure."
        )

    return [
        team for team in api_teams
        if isinstance(team, dict) and team.get("strTeam")
    ]


# ==========================================
# GET API TEAM ALIASES
# ==========================================

def get_api_names(api_team):

    names = []

    main_name = api_team.get("strTeam", "")

    alternate_names = api_team.get(
        "strTeamAlternate", ""
    )

    if main_name:
        names.append(main_name)

    if alternate_names:

        # TheSportsDB may separate aliases using commas
        aliases = re.split(
            r"[,;|]",
            str(alternate_names)
        )

        names.extend(
            alias.strip()
            for alias in aliases
            if alias.strip()
        )

    return names


# ==========================================
# SIMILARITY
# ==========================================

def similarity_score(name1, name2):

    normalized1 = normalize_name(name1)
    normalized2 = normalize_name(name2)

    if not normalized1 or not normalized2:
        return 0

    direct_score = SequenceMatcher(
        None,
        normalized1,
        normalized2
    ).ratio()

    # Token-based similarity helps with word order
    tokens1 = set(normalized1.split())
    tokens2 = set(normalized2.split())

    if tokens1 and tokens2:

        token_score = (
            len(tokens1 & tokens2)
            / len(tokens1 | tokens2)
        )

    else:
        token_score = 0

    return round(
        max(direct_score, token_score) * 100,
        2
    )


# ==========================================
# TEAM MATCHING
# ==========================================

def match_team(team_name, api_teams):

    normalized_name = normalize_name(team_name)

        # Manual verified mappings
    manual_mappings = {
        "al ittihad": "139839"
    }

    if normalized_name in manual_mappings:

        target_id = manual_mappings[normalized_name]

        for api_team in api_teams:

            if str(api_team.get("idTeam")) == target_id:

                return {
                    "api_team": api_team,
                    "matched_name": api_team.get("strTeam", ""),
                    "method": "Manual Match",
                    "score": 100,
                    "status": "Matched"
                }

    candidates = []

    # Exact matching against main and alternate names
    for api_team in api_teams:

        api_names = get_api_names(api_team)

        for api_name in api_names:

            if normalized_name == normalize_name(api_name):

                return {
                    "api_team": api_team,
                    "matched_name": api_name,
                    "method": "Exact Match",
                    "score": 100,
                    "status": "Matched"
                }

    # Fuzzy matching against all available names
    for api_team in api_teams:

        for api_name in get_api_names(api_team):

            score = similarity_score(
                team_name,
                api_name
            )

            candidates.append({
                "score": score,
                "api_team": api_team,
                "matched_name": api_name
            })

    if not candidates:

        return {
            "api_team": None,
            "matched_name": "",
            "method": "No Candidate",
            "score": 0,
            "status": "Unmatched"
        }

    candidates.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    best = candidates[0]

    # Check whether another different API team has a close score
    competing_scores = [
        item["score"]
        for item in candidates[1:]
        if item["api_team"].get("idTeam")
        != best["api_team"].get("idTeam")
    ]

    second_score = (
        max(competing_scores)
        if competing_scores else 0
    )

    if best["score"] >= 92 and (
        best["score"] - second_score >= 5
    ):

        return {
            "api_team": best["api_team"],
            "matched_name": best["matched_name"],
            "method": "Fuzzy Match",
            "score": best["score"],
            "status": "Matched"
        }

    if best["score"] >= 60:

        return {
            "api_team": best["api_team"],
            "matched_name": best["matched_name"],
            "method": "Fuzzy Candidate",
            "score": best["score"],
            "status": "Needs Review"
        }

    return {
        "api_team": None,
        "matched_name": best["matched_name"],
        "method": "No Reliable Match",
        "score": best["score"],
        "status": "Unmatched"
    }


# ==========================================
# SAVE CSV
# ==========================================

FIELDNAMES = [
    "Original_Team_Name",
    "Normalized_Team_Name",
    "Team_ID",
    "TheSportsDB_ID",
    "TheSportsDB_Name",
    "TheSportsDB_Alternate_Names",
    "Matched_Name",
    "Match_Method",
    "Match_Score",
    "Mapping_Status"
]


def save_csv(file_path, rows):

    with open(
        file_path,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDNAMES
        )

        writer.writeheader()
        writer.writerows(rows)


# ==========================================
# MAIN PROCESS
# ==========================================

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("Loading Egyptian league teams...")

    egyptian_teams = get_egyptian_teams()

    print(
        f"Egyptian teams found: {len(egyptian_teams)}"
    )

    print("\nLoading TheSportsDB data...")

    api_teams = load_api_teams()

    print(
        f"TheSportsDB teams found: {len(api_teams)}"
    )

    print("\n========== API TEAM NAMES ==========")

    for team in api_teams:

        print(
            team.get("strTeam"),
            "| ID:",
            team.get("idTeam"),
            "| Alternate:",
            team.get("strTeamAlternate", "")
        )

    mapping_rows = []
    review_rows = []
    unmatched_rows = []

    print("\n========== TEAM MATCHING ==========")

    for team_name in egyptian_teams:

        result = match_team(
            team_name,
            api_teams
        )

        api_team = result["api_team"]

        row = {
            "Original_Team_Name": team_name,
            "Normalized_Team_Name": normalize_name(team_name),
            "Team_ID": create_team_id(team_name),

            "TheSportsDB_ID": (
                api_team.get("idTeam", "")
                if api_team else ""
            ),

            "TheSportsDB_Name": (
                api_team.get("strTeam", "")
                if api_team else ""
            ),

            "TheSportsDB_Alternate_Names": (
                api_team.get("strTeamAlternate", "")
                if api_team else ""
            ),

            "Matched_Name": result["matched_name"],
            "Match_Method": result["method"],
            "Match_Score": result["score"],
            "Mapping_Status": result["status"]
        }

        mapping_rows.append(row)

        if result["status"] == "Needs Review":

            review_rows.append(row)

        elif result["status"] == "Unmatched":

            unmatched_rows.append(row)

        print(
            f"{team_name:30} -> "
            f"{result['status']} "
            f"({result['score']}%)"
        )

    # Save all files, including empty review files
    save_csv(
        MAPPING_FILE,
        mapping_rows
    )

    save_csv(
        REVIEW_FILE,
        review_rows
    )

    save_csv(
        UNMATCHED_FILE,
        unmatched_rows
    )

    matched_count = sum(
        row["Mapping_Status"] == "Matched"
        for row in mapping_rows
    )

    print("\n========== CLEANING SUMMARY ==========")

    print(
        f"Total Egyptian teams: {len(egyptian_teams)}"
    )

    print(
        f"Matched teams: {matched_count}"
    )

    print(
        f"Needs review: {len(review_rows)}"
    )

    print(
        f"Unmatched teams: {len(unmatched_rows)}"
    )

    print("\nFiles saved successfully:")

    print(MAPPING_FILE)
    print(REVIEW_FILE)
    print(UNMATCHED_FILE)

    print("\nTeam mapping completed successfully!")


if __name__ == "__main__":
    main()

