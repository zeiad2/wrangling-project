# Data Transformation Report

## Project
Football League Results and Team Dataset, 2023/24

## 1. Objective
Transform the English and Egyptian league source data into consistent match records and an Egyptian team-season table for integration, validation and visualization.

## 2. Input data
| Source | Input | Records |
|---|---|---:|
| Football-Data.co.uk | English league CSV snapshot | 380 matches |
| Wikipedia | Egyptian league HTML results matrix | 18 teams |
| TheSportsDB | Team metadata JSON | 10 team records |

TheSportsDB metadata is used for team enrichment through the cleaning and matching stages.

## 3. Transformation steps

### Date processing
`src/dates.py` preserves the original English date in `Date_raw`, parses dates with the explicit day/month/year format, and saves them as `YYYY-MM-DD`. It adds the season and a date-unknown flag. Nonempty dates that fail parsing are written to a rejected-date file if failures occur. The Egyptian results matrix does not provide individual match dates, so these remain empty and `DateUnknown` is set to true. The code standardizes dates; it does not convert match times between time zones.

### Egyptian match extraction
`src/transformation.py` reads the saved Wikipedia HTML with BeautifulSoup, locates the results matrix, checks the expected 18 teams and extracts scores using a regular expression. Different dash characters in scores are normalized. Self-matches and cells without a valid score are skipped. The extracted records include the season, teams, goals, date status and source.

### Team-season aggregation
For each Egyptian team, the transformation calculates played matches, wins, draws, losses, goals for and against, goal difference and points. Points are calculated as 3 per win and 1 per draw. The table is sorted by points, goal difference and goals for. Recent form is unavailable because match dates are missing. `src/team_season.py` subsequently adds confirmed team metadata using a left join.

### Match integration
`src/integration.py` maps both leagues to a shared schema, converts goal columns to numeric values, trims team names, derives match results (H, D, A), and concatenates the records. It adds league-specific match IDs, source and season fields.

## 4. Outputs and reconciliation
| Output | Records |
|---|---:|
| `data/interim/football_data_E0_2324_dates.csv` | 380 |
| `data/interim/egyptian_league_2023_24_matches.csv` | 306 |
| `data/interim/egyptian_league_2023_24_team_table.csv` | 18 |
| `data/interim/egyptian_team_season.csv` | 18 |
| `data/interim/integrated_matches.csv` | 686 |

The integrated match count is 380 + 306 = 686. The saved validation report records zero duplicate match IDs and zero invalid-score rows.

## 5. Visualizations
`src/visualization.py` creates six figures in `reports/figures/`.

| Figure | Purpose |
|---|---|
| 01 Total goals by league | Compare total goals across leagues |
| 02 Match results distribution | Count home wins, draws and away wins |
| 03 Goals distribution | Show the distribution of total goals per match |
| 04 Egyptian top 10 teams | Compare teams by points |
| 05 Home vs away goals | Examine scoring patterns by league |
| 06 Average goals by league | Compare goals per match |

The saved project results report 1,246 English league goals and 730 Egyptian league goals, or approximately 3.28 and 2.39 goals per match respectively. The leagues have different match counts, so average goals per match helps put the totals in context.

## 6. Limitations
- Egyptian match dates are unavailable in the source matrix, limiting chronological analysis and recent-form calculations.
- HTML table changes may require updates to the extraction logic.
- Team metadata coverage is incomplete and depends on the separate matching stage.
- The transformation skips cells without a recognizable score, so output counts should be checked against the source when rerunning.

## 7. Reproduction
From the project root, after installing the dependencies, run `python src/pipeline.py` to process the saved inputs. Review `reports/validation_report.csv` and the generated figures afterward. Source ingestion is handled by separate scripts.
