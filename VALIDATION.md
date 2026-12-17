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
