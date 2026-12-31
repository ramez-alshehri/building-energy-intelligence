# P09 Business Analysis

Run `python -B scripts/build_batch04.py` from the repository root. It reads the approved SQLite database and frozen diagnostic CSVs, checks their recorded digests and reconciles business results without refitting or rescoring. The locked cohort contains 20 Bull / Education buildings. All detailed tables and calculation receipts remain local under ignored `data/processed/batch04/`.

## Observed energy

| Approved KPI | 2016 | 2017 |
|---|---:|---:|
| Total observed electricity (kWh electrical) | 51,112,658.34 | 49,921,802.54 |
| Observed electricity EUI (kWh per reported m²) | 159.24 | 155.53 |
| Complete coincident nominal peak (kW electrical hourly average) | 28,765.40 | 226,913.00 |
| Chilled-water consumption (kWh thermal) | 381,813,442.417 | 362,743,988.810 |
| Complete electricity site-hours for peak | 8,752 | 8,722 |
| Electricity observed / nominal building-hours | 175,360 / 175,680 | 175,027 / 175,200 |
| Cooling observed / nominal building-hours | 175,504 / 175,680 | 174,850 / 175,200 |

Sum observed finite readings by stream, including observed zeros. Neither missing stream is filled. EUI uses 320,973.4 reported m² with each selected building counted once and no extrapolation for missing readings. The area definition remains provisional. Peak takes the largest sum across coincident nominal hours with valid electrical readings for every selected building. It does not mix streams or combine independent maxima. The 2017 peak incorporates extreme published readings and merits a meter/interval review before operational interpretation. Annual electricity and thermal amounts are separately observed totals; changing coverage and source conditions preclude attributing the difference to improvements.

## Expected electricity and investigation

| Approved KPI | 2016 validation | 2017 holdout |
|---|---:|---:|
| Frozen expected electricity over evaluable rows (kWh) | 12,990,547.10 | 51,088,224.74 |
| Potential excess electricity (kWh) | 45,692.95 | 435,252.16 |
| Anomaly rate, flagged / evaluable building-hours | 4.93% (2,172 / 44,086) | 8.93% (15,628 / 175,027) |
| Hypothetical excess cost at USD 0.12/kWh | USD 5,483.15 | USD 52,230.26 |
| First-ranked episode, hours / potential excess kWh | 22 / 10,057.61 | 569 / 24,061.09 |

Expected energy sums frozen meter-ridge predictions paired to valid observed targets. No training-period expected KPI is available. Potential excess sums positive residuals only inside qualifying positive episodes. Anomaly rate includes both signs and uses valid paired building-hours in the same selected scope. Positive and negative episodes remain separate and identifiers are local. Validation and the final holdout are reported independently. The seasonal reference outperformed both ridges on holdout MAE and WAPE. Large observed errors, unverified physical time and the heuristic thresholds limit operational interpretation.

Investigation priority orders episodes by descending hypothetical excess cost, descending duration, ascending stable building ID, then ascending episode start. The frozen analytical export ranks within partition. Under a common positive flat rate, multiplying each episode excess by the same constant preserves both order and equalities. Stable ties therefore persist across scenarios. Building-level concentration is a separate view, not the episode priority definition. The leading building accounts for 85.65% of validation potential excess and 55.70% of holdout excess. The three leading holdout buildings account for 92.76%. Allocate initial record and schedule review to the concentrated candidates, then verify actual conditions before acting. Label the extreme peak separately for quality review. Negative episodes enter the investigation queue and contribute zero potential excess.

| Illustrative flat tariff, USD/kWh | 2016 validation | 2017 holdout |
|---|---:|---:|
| Low 0.08 | USD 3,655.44 | USD 34,820.17 |
| Reference 0.12 | USD 5,483.15 | USD 52,230.26 |
| High 0.18 | USD 8,224.73 | USD 78,345.39 |

These are hypothetical USA-context assumptions in USD, excluding taxes, demand charges and operational response. Edit `powerbi/tariff_scenarios.csv` and rerun for other positive common flat rates. Keep the reference scenario name available for the report default. Hypothetical excess cost is an illustrative exposure measure. The frozen flags are research-level candidates for investigation. They establish neither equipment faults nor confirmed waste, causal effects or actual savings.

## Validation

CSV-derived observed totals, coverage, EUI and complete portfolio peak matched the independent approved SQLite KPI views for both years. Paired target values matched SQLite and frozen predictions. Frozen episode membership, hourly residuals, counts and excess reconciled to both official anomaly receipts. Independent read-only verification checked eight output hashes, the 350,880-row observation grain and dimension keys, 964 unique episodes, paired KPIs and four selected-year, building and hour filter cases against SQLite. Synthetic complete-hour, valid-zero, omitted high incomplete-hour and deterministic rank checks passed.
