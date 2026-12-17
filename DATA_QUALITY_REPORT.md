# Data Quality Audit

## Scope and method

P03-B audited the four local BDG2 files from the revision recorded in [DATA_SOURCES.md](DATA_SOURCES.md). Run `python -B scripts/audit_data_quality.py` from the repository root. The script verifies SHA-256 and size against the pinned download manifest, then streams each CSV once for analytical checks. It keeps counters, run state and nominal keys in memory. Raw file sizes and modification times were unchanged across the audit.

Empty or whitespace-only fields and case-insensitive NaN are treated as source missing markers. Other unparsable values and nonfinite numeric values are counted separately. Finite readings include positive, zero and negative readings. All meter percentages below use all meter cells in the relevant file and year. Runs are measured within each meter column over consecutive nominal hourly timestamps in file order. Annual run counts stop at year boundaries. Zeros remain observations.

## Meter quality

| Meter | Year | Cells | Missing (percent) | Finite | Positive | Zero (percent) | Negative | Nonnumeric | Nonfinite |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Electricity | 2016 | 13,861,152 | 743,821 (5.37%) | 13,117,331 | 12,426,523 | 690,808 (4.98%) | 0 | 0 | 0 |
| Electricity | 2017 | 13,823,280 | 568,274 (4.11%) | 13,255,006 | 12,786,056 | 468,950 (3.39%) | 0 | 0 | 0 |
| Chilled water | 2016 | 4,875,120 | 507,814 (10.42%) | 4,367,306 | 3,564,329 | 802,977 (16.47%) | 0 | 0 | 0 |
| Chilled water | 2017 | 4,861,800 | 168,698 (3.47%) | 4,693,102 | 3,885,974 | 807,128 (16.60%) | 0 | 0 | 0 |

| Meter | Period | Entirely missing columns | Longest missing run (hours) | Longest zero run (hours) | Zero runs exceeding 24 hours |
|---|---|---:|---:|---:|---:|
| Electricity | 2016 | 35 | 8,784 | 8,784 | 1,514 |
| Electricity | 2017 | 26 | 8,760 | 8,760 | 592 |
| Electricity | Both years | 2 | 17,544 | 17,544 | 2,080 |
| Chilled water | 2016 | 34 | 8,784 | 8,784 | 2,281 |
| Chilled water | 2017 | 7 | 8,760 | 8,760 | 2,536 |
| Chilled water | Both years | 5 | 17,544 | 17,544 | 4,699 |

The electricity table contains 1,578 meter columns and the chilled-water table contains 555. Electricity is electrical energy and chilled water is thermal energy. Full-year zero runs and missing runs warrant review before interpreting coverage or demand.

## Structure, time and keys

All four files had unique nonblank headers and zero malformed rows. Both meter files start with the timestamp column. All meter and weather timestamps parsed as offset-free values. Meter timestamps were ordered with zero duplicates in either year. Both meter files shared all 8,784 nominal hours in 2016 and 8,760 in 2017, with zero missing or unexpected hour labels and zero keys unique to either file.

Metadata had 1,636 unique building IDs across 19 sites. Building and site IDs were populated and passed the audit's identifier format and site-prefix checks. Meter column IDs all had metadata matches. Metadata and weather shared all 19 site identifiers. Weather had zero duplicate site-time keys and zero keys absent from the corresponding meter time index. Missing weather keys in the table below apply to each meter index.

Metadata declares six timezone labels with no blanks or conflicting labels within sites. The local Python installation could not resolve those labels through its IANA timezone database. The source documents local meter time. The files provide offset-free labels and show all nominal meter hours, so the encoding of skipped and repeated DST hours remains unresolved. The weather comparison checks labels only. Confirm the time basis and interval boundaries before any production join.

Both area fields were finite and positive for all 1,636 buildings. All pairs agreed within a 1% relative difference using the square-foot conversion. That threshold is a screening rule and area definitions remain to be verified. Primary use was blank for 21 buildings.

## Weather and shared buildings

| Year | Nominal site-hours | Weather keys present | Missing site-hours | Site row range | Site-hours with finite air temperature |
|---|---:|---:|---:|---:|---:|
| 2016 | 166,896 | 166,083 (99.51%) | 813 | 8,455–8,784 | 165,998 (99.46%) |
| 2017 | 166,440 | 165,083 (99.18%) | 1,357 | 8,246–8,760 | 165,040 (99.16%) |

Weather percentages above use all nominal site-hours. Variable counts below use the observed weather rows in each year. All variables had zero nonnumeric and nonfinite values after missing marker handling. Finite values were screened for parsing. Physical validity and source sentinel meanings remain open. In particular, one-hour precipitation had 6,027 negative values in 2016 and 6,286 in 2017, and six-hour precipitation had 1,733 and 1,849.

| Variable | Missing / 166,083 in 2016 | Missing / 165,083 in 2017 |
|---|---:|---:|
| airTemperature | 85 | 43 |
| cloudCoverage | 85,624 | 85,363 |
| dewTemperature | 143 | 185 |
| precipDepth1HR | 67,820 | 65,366 |
| precipDepth6HR | 157,084 | 155,920 |
| seaLvlPressure | 10,718 | 10,906 |
| windDirection | 6,592 | 6,413 |
| windSpeed | 328 | 246 |

All 541 shared meter columns matched metadata and had positive finite floor area. Of those buildings, 523 had primary use populated. In 2016, 142 had finite electricity readings for all nominal hours, 155 had finite chilled-water readings for all hours and 105 met both conditions. The corresponding 2017 counts were 216, 244 and 198. These counts include zeros. Annual reading counts, completeness and site weather coverage are in the ignored local `artifacts/quality/` JSON files. No production merge was performed.

## Validation and implications for P03-C

Synthetic fixtures passed for missing markers, finite and invalid parsing, timestamp parsing, leap-year grid coverage, percentage denominators and consecutive runs, including the strict threshold above 24 hours. Meter observation categories and weather variable totals reconciled. All four hashes and byte counts matched the manifest. Git confirmed raw files and detailed quality outputs were untracked and ignored.

For P03-C, use 2016 quality metrics to define eligibility. Review sustained zeros, confirm floor-area semantics and building use, assess annual weather and meter overlap, and resolve the site-time convention before using matched weather observations. Keep 2017 quality descriptive. No cohort was selected. Redistribution terms remain unresolved.
