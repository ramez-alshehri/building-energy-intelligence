# P07 Expected Electricity Models

The preregistered design, folds, availability assumptions, completeness rules, scoring and anomaly calibration are in MODELING_PROTOCOL.md. Run `python -B scripts/model_batch03.py` before the freeze. The standard-library implementation uses no random steps, feature fitting outside training, hyperparameter search, or dependencies. Building-specific calendar ridge models use fixed regularization. The weather variant adds observed temperature and fixed degree terms and is retrospective under nominal time matching.

Training used 131,274 valid electricity rows out of 131,520 nominal building-hours. The weather training population was 131,114. The validation meter population was 44,086 out of 44,160. Weather and common validation used 44,026 rows. The seasonal reference had a usable strictly prior 168-hour reading on 40,652 native validation rows and used the historical fallback otherwise.

| Model on common validation | MAE kWh | RMSE kWh | WAPE | MAE improvement vs historical |
|---|---:|---:|---:|---:|
| Building hour-of-week | 42.18 | 485.77 | 14.41% | reference |
| Seasonal naive with fallback | 44.72 | 671.32 | 15.28% | -6.00% |
| Meter ridge | 41.00 | 486.93 | 14.01% | 2.82% |
| Nominal weather ridge | 41.32 | 487.06 | 14.12% | 2.06% |

Meter ridge and weather ridge won within their respective paths by common-population MAE. Meter ridge was better on validation MAE and WAPE on the common population. Both ridges had slightly worse RMSE than the historical reference, indicating a tradeoff when large errors receive more weight. Meter ridge native validation scored 41.00 kWh MAE, 486.64 kWh RMSE and 14.01% WAPE. The meter-only path is used for anomaly screening as preregistered. Per-building metrics and fitted parameters are ignored local artifacts.

Synthetic tests passed for strictly past-only lags and valid zero lags, invalid targets, zero-denominator WAPE and a ridge fixture. The script validated chronology, identity, input hashes and equal common comparison counts. Model choice was recorded before 2017 evaluation.

## Frozen 2017 evaluation

One holdout evaluation followed the complete model and anomaly policy freeze. The freeze SHA-256 was `7ee37b96e8f8030363a7de93a51efdb04394f482b6d9b7dea7e708058fd349ad`. The frozen winners were retained after evaluation.

| Model on 174,207 common observations | MAE kWh | RMSE kWh | WAPE | MAE improvement vs historical | MAE improvement vs seasonal |
|---|---:|---:|---:|---:|---:|
| Building hour-of-week | 42.86 | 685.37 | 15.02% | reference | -40.42% |
| Seasonal naive with fallback | 30.52 | 966.42 | 10.70% | 28.79% | reference |
| Meter ridge | 43.88 | 685.93 | 15.38% | -2.39% | -43.77% |
| Nominal weather ridge | 43.96 | 686.00 | 15.41% | -2.56% | -44.02% |

Meter ridge native metrics were 43.90 kWh MAE, 684.36 kWh RMSE and 15.39% WAPE over 175,027 of 175,200 nominal rows (99.90%). The weather pathway covered 174,207 (99.43%). A real prior-week observation was available for 171,494 valid native rows. Weather ridge did not improve over meter ridge on any of the three common metrics. The seasonal reference had markedly lower MAE and WAPE, with larger RMSE. Neither ridge established a holdout error improvement over the historical reference. This result limits predictive claims and does not change the locked model selection.

Building-level MAE ranged from 4.74 to 333.61 kWh for meter ridge and 5.09 to 334.49 kWh for weather ridge on the common population. Corresponding WAPE ranges were 6.16–33.21% and 6.23–32.94%. Full per-building metrics are in the local ignored evaluation receipt. The wide ranges and large RMSE indicate uneven reliability. The frozen evaluation was not used to optimize features or thresholds.
