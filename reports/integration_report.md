# Data Integration Report
## Football League Results & Team Dataset

### 1. Objective
The integration stage combines match results collected from two football data sources into one consistent match dataset for the 2023/24 season.

### 2. Sources used
| Source | Role in the project |
|---|---|
| Football-Data.co.uk | English Premier League match results |
| Wikipedia | Egyptian Premier League results and standings |
| TheSportsDB | Supplementary Egyptian team metadata |

TheSportsDB team metadata is maintained separately and linked through the team-name mapping output; it is not a source of match scores in the integrated match file.

### 3. Integration process
1. Load the cleaned English match dataset, including parsed dates.
2. Load the Egyptian match records extracted from the Wikipedia results table.
3. Standardize the output columns so both leagues use the same match structure.
4. Assign unique project Match_ID values with league-specific prefixes.
5. Add the `League`, `Season`, and `Source` fields.
6. Preserve unavailable Egyptian match dates as missing and use `DateUnknown` to identify them.
7. Append the two league datasets into one integrated dataset.

### 4. Output
**File:** `data/interim/integrated_matches.csv`

| Measure | Integrated result |
|---|---:|
| Total matches | 686 |
| English Premier League | 380 |
| Egyptian Premier League | 306 |
| Matches with known dates | 380 |
| Matches with unknown dates | 306 |
| Missing scores | 0 |
| Duplicate Match_ID values | 0 |

### 5. Integration decisions and limitations
- English and Egyptian records share a common schema to support combined analysis.
- League-specific Match_ID prefixes help distinguish records and maintain unique identifiers.
- Egyptian dates were not inferred or generated because they were unavailable in the extracted source.
- TheSportsDB team matching is handled in separate mapping files. Uncertain matches are not assigned invented API IDs.

### 6. Validation
The integrated dataset was checked by `src/validation.py`. The latest validation report records 10 PASS results and 0 failures.

### 7. Conclusion
The integration stage produced a unified dataset of 686 matches across the English and Egyptian Premier Leagues. The two leagues can be compared on score-based measures, while date-based comparisons must account for the missing Egyptian match dates.
