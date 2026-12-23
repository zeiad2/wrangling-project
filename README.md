# Football League Results and Team Dataset

## 1. Question

This project builds an integrated football dataset combining English Premier League and Egyptian Premier League results for the 2023/24 season.

It answers questions about match results, goals, home and away performance, and Egyptian team standings, while enriching team information using TheSportsDB.

## 2. Sources

The project uses three main data sources:

### 2.1 Football-Data.co.uk
- **URL:** https://www.football-data.co.uk/
- **Format:** CSV
- **Content:** English Premier League match results for the 2023/24 season, including match dates, home and away teams, goals, and match results.
- **Main defects:** Date formats and column conventions may require standardization. Team names may also differ between sources.

### 2.2 Wikipedia – Egyptian Premier League
- **URL:** https://en.wikipedia.org/wiki/2023%E2%80%9324_Egyptian_Premier_League
- **Format:** HTML
- **Content:** Egyptian Premier League results matrix and team standings for the 2023/24 season.
- **Main defects:** The results matrix does not provide individual match dates. The HTML structure may also change, which can affect extraction.

### 2.3 TheSportsDB
- **URL:** https://www.thesportsdb.com/
- **Format:** JSON API
- **Content:** Egyptian Premier League team information, including team names and external identifiers.
- **Main defects:** The API returned only 10 team records for a league containing 18 teams. Team names and alternate names may differ from the names used in other sources.

More details about source quality, defects, and handling decisions are documented in `reports/source_evaluation.md`.

## 3. How to Run

### Requirements
- Python 3.12 or a compatible Python version.
- Internet connection for downloading external data.
- Required Python packages listed in `requirements.txt`.

### Installation

Create a virtual environment:

```bash
py -m venv .venv
```

Install the required packages:

```bash
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### API Key

TheSportsDB ingestion script uses an API key through the `THESPORTSDB_API_KEY` environment variable.

A default demonstration key (`123`) is used if the environment variable is not set. For a personal key, set it in PowerShell:

```powershell
$env:THESPORTSDB_API_KEY="YOUR_API_KEY"
```

### Run the Complete Pipeline

From the project root directory, run:

```bash
.\.venv\Scripts\python.exe src/pipeline.py
```

The pipeline executes the project's data processing stages and generates the integrated dataset, validation results, and visualizations.

Raw snapshots are preserved in `data/raw/`. Running the pipeline may retrieve new snapshots depending on the ingestion scripts and available source data.

## 4. Row Counts

The following table summarizes the collected and processed data:

| Source | Raw Rows | Rejected Rows | Processed / Final Rows |
|---|---:|---:|---:|
| Football-Data.co.uk | 380 matches | 0 | 380 matches |
| Wikipedia | 18 team rows | 0 | 306 extracted matches |
| TheSportsDB | 10 team records | 0 | 10 team metadata records |

### Reconciliation

- Football-Data provided 380 English Premier League matches.
- Wikipedia provided a results matrix for 18 Egyptian teams. Transforming the matrix produced 306 matches.
- The integrated dataset contains **686 matches**: 380 English matches and 306 Egyptian matches.
- TheSportsDB records are team metadata, not match records, so they are not added to the integrated match count.
- No match rows were written to the rejected folder. Therefore, the rejected row count is zero.
- Team matching produced 7 matched teams, 1 team requiring review, and 10 unmatched teams. These are team-mapping outcomes, not rejected match records.

Raw file details, retrieval timestamps, source URLs, row counts, and SHA256 hashes are recorded in `data/raw/MANIFEST.csv`.

## 5. Key Cleaning Decisions

The following decisions were applied during data cleaning and integration:

1. **Preserving Raw Data:** Original downloaded files are kept unchanged in `data/raw/` to maintain traceability and allow the processing steps to be repeated.

2. **Team Name Normalization:** Team names are converted to lowercase, extra spaces and punctuation are removed, accents are normalized, and variations such as `&`, `al-`, and `el-` are standardized. This makes names easier to compare.

3. **Exact and Manual Matching:** Exact matching is performed using primary and alternate TheSportsDB team names. A manually verified mapping is also used for Al Ittihad because its name differs between sources.

4. **Fuzzy Matching Threshold:** Fuzzy matches are accepted automatically only when the similarity score is at least 92% and exceeds the next different team's score by at least 5 percentage points. This reduces incorrect team matches.

5. **Review and Unmatched Records:** Potential matches scoring at least 60% but not satisfying the automatic matching conditions are marked as `Needs Review`. Lower-scoring matches are marked as `Unmatched`. Unmatched teams are retained rather than being assigned invented metadata.

6. **Missing Match Dates:** Egyptian match dates are unavailable in the Wikipedia results matrix. Instead of inventing dates, missing dates are retained and identified using the `DateUnknown` field.

7. **Common Data Structure:** English and Egyptian match records are standardized into a common schema containing match IDs, dates, teams, goals, results, source, league, and season.

8. **Validation and Duplicate Checks:** Validation checks are performed to verify match IDs, team names, scores, result consistency, league and season values, date indicators, and source consistency.

## 6. Figures

Six visualizations were generated and saved in `reports/figures/`.

### Figure 1 – Total Goals by League
- English Premier League: 1,246 goals across 380 matches.
- Egyptian Premier League: 730 goals across 306 matches.
- **Finding:** The English Premier League had a higher total number of goals.

### Figure 2 – Match Results Distribution
- Home wins: 290.
- Away wins: 222.
- Draws: 174.
- **Finding:** Home wins were the most frequent match outcome.

### Figure 3 – Goals Distribution
- Matches with 2 goals: 151.
- Matches with 3 goals: 140.
- **Finding:** Two goals was the most common total-goals outcome.

### Figure 4 – Top 10 Egyptian Teams
- Al Ahly ranked first with 85 points.
- Pyramids ranked second with 79 points.
- **Finding:** Al Ahly finished ahead of Pyramids in the Egyptian league standings.

### Figure 5 – Home vs Away Goals
- Home goals: 1,073.
- Away goals: 903.
- **Finding:** Teams scored more goals at home than away.

### Figure 6 – Average Goals by League
- English Premier League: 3.28 goals per match.
- Egyptian Premier League: 2.39 goals per match.
- **Finding:** The average number of goals per match was higher in the English Premier League.

## 7. Limitations

The project has the following limitations:

1. **Limited API Coverage:** TheSportsDB returned metadata for only 10 out of the 18 Egyptian Premier League teams. Consequently, some teams have missing external metadata.

2. **Unavailable Egyptian Match Dates:** The Wikipedia results matrix does not provide individual match dates. Therefore, the 306 Egyptian matches have unknown dates, limiting chronological and time-based analysis.

3. **Different Source Structures:** The three sources provide data in different formats: CSV, HTML, and JSON. Changes in their structures may require updates to the ingestion and transformation scripts.

4. **Team Name Matching:** Some team names could not be reliably matched with TheSportsDB. Fuzzy matching and manual mapping reduce this problem, but some records still require review.

5. **Limited Historical Coverage:** The project focuses on the 2023/24 season and does not provide a complete multi-season historical analysis.

6. **Visualization Limitations:** Since Egyptian match dates are unavailable, chronological performance trends cannot be reliably generated for that league.

7. **External Data Dependency:** The availability and completeness of API data and external web sources may change over time. Re-running the pipeline may therefore produce different results.

## 8. Team Roles

| Team Member | Role | Responsibilities |
|---|---|---|
| [Name 1] | Files and Profiling Lead | Source evaluation, raw snapshots, manifest, initial data inspection, and data quality report. |
| [Name 2] | API and Integration Lead | TheSportsDB API ingestion, handling API responses, and integrating datasets from different sources. |
| [Name 3] | Scraping and Text Processing Lead | Wikipedia data extraction, HTML parsing, and text processing. |
| [Name 4] | Cleaning Lead | Team name normalization, exact and fuzzy matching, manual mappings, and cleaning documentation. |
| [Name 5] | Dates and Transformation Lead | Date parsing, match transformation, team standings, and visualization generation. |
| [Name 6] | Validation and Publishing Lead | Validation checks, logging, configuration, pipeline execution, final datasets, data dictionary, and README documentation. |

Each team member is responsible for maintaining and documenting the files related to their assigned tasks.
