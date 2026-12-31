# Batch 03 Technical Review

## External acceptance and prior recommendation

**External disposition: Approved — Research Scope for P06, P07 and P08.** The owner authorized recording this after external technical and diagnostic review. The original technical recommendation was CONDITIONAL PASS. The audit found no material model-selection, timing, metric aggregation or episode-ledger error in the evidence available. On the final holdout, neither ridge improved MAE or WAPE over either reference baseline. Both had lower RMSE than the seasonal reference and higher RMSE than the historical reference. Extreme observed readings dominate squared errors. Anomaly signals are research-level investigation candidates, and potential excess energy is not confirmed waste. Physical timestamp alignment remains unverified, the floor-area definition remains provisional, and redistribution rights remain unresolved. The initial review did not re-score 2017. The owner later authorized the frozen diagnostic reconstruction documented below, without fitting, reselection or threshold changes. Batch 04 remains outside scope.

## P06 source units and EDA

A read-only SQLite query independently matched the 2016 observed electricity total of 51,112,658.34 kWh and chilled-water total of 381,813,442.417 thermal kWh. The denominator is 175,680 nominal building-hours for each stream. Electricity includes 175,360 observed readings, 4,254 observed zeros and 320 missing; cooling includes 175,504 observed readings, 6,473 zeros and 176 missing. Means use nonmissing observations. No missing hours were filled or grossed up. The observed electricity EUI is 159.24 kWh per reported square metre on 320,973.4 square metres counted once per building. Floor-area measurement boundaries remain unverified. Independent grouping of complete 20-building nominal hours reproduced a peak of 28,765.4 kW over 8,752 qualifying hours.

The local DATA_SOURCES.md and DATA_DICTIONARY.md describe the published meter series after source normalization and state separate electrical and thermal kWh conventions. The prior primary-source review recorded Bull's original chilled-water representation as Tons-sum in the BDG2 paper's Table 4, which describes original site inputs. The paper's Meter data section describes published hourly energy sums in kWh. Both descriptions can be applicable at different stages. The pinned raw chilled-water and electricity payloads matched their expected hashes. The project does not apply another conversion.

The cooling total is large and concentrated. The highest individual hourly published cooling value is 1,054,927.9812 thermal kWh. The 16 observations at or above 100,000 thermal kWh sum to 4,476,526.80 thermal kWh, about 1.17% of the annual total. The largest building accounts for 29.29% and the three largest for 49.31%. The large annual total is therefore not explained by those 16 observations alone. Source meter boundaries, engineering plausibility and the Bull-specific upstream conversion are unverified. Preserve values and units as published, and qualify absolute cooling claims.

Independently recomputed all 40 building-level Pearson coefficients from approved SQLite. Electricity had 175,140 usable pairs and r ranged from -0.0364 to 0.3449; chilled water had 175,284 pairs and r ranged from 0.3488 to 0.8163. Counts and coefficients matched the local EDA receipt. Each pair required a finite energy observation and temperature, with time-eligible nominal matching. These are descriptive associations and physical alignment remains unverified.

## P07 model and metric audit

Training is January–September 2016, validation October–December 2016 and holdout January–December 2017. Nominal populations are 131,520, 44,160 and 175,200 building-hours. Valid electricity populations are 131,274, 44,086 and 175,027. There are 44,026 common validation observations and 174,207 common holdout observations. The code gates coefficient fits and historical mean construction on train. Calendar and temperature transformations are fixed. Electricity targets are finite nonnegative observations. Zero remains valid. Common weather comparisons require a finite observed temperature and eligible nominal weather key. This is retrospectively available weather, without advance availability or physical alignment claims.

The seasonal reference uses the exact same building and fold 168 nominal hours earlier. Its code reads the lag before storing the current target. An independent SQLite lookup found 40,652 usable lags in validation and 171,494 in holdout. Remaining scored observations used the train-only building hour-of-week mean, with a train-only building-wide fallback if a bucket has no data. Lag use assumes the prior observation would have been available in the research scenario.

| Model on 44,026 common 2016 validation rows | MAE kWh | RMSE kWh | WAPE |
|---|---:|---:|---:|
| Building hour-of-week mean | 42.1845 | 485.7734 | 14.4140% |
| Seasonal naive with historical fallback | 44.7155 | 671.3170 | 15.2788% |
| Meter ridge | 40.9963 | 486.9333 | 14.0080% |
| Nominal weather ridge | 41.3159 | 487.0625 | 14.1172% |

On the 44,086 native meter validation rows, the historical, seasonal and meter ridge MAEs were 42.1984, 44.7098 and 41.0008 kWh. The weather ridge native and common populations are identical. The predefined lowest common-validation MAE selected meter ridge in its path and weather ridge in its path. No holdout results were used for model selection. The holdout receipt references the unchanged frozen policy SHA-256. Its local timestamp is later than the freeze file, and inspection confirms that the evaluation entry point requires the pre-existing freeze and matching inputs.

For both validation and holdout common populations, recombining building-level metrics recovered all portfolio MAEs and RMSEs. Independently calculated SQLite absolute-actual sums and building counts recovered WAPE denominators and sample sizes. WAPE is undefined for a zero denominator, as confirmed by the fixture. Metric code review and the available independent checks revealed no arithmetic error. Row-level prediction accuracy cannot be rechecked from aggregate receipts alone.

## Holdout error concentration at the initial audit

The retained native meter-ridge residual distribution in kWh is shown below. Its largest absolute error is 219,631.09 kWh and is positive.

| Quantile | Minimum | 1st | 5th | Median | 95th | 99th | Maximum |
|---|---:|---:|---:|---:|---:|---:|---:|
| Observed minus expected | -1,629.49 | -467.80 | -87.20 | 1.14 | 60.38 | 141.52 | 219,631.09 |

The largest error alone accounts for 58.85% of native meter-ridge squared error, so the largest 1% account for at least that share. The largest observed holdout electricity value was 221,228 kWh. Summing absolute coefficients for bounded non-intercept features establishes a conservative upper bound of 1,931.85 kWh on any meter-ridge prediction. Given nonnegative predictions, the largest positive residual necessarily involves an extreme observed value. This check does not establish a cause for the measurement.

On common holdout rows, one building accounts for 98.97% of historical, 99.23% of seasonal, 98.99% of meter-ridge and 98.99% of weather-ridge squared error. The top three buildings account for 99.53%, 99.67%, 99.54% and 99.53%, respectively. These are building-level shares from saved RMSEs and counts. Exact top-1%-of-rows shares and maximum absolute errors for the other models cannot be recovered because the completed execution retained aggregate metrics and the anomaly ledger, with no per-hour prediction or residual ledger. No new holdout predictions were generated for this audit.

## P08 evidence at the initial audit

The calibration path reads 2016 validation only, applies median plus or minus 4 times 1.4826 times MAD with a minimum 1 kWh radius and constrains each signed bound to the appropriate side of zero. All 20 saved threshold records matched this center/radius structure and their validation denominators matched SQLite. The zero-MAD fixture uses a 1 kWh radius. Independent recalculation of empirical medians and MADs from the original hourly residuals remains unverified because the hourly calibration residuals were not retained.

Code inspection and existing fixtures confirm strict exceedance, three or more consecutive nominal hours, splitting at a missing hour or sign change, and independent per-building grouping. Independently joined each saved holdout episode window to SQLite to confirm valid targets for every hour, chronological nonoverlap within building, duration and fold. Summed positive ledger entries with Python fsum and reconciled native eligible hours and building totals.

| Reconciled 2017 evidence | Result |
|---|---:|
| Evaluable building-hours | 175,027 |
| Positive and negative episodes | 386 and 380 |
| Positive and negative flagged hours | 7,761 and 7,867 |
| Positive episode excess | 435,252.159 kWh |
| Combined flagged-hour rate | 8.93% |

This follows the approved KPI definitions for evaluable-hour denominator and positive qualifying residuals. Negative episodes contribute zero to excess. The audit independently reconciles the ledger and denominators. It cannot prove that every residual originally crossed its limit in the absence of hourly predictions. Both ridges lost to the seasonal reference in MAE and WAPE during holdout. Weak and uneven expected-consumption performance can flag ordinary variation, rare readings and changes in baseline demand. Treat episodes as triage signals and excess as potential electricity only. Fault detection accuracy, confirmed waste and actual savings remain unverified.

## Integrity, publication and severity

Syntax checks and existing model and episode synthetic tests passed. Read-only checks verified raw hashes, approved Batch 02 input and SQLite receipts, locked cohort, frozen script and protocol hashes, serialized coefficients, validation receipt and freeze digest referenced by holdout. The local environment reports Python 3.13.3 and SQLite 3.49.1. The code uses the standard library. The frozen manifest records code and input fingerprints. Historical runtime versions and EDA or holdout output content digests were not included as separately sealed historical evidence.

- **Critical and High:** None established in the reviewed implementation or available outputs.
- **Medium, resolved by final verification:** The original execution did not retain per-hour predictions and residuals. Exact row-level concentration, other model maxima and independent empirical threshold reproduction cannot be certified from retained artifacts. If needed for downstream use, obtain explicit authorization for one read-only reconstruction from the exact frozen policy and retain a hashed local ledger. The holdout must remain sealed against model changes.
- **Medium:** Published thermal magnitudes, floor-area semantics and physical-time alignment need source evidence for engineering or operational claims. The large aggregate holdout errors limit anomaly interpretation.
- **Low:** Record runtime versions and hash evaluation outputs and any future detailed ledger during execution. No current source or model changes are required by this review.

Git checks found no tracked or staged restricted paths. A scan for locked building ID tokens and common credential patterns in pending files found no matches. Git ignores all local Batch 03 outputs. Documentation changes record findings without publishing detailed IDs. No staging, commits or pushes were performed.

## Final frozen diagnostic verification

The owner authorized one diagnostic reconstruction from the existing frozen models. Run `python -B scripts/verify_batch03_diagnostics.py` only when the dedicated output directory does not exist. The command verifies the raw sources, analytical receipts, model and protocol digests, frozen preprocessing and anomaly code, and the locked cohort before predicting. The freeze SHA-256 remains `7ee37b96e8f8030363a7de93a51efdb04394f482b6d9b7dea7e708058fd349ad`. It does not fit models, select features or alter official outputs.

Independent sums reproduced MAE, RMSE and WAPE for native and common populations and for building-level common scores. Counts, partition membership and episode boundaries matched exactly. Numerical comparisons used relative tolerance 1e-10 and absolute tolerance 1e-8. Validation had 44,086 meter and 44,026 common observations. Holdout had 175,027 meter and 174,207 common observations. The lag was available for 40,652 and 171,494 observations respectively. Model rankings and weak holdout findings remain unchanged.

| Native model | Validation max absolute kWh | Validation top 1% squared error | Holdout max absolute kWh | Holdout top 1% squared error | Holdout leading building |
|---|---:|---:|---:|---:|---:|
| Hour-of-week mean | 78,468.54 | 98.87% | 219,560.00 | 99.16% | 98.97% |
| Seasonal naive | 78,389.00 | 99.31% | 221,228.00 | 99.86% | 99.23% |
| Meter ridge | 78,410.15 | 99.17% | 219,631.09 | 99.06% | 98.99% |
| Nominal weather ridge | 78,387.98 | 99.10% | 219,628.13 | 99.05% | 98.99% |

The largest 1% uses the ceiling of 1% of evaluated rows sorted by absolute error. In the holdout meter ridge the residual 1st, 50th and 99th percentiles were -467.80, 1.14 and 141.52 kWh. Full quantiles and building concentration by evaluation population are recorded locally. All four largest holdout positive errors involved an extreme observed reading and much smaller predictions. Detailed observed versus predicted values remain local. All 29 unique targeted extreme keys matched the original pinned electricity file. Source consistency provides no evidence to invalidate those readings.

Independent validation medians and MADs reproduced all 20 frozen centers, distances, bounds and counts. The zero-MAD fixture passed with the 1 kWh floor. A separate grouping method passed gap, sign and building separation tests, then reproduced every official episode window, sign, duration and excess. Validation reproduced 25 positive and 173 negative episodes, 332 and 1,840 flagged hours, and 45,692.952 kWh potential excess. Holdout reproduced 386 and 380 episodes, 7,761 and 7,867 flagged hours, and 435,252.159 kWh potential excess. The largest meter-ridge residual was outside qualifying episodes and contributes zero to official excess. The top 78 qualifying positive hours contribute 10.14% of excess. The largest building contributes 55.70%, and the three largest contribute 92.76%.

All files below are local in ignored `artifacts/batch03/diagnostic_verification/`. Blank predicted and error fields identify rows the original eligibility rules did not score.

| File | Grain and schema |
|---|---|
| predictions_validation.csv and predictions_holdout.csv | Partition, building, nominal hour and model key. Observed and predicted kWh, residual, absolute error, squared kWh error, native/common eligibility and reason. 176,640 and 700,800 rows respectively. |
| episodes.csv | Partition, building and episode start key. Inclusive end, sign, duration and potential excess kWh. |
| flagged_hours.csv | Partition, building and nominal hour key. Episode start for linkage, sign, residual and positive episode excess. |
| extreme_source_readings.csv | Building and nominal hour key. Original raw field and matched observed kWh. |
| diagnostics.json and manifest.json | Metrics, quantiles, thresholds, local building breakdowns, file sizes and SHA-256 fingerprints. |

Post-write checks matched all diagnostic hashes and prediction row counts, and verified Git exclusion. The missing-ledger concern from the initial audit is resolved for this run. The diagnostic checkpoint retained the prior CONDITIONAL PASS recommendation before external approval. Weak and concentrated holdout performance, unverified physical alignment and floor-area semantics, and unresolved redistribution rights remain in force. Batch 04 was not started.

## Proposed staging plan

After separate staging authorization, use the following exact list for all pending Batch 03 changes since 0c62646.

```powershell
git add -- EDA_REPORT.md MODELING_PROTOCOL.md MODEL_REPORT.md ANOMALY_DETECTION.md BATCH03_TECHNICAL_REVIEW.md
git add -- scripts/analyze_batch03.py scripts/model_batch03.py scripts/detect_batch03_anomalies.py scripts/verify_batch03_diagnostics.py
git add -- DECISIONS.md HANDOFF.md PROGRESS.md VALIDATION.md
git diff --cached --check
```

Suggested commit message is `Complete and audit Batch 03 research analytics`. This staging plan remains a proposal pending separate Git authorization. Batch 04 has not started.
