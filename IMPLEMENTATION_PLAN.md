# Implementation plan

Each task is separately assigned. Do not advance without review and owner approval.

| ID | Task | Deliverable / acceptance gate |
|---|---|---|
| P00-A | Repository governance | Scope, plan, validation, progress, decisions, agent rules and ignore policy committed |
| P00-B | Local environment check | Verify Git, Python and Power BI availability, clean clone; report versions and blockers; no installation by default |
| P01 | Business understanding | Metric definitions, stakeholder questions, scope and assumptions approved |
| P02 | Source acquisition | Verify official source, license, attribution and file inventory; approve bounded download; record URLs, version, checksums and provenance |
| P03 | Data understanding | Profile schema, units, time basis, coverage, missingness, duplicates, meter quality; shortlist cohort without inspecting test performance |
| P04 | Data preparation | Reproducible cleaning/joins, cohort and chronological split; QA report and data dictionary; no leakage |
| P05 | SQL | Schema with declared grain/keys, ingestion and analytical queries; reconcile with Python aggregates |
| P06 | EDA | Consumption, intensity, seasonality, peak periods, weather and separate thermal cooling analysis; document confounders |
| P07 | Modeling | Historical same-hour/day baseline, linear regression, random forest candidate; train/validation/test chronological; MAE, RMSE, WAPE with denominators and per-building results |
| P08 | Deviations | Validation-derived thresholds, sustained deviation episodes, alert volume; no fault-accuracy claims without labels |
| P09 | Business analysis | Scenario tariffs, potential excess electricity and priority rules; no guaranteed savings |
| P10 | Power BI | Model, DAX, interactive overview/energy/deviations/cost pages; reconcile filters and totals; verify actual PBIX locally |
| P11 | QA | Re-run pipeline, inspect tests, leakage, privacy, provenance, claims and dashboard usability |
| P12 | Release | Approved code, license decisions, README, reproducibility instructions, charts and executive report |
| P13 | Interview preparation | Explain problem, decisions, SQL, model limitations and business recommendations |

## Proposed modeling protocol
Use 2016 for initial training and 2017 for later validation/test, with exact contiguous cutoffs decided after time coverage audit and before fitting. Compare the same held-out rows; no random time-series split. Historical baselines must use only earlier available observations. Use observed contemporaneous weather for retrospective conditional estimation and label it as such. Treat next-day forecasting as optional and separate.

## Definition of done
Deliverable exists; actual checks recorded; limitations explicit; reviewer accepts; owner approves commit/release. If a tool cannot produce a native artifact, disclose rather than substitute a mockup as completed.
