# Source Evaluation

This section evaluates the three sources used in the project in terms of their role, accessibility, structure, and known limitations.

## 1. Football-Data.co.uk

- **Data type:** Structured football match-results data, distributed as downloadable season files.
- **Reliability:** A specialist football-results data source suitable for match-level analysis. As with any external dataset, values should still be validated.
- **Readability:** Relatively easy to process because the data is tabular and available in CSV format.
- **Cleanliness:** The data can be loaded directly into pandas, but date formats and team-name consistency require attention.
- **Longevity:** Historical season files make it useful for reproducible season-based analysis, subject to continued availability of the website.
- **Known defects:** Date strings require parsing; team names and column conventions may vary across sources or seasons.
- **How we will handle the defects:** Preserve the downloaded raw file, parse dates in the processing stage, standardize the output schema, and run validation checks on scores, results, identifiers, and league counts.

## 2. Wikipedia — Egyptian Premier League

- **Data type:** Semi-structured HTML table containing league results and standings.
- **Reliability:** Useful as a publicly accessible reference, but pages can be edited and should not be treated as a guaranteed machine-maintained database.
- **Readability:** Human-readable, but extracting the results matrix requires HTML parsing and transformation.
- **Cleanliness:** Team names and table structure may require normalization. The extracted results used in this project do not provide match dates.
- **Longevity:** Historical season pages can remain accessible, but page structure and content may change.
- **Known defects:** The results matrix does not provide usable match dates in the extracted table; HTML layout may also change.
- **How we will handle the defects:** Save the retrieved HTML snapshot, parse the matrix into match records, standardize team names, retain missing dates as unavailable, and document the limitation rather than inventing dates.

## 3. TheSportsDB

- **Data type:** API-based sports metadata, including team names, identifiers, and available team information.
- **Reliability:** Provides structured API responses, but coverage depends on the teams and records available through the service.
- **Readability:** JSON responses are straightforward to process programmatically.
- **Cleanliness:** Team names may differ from names used by the league-results source; alternate names can help but do not guarantee a match.
- **Longevity:** API access and available records depend on the continued operation and coverage of the external service.
- **Known defects:** The retrieved response contained metadata for only 10 Egyptian teams, fewer than the 18 teams in the league table. Some team names could not be confidently matched.
- **How we will handle the defects:** Keep the raw JSON response, compare main and alternate names, record match methods and scores, manually map only the confirmed Al Ittihad match, and leave uncertain teams as Needs Review or Unmatched.

## Overall assessment

The three sources serve different purposes and have different structures. Football-Data.co.uk provides structured English match results, Wikipedia supplies Egyptian results and standings that require HTML transformation, and TheSportsDB supplements team metadata. Their outputs are standardized during processing, while source-specific limitations are retained and documented.
