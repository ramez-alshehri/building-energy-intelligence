# Dataset Profile

## Method

Generated with `python -B scripts/profile_data.py`. Each CSV is streamed once using Python's standard library. Counts and timestamp ranges use all rows. Types are inferred from nonempty values in the first 1,000 rows only. Full column names, sample types, sites and unmatched identifiers are in ignored local artifacts/profiling/profile.json. Raw file sizes and modification times were checked before and after each scan.

## Dimensions

| File | Rows excluding header | Columns | Bytes | Timestamp range |
|---|---:|---:|---:|---|
| electricity.csv | 17,544 | 1,579 | 174,239,039 | 2016-01-01 00:00:00 to 2017-12-31 23:00:00 |
| chilledwater.csv | 17,544 | 556 | 78,842,043 | 2016-01-01 00:00:00 to 2017-12-31 23:00:00 |
| metadata.csv | 1,636 | 32 | 272,024 | None to None |
| weather.csv | 331,166 | 10 | 19,457,782 | 2016-01-01 00:00:00 to 2017-12-31 23:00:00 |

All timestamps parsed and all rows had the expected field count. Ranges do not establish complete temporal coverage.

## Structure and relationships

- Electricity has 1,578 building columns and chilled water has 555. They share 541 column identifiers. These are not counts of buildings with valid readings.
- Metadata has 1,636 unique building IDs with 0 duplicated IDs. Electricity and chilled water have 0 and 0 unmatched column IDs, respectively.
- Metadata and weather each contain 19 sites and have no unmatched site IDs. Weather rows by site range from 16,860 to 17,544. Metadata has 16 nonempty primary-use categories and 21 rows with blank use.
- Weather has 0 duplicate site/timestamp pairs. Timestamp completeness, missing weather values and actual site-time alignment remain unverified.
- Meter tables are wide with one row per timestamp and building-named value columns. Proposed logical grain is building, meter type and hour. Metadata appears one row per building. Weather appears one row per site and timestamp. Meter timestamp uniqueness has not been checked.
- Candidate joins are meter column name to metadata building_id, then metadata site_id plus timestamp to weather site_id and timestamp. No production join was performed. Validate meter timestamp uniqueness, weather time zone alignment and join cardinality before use.

## Limitations and questions

The first 1,000 rows may not represent later values or sites. Numeric classification only means values parsed as numbers in the sample. Full validation, nulls, duplicates, coverage, units, DST and interval alignment remain open. Raw electricity is electrical energy and chilled water is thermal energy. No cohort selected. License discrepancy remains unresolved for redistribution.
