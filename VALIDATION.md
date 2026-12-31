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
