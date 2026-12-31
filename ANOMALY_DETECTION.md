# P08 Residual Anomaly Screening

The frozen objective, completeness rules and calibration plan are in MODELING_PROTOCOL.md. The selected meter-only ridge supplies expected electricity. A signed residual is observed minus expected in electrical kWh. Each building's validation median and four scaled MADs define a band with a 1 kWh minimum distance. Bounds are capped at zero where needed to enforce positive and negative signs. A strict exceedance on at least three consecutive nominal hours forms a qualifying episode. Missing targets, missing predictions, a gap of more than one nominal hour, neutral residuals and opposite signs break episodes. No episode spans evaluation folds.

Potential excess energy is the sum of the positive residuals within qualifying positive episodes. Negative episodes are reported separately and never contribute to excess. All valid scored meter-only observations form the denominator, including nominal DST labels. The absence of fault labels prevents precision, recall or fault classification claims. Schedules, source timing and large measurement excursions can affect residuals.

Run `python -B scripts/detect_batch03_anomalies.py calibrate` to test the episode logic, replay deterministic validation and create the immutable local policy snapshot. Run `python -B scripts/detect_batch03_anomalies.py holdout` once after the freeze. The script verifies the frozen policy, code hashes, model, validation metrics, raw file integrity and locked cohort. Detailed scores and the episode ledger are ignored local artifacts.

## Calibrated and frozen results

The 2016 validation ledger contains 44,086 evaluable hours, with 332 positive hours in 25 episodes and 1,840 negative hours in 173 episodes. Positive episode residuals totaled 45,693 kWh, rounded. These calibration-set counts are descriptive and are not independent test estimates.

The single frozen 2017 meter-only evaluation covered 175,027 of 175,200 nominal hours. It yielded 7,761 positive flagged hours in 386 episodes and 7,867 negative hours in 380 episodes. Combined flagged hours were 15,628 (8.93% of evaluable hours). Positive episode residuals sum to 435,252 kWh of potential excess electricity, rounded. The residual distribution had median 1.14 kWh, 5th and 95th percentiles -87.20 and 60.38 kWh, and 1st and 99th percentiles -467.80 and 141.52 kWh. Large errors and a large flagged population limit triage specificity. Treat each episode as a candidate for investigation within an unverified nominal time framework.

Synthetic tests passed for missing-hour breaks, exact thresholds, three-hour duration, sign separation and excess accounting. The validation metrics reproduced exactly before freezing. The 2017 run verified code, input, source and cohort fingerprints and reconciled coverage and episode excess. The audit record and building-level episodes remain in ignored `artifacts/batch03/`.
