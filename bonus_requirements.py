"""Project 15 season integrity checks and required diagnostic figures."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "interim"
RAW = ROOT / "data" / "raw"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"


def add_round_order(df):
    """Use dates when known; Egyptian grid has no chronology, so retain row order."""
    result = df.copy()
    result["_date"] = pd.to_datetime(result["Date"], errors="coerce")
    result["_source_order"] = range(len(result))
    result["_sort_date"] = result["_date"].fillna(pd.Timestamp("1900-01-01"))
    result = result.sort_values(["League", "Season", "_sort_date", "_source_order"])
    return result


def compute_running_points(matches):
    rows = []
    for (league, season), group in add_round_order(matches).groupby(["League", "Season"], sort=False):
        points = {}
        played = {}
        for _, match in group.iterrows():
            h, a = match["HomeTeam"], match["AwayTeam"]
            hg, ag = match["HomeGoals"], match["AwayGoals"]
            if pd.isna(hg) or pd.isna(ag):
                continue
            points.setdefault(h, 0); points.setdefault(a, 0)
            played.setdefault(h, 0); played.setdefault(a, 0)
            if hg > ag: points[h] += 3
            elif hg < ag: points[a] += 3
            else: points[h] += 1; points[a] += 1
            played[h] += 1; played[a] += 1
            for team in (h, a):
                rows.append({"League": league, "Season": season, "Team": team,
                             "MatchesProcessed": played[team], "RunningPoints": points[team]})
    return pd.DataFrame(rows)


def round_robin_check(matches):
    rows = []
    for (league, season), group in matches.groupby(["League", "Season"]):
        teams = sorted(set(group["HomeTeam"].dropna()) | set(group["AwayTeam"].dropna()))
        counts = {}
        for _, m in group.iterrows():
            pair = tuple(sorted((str(m.HomeTeam), str(m.AwayTeam))))
            counts[pair] = counts.get(pair, 0) + 1
        for a in teams:
            for b in teams:
                if a < b:
                    observed = counts.get((a,b), 0)
                    rows.append({"League":league,"Season":season,"Team_A":a,"Team_B":b,
                                 "Meetings":observed,"Expected":2,"Status":"PASS" if observed==2 else "FAIL"})
    return pd.DataFrame(rows)


def main():
    sns.set_theme(style="whitegrid")
    FIGURES.mkdir(parents=True, exist_ok=True); REPORTS.mkdir(parents=True, exist_ok=True)
    matches = pd.read_csv(DATA / "integrated_matches.csv")
    matches["HomeGoals"] = pd.to_numeric(matches.HomeGoals, errors="coerce")
    matches["AwayGoals"] = pd.to_numeric(matches.AwayGoals, errors="coerce")
    matches["TotalGoals"] = matches.HomeGoals + matches.AwayGoals
    # Deliver reproducible derived tables.
    mapping = pd.read_csv(DATA / "team_name_mapping.csv")
    mapping.to_csv(ROOT / "data" / "final" / "team_name_mapping.csv", index=False, encoding="utf-8-sig")
    standings = pd.read_csv(DATA / "egyptian_team_season.csv")
    standings.to_csv(ROOT / "data" / "final" / "team_season_table.csv", index=False, encoding="utf-8-sig")
    running = compute_running_points(matches)
    running.to_csv(DATA / "running_points.csv", index=False, encoding="utf-8-sig")
    checks = round_robin_check(matches)
    checks.to_csv(REPORTS / "round_robin_validation.csv", index=False, encoding="utf-8-sig")

    # Points race: only match records with dates have chronological meaning.
    dated = running[running.League.eq("English Premier League")]
    if not dated.empty:
        top = matches.loc[matches.League.eq("English Premier League"), ["HomeTeam","AwayTeam"]].stack().value_counts().head(6).index.tolist()
        fig, ax = plt.subplots(figsize=(10,6))
        for team, g in running[running.Team.isin(top)].groupby("Team"):
            g = g.sort_values("MatchesProcessed").drop_duplicates("MatchesProcessed", keep="last")
            ax.plot(g.MatchesProcessed, g.RunningPoints, label=team)
        ax.set(title="Running Points — English Premier League 2023/24", xlabel="Matches processed (date order)", ylabel="Points")
        ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(FIGURES/"07_points_race.png", dpi=180); plt.close(fig)

    avg = matches.groupby(["League","Season"])[["HomeGoals","AwayGoals"]].mean().reset_index().melt(id_vars=["League","Season"], var_name="Venue", value_name="Average goals")
    fig, ax = plt.subplots(figsize=(9,5)); sns.barplot(data=avg, x="League", y="Average goals", hue="Venue", ax=ax); ax.set_title("Average Home vs Away Goals by Season"); fig.tight_layout(); fig.savefig(FIGURES/"08_home_away_average_by_season.png",dpi=180); plt.close(fig)
    fig, ax = plt.subplots(figsize=(9,5)); sns.histplot(data=matches, x="TotalGoals", hue="League", discrete=True, multiple="layer", ax=ax); ax.set_title("Total Goals per Match"); fig.tight_layout(); fig.savefig(FIGURES/"09_total_goals_histogram.png",dpi=180); plt.close(fig)

    # Missingness before/after: raw English source versus cleaned integrated schema.
    raw_files = sorted(RAW.glob("football_data_E0_2324_*.csv"))
    before = pd.read_csv(raw_files[-1]) if raw_files else pd.DataFrame()
    miss = []
    for col, val in (before.isna().mean()*100).items(): miss.append({"Stage":"Before cleaning (raw E0)","Column":col,"Missing percent":val})
    for col, val in (matches[matches.League.eq("English Premier League")].isna().mean()*100).items(): miss.append({"Stage":"After cleaning (integrated E0)","Column":col,"Missing percent":val})
    missing = pd.DataFrame(miss); missing.to_csv(REPORTS/"missingness_before_after.csv",index=False,encoding="utf-8-sig")
    fig, ax = plt.subplots(figsize=(11,7)); sns.barplot(data=missing, y="Column", x="Missing percent", hue="Stage", ax=ax); ax.set_title("Missing Values Before and After Cleaning"); fig.tight_layout(); fig.savefig(FIGURES/"10_missingness_before_after.png",dpi=180); plt.close(fig)
    # Numeric column transformation: raw source FTAG/FTHG values versus cleaned goals.
    before_goals = pd.to_numeric(before.get("FTHG", pd.Series(dtype=float)),errors="coerce").dropna()
    fig, ax = plt.subplots(figsize=(9,5));
    if not before_goals.empty: sns.histplot(before_goals, discrete=True, stat="density", label="Raw FTHG", alpha=.45, ax=ax)
    sns.histplot(matches.loc[matches.League.eq("English Premier League"),"HomeGoals"].dropna(),discrete=True,stat="density",label="Cleaned HomeGoals",alpha=.45,ax=ax)
    ax.legend(); ax.set(title="Home Goals Before and After Cleaning",xlabel="Goals",ylabel="Density"); fig.tight_layout(); fig.savefig(FIGURES/"11_home_goals_before_after.png",dpi=180); plt.close(fig)

    # Merge coverage counts from mapping table, explicitly document API coverage.
    status = mapping.Mapping_Status.value_counts().rename_axis("Mapping status").reset_index(name="Teams")
    status.to_csv(REPORTS/"team_mapping_coverage.csv",index=False,encoding="utf-8-sig")
    fig, ax = plt.subplots(figsize=(8,5)); sns.barplot(data=status,x="Mapping status",y="Teams",ax=ax); ax.set_title("Team Metadata Merge Coverage"); fig.tight_layout(); fig.savefig(FIGURES/"12_merge_coverage.png",dpi=180); plt.close(fig)
    summary = ["# Project 15 requirement completion notes", "",
      "- European seasons available in the submitted raw folder: 2324 only. Date parsing uses the explicit `%d/%m/%Y` format configured in `src/dates.py`; no other season files were supplied.",
      "- The final team mapping and team-season deliverables are emitted under `data/final/`.",
      "- The Egyptian Wikipedia grid provides no chronological match dates. Its running points are therefore omitted from the points race rather than presented as a chronological race.",
      "- Home/away averages, goals histogram, before/after missingness and home-goal distributions, mapping coverage, and pairwise round-robin checks are generated by this script.",
      "- The pairwise check is intentionally reported as observed; it does not silently assume the Egyptian table or source is complete.", ""]
    (REPORTS/"project15_completion_notes.md").write_text("\n".join(summary),encoding="utf-8")
    print("Project 15 diagnostics and deliverables generated.")

if __name__ == "__main__": main()
