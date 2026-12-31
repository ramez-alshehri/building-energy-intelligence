# Validation and release gates

## Data
- Record source URL, version, license/redistribution terms, file inventory and checksums.
- Audit missing/duplicate timestamps, DST/timezone, zero/negative values and gaps by meter/building. Distinguish invalid readings from genuine zero.
- Confirm meter units and interval semantics; validate conversions, joins and unique keys; log row counts/exclusions.
- Do not combine thermal and electrical energy or impute across split boundaries using future data.
- Select comparable buildings using predeclared quality criteria and document exclusions.

## Analysis and models
- Reconcile SQL, Python and BI totals, date filters, denominator and units.
- Report energy intensity for matching time windows and verified floor area. Avoid extrapolating incomplete periods without disclosure.
- Chronological train/validation/test; record dates, seed, features, preprocessing fitted only on training, and information availability.
- Compare baseline and candidate models on identical test rows. MAE and RMSE in electricity units; WAPE = sum absolute error / sum absolute actual, undefined if denominator is zero. Report per-building and aggregate results.
- Set deviation thresholds on validation, not test. Report alert frequency and illustrative cases; no claimed detection precision/recall without verified labels.
- Weather associations are not causal; occupancy and operational changes may be unobserved.
- Scenario cost = positive flagged electricity excess times assumed tariff; do not call it verified savings or add thermal cooling to electricity.

## Engineering and publication
- Reproducible commands, environment versions and actual test logs. No secrets, raw data, private paths or unauthorized derived artifacts in commits.
- Verify dashboard calculations, filters and actual native file; label mockups.
- Review redistribution rights for all included data/artifacts and choose project code license explicitly before release.
- README distinguishes implemented features, proposed features, source limitations and independent-project status.
- Owner approves each task before publishing. Target rubric: data 25, methodology 25, code 15, business 20, documentation 15. Score only against evidence; target 90/100, not a preassigned grade.

## Batch 02 verification checkpoint

P04 validates the source-intended nominal join with approved use limited to research. Reconcile unique keys, row counts, weather misses and original fields. Use DST and match filters for the weather pathway, with 2016 train and validation folds and a separate 2017 holdout. Six output digests and pinned input integrity passed. Physical alignment remains an explicit scientific limitation. See DATA_PREPARATION.md.

P05 verified SQLite database integrity, referential integrity, fold and join coverage and independent Python reconciliation for energy, intensity and nominal peak. See DATABASE.md. Power BI reconciliation remains in its own stage.

## Batch 03 checks

EDA verified the development partition, pinned cohort and input fingerprints and reconciled totals, intensity and nominal peak against SQLite. Modeling fixtures covered missing and zero targets, strictly past observations, WAPE with a zero denominator and a ridge fit. Common validation populations agreed. Replay of 2016 validation metrics was identical before freezing. Episode fixtures validated strict bounds, missing and interrupted hours, signed minimum-duration groups and positive excess accounting. The single 2017 run verified frozen code and inputs, source and cohort integrity, common-population counts and excess reconciliation. The full local receipts remain ignored.

## Final frozen diagnostic verification

The owner-authorized diagnostic script verified frozen model, preprocessing, policy, cohort and source fingerprints before scoring. Independent native and common metrics, 20 MAD thresholds and both episode ledgers reconciled. Numeric tolerance was relative 1e-10 and absolute 1e-8. Keys, boundaries and counts matched exactly. The fixture covered zero MAD, zero WAPE denominator, gaps, signs and building separation. All 29 checked extreme keys matched the raw source. Post-write digest, row-count and Git exclusion checks passed. See BATCH03_TECHNICAL_REVIEW.md for local schemas and remaining limitations.

## Historical Batch 04 export checkpoint

P09 verified the nine KPI definitions against SQLite and frozen prediction and anomaly artifacts. Python and SQL reconciled annual outputs and targeted filter cases. Export checks covered eight local CSV digests, dimension keys, 350,880 observations, 964 episode keys, matched expected rows, all-phase anomaly counts, complete-portfolio peak, positive flat tariff and stable tie rules. M definitions, DAX and theme passed structural source-file checks. Native Power Query, DAX runtime, filter behavior, refresh and report rendering remain manual and unverified. See POWER_BI_GUIDE.md for the validation matrix.

## Executed local Desktop semantic-model verification

Full XMLA import and recalculation passed. Verified eight table counts, six active single-direction relationships, 26 measures without semantic errors, 31 receipt fields, four independently calculated SQLite filter scopes, three tariff amounts and all 964 frozen episode ranks. Desktop report rendering, native file save/reopen and the per-file Auto date/time switch remain outside this execution checkpoint.

## Historical P10 native PBIR validation

The saved local P10 project now contains five native PBIR pages and the approved embedded theme. Static validation passed for 103 PBIR definition documents, 95 visuals (48 data-bound), 11 configured filter expressions and all navigation targets. All 15 semantic-model files in the pre-authoring hash manifest remain byte-identical. Desktop reopening, rendering and live report interactions remain pending. P09 and P10 remain pending review.

Ran the Python authoring script on a candidate PBIR folder, then used its `--apply` mode to revalidate before writing the live report. The script checks the official versioned PBIR schemas through PowerShell `Test-Json`, TMDL fields, sorting, filter aliases and bindings, all nine KPI measures, paired actual and expected bindings, theme identity, visual boundaries and overlapping positions. It verifies the report against the candidate checksums and compares the semantic model with the backup manifest. The receipt is `artifacts/batch04/pbir_authoring_validation.json`. The saved PBIP link and backup ZIP passed independent checks. The fixed scatter has 168 paired nonblank source observations. Comparison with the backup found 100 new and three modified native report files. Git checks confirmed private data and artifacts were ignored and untracked. `git diff --check` passed with line-ending notices. See POWER_BI_GUIDE.md for the remaining Desktop checks.

## Historical P10 visual refinement validation

The owner confirmed that the prior report functionality, slicers, model metrics and chart interactions worked in Desktop. The refined native report is saved locally and awaits manual visual review in Fit to page. P09 and P10 remain pending review.

The refinement passed 103 official PBIR schema validations, 95 exact visual-behavior comparisons, 14 configured filter-expression checks and layout bounds and overlap checks. All 18 semantic-model and local cache files matched the backup SHA-256 manifest. Static Segoe UI measurements checked 22 text boxes, 14 card heights and the widths of the two-year electricity and cooling totals.

The authoring script ran in candidate and apply modes with `--refine-design`. It compared the Desktop-saved baseline with the candidate and the live report. Query roles, fields and sorting, filter payloads, slicer selections, navigation actions, and page interactions were preserved. The embedded theme matches the theme source. The private receipt is `artifacts/batch04/pbir_visual_refinement_validation.json`. Git exclusions and `git diff --check` passed.

## Historical P10 final visual polish validation

The owner visually reviewed the saved five-page PBIP in Desktop and confirmed that its filters and analytical interactions work. The final polish is applied to that saved report and awaits a focused Desktop visual check. P09 and P10 remain pending approval.

The final polish passed 103 PBIR schema checks, 95 behavior comparisons, 13 configured filter-expression checks, and layout boundary and overlap checks. Two isolated candidates produced the same 104 files byte-for-byte, including the theme. The live project matches the candidate. All 18 semantic-model and cache files matched the pre-polish SHA-256 manifest. Static Segoe UI checks passed for 22 text boxes and the 14 card height budgets and both two-year electricity and cooling total widths.

The command used --final-polish against the Desktop snapshot, followed by --apply with Desktop closed. It preserved the manually positioned charts, evidence tables and partition slicers, and verified 10.71 px KPI clearance and both disabled totals. The live diff contains 20 visual definitions. The private receipt is `artifacts/batch04/pbir_final_polish_validation.json`. Git exclusions and git diff --check passed.

Open the local PBIP in Desktop Fit to page. Confirm four visible model rows without totals in each evidence table, the expected-card gap, the nominal-hour and residual labels, both scatter units, full episode-key access, and the source panel without internal scrolling. Long episode IDs may still appear shortened in the executive table. The investigation table gives them more width and both retain the original field. The residual axis retains full source timestamp strings. Broad-scope scale compression remains part of the displayed evidence. The current polish was not visually tested in Desktop.

## Batch 04 final acceptance

Batch 04 is Approved — Research Scope. The owner accepted P09 and P10 and explicitly confirmed that the final Power BI Desktop Refresh completed without errors. Overall progress is 11/14 approved stages (78.6%), counting P00 through P13 as stages. P11, P12 and P13 have not started.

The owner confirmed successful rendering on all five pages, accepted the final OpenBlue-inspired visual design, verified complete KPI values and tested navigation and slicers. All four models were visible in each evidence table. Full episode identifiers were readable on Anomaly Investigation. The owner accepted minor truncation on Executive Overview. Refresh and these visual tests were performed by the owner.

| 2017 Executive Overview KPI | Owner-verified display |
|---|---:|
| Observed electricity | 49,921,802.54 kWh |
| Electricity EUI | 155.53 kWh/m² |
| Complete coincident peak | 226,913.00 kW |
| Cooling thermal energy | 362,743,988.81 kWh (thermal) |
| Potential excess electricity | 435,252.16 kWh |
| Anomaly rate | 8.93% |
| Hypothetical cost at USD 0.12/kWh | USD 52,230.26 |

The read-only closure checks passed for 103 PBIR schema documents, the local PBIP links, 95 visual positions, 48 bound queries, 25 navigation actions, 14 configured filter expressions, and the eight tables, six relationships and 26 measures in the saved semantic model. All seven owner-read KPI values match BUSINESS_ANALYSIS.md. The anomaly rate and hypothetical cost also passed an arithmetic check. Both Batch 04 Python scripts parsed successfully. Compared with the pre-polish snapshot, the Desktop-saved model has cache/settings differences and TMDL metadata changes for culture suggestions, Power Query ordering and Calendar date annotations. Relationship, Power Query expression and measure definitions were unchanged in this comparison. The saved report retains the candidate's visual layout, bound queries and interactions. Desktop saved the 2017 year selection and opening page and omitted the explicit totals formatting override from the two model tables. The owner confirmed that all four model rows remained visible. No PBIP or model files were edited during closure.

`git diff --check` passed. Git checks found that the local PBIP, raw and processed data, caches and backups were ignored and untracked. No files were staged.

Physical timestamp alignment remains unverified. The floor-area definition remains provisional. Redistribution rights remain unresolved and the report, data and restricted artifacts stay local. Ridge did not outperform the references on holdout MAE or WAPE, and extreme observed readings dominate squared errors. Anomalies are research-level investigation candidates. Potential excess is not confirmed waste. Scenario costs use hypothetical tariffs and are not actual bills or guaranteed savings.
