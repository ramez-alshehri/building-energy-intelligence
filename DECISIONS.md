# Decision log

| ID | Decision | Rationale | Status |
|---|---|---|---|
| D01 | Independent building energy portfolio project | Focus on HVAC/smart-building business relevance without proprietary data | Adopted |
| D02 | BDG2 as candidate data source | Real historical meter and weather data; verify source and license before acquisition | Proposed |
| D03 | Target 10–20 comparable buildings | Keep workload manageable; actual selection depends on coverage/quality | Proposed |
| D04 | Python + SQL + Power BI; PostgreSQL preferred | Demonstrate analytics and BI skills; confirm local compatibility | Proposed |
| D05 | Simple models and chronological evaluation | Strong baselines and interpretable results before complexity | Adopted |
| D06 | Public code repository; exclude datasets and secrets by default | Portfolio visibility with controlled publication | Adopted |
| D07 | Retrospective deviation screening, not fault diagnosis | No confirmed fault labels or causal savings evidence | Adopted |
| D08 | Keep electrical and thermal energy separate | Meter quantities are physically different | Adopted |
| D09 | Hold the 2016 cohort proposal for meter reliability review | Three proposed buildings have electricity zero runs longer than 720 nominal hours. The initial ranking was held at that checkpoint. | Historical hold, superseded by D10 |
| D10 | Maximum 720 consecutive nominal electricity zero hours for 2016 cohort eligibility | Electricity screening rule. The revised Bull / Education cohort was verified under the owner's condition and locked. See COHORT_SELECTION.md. | Approved — Research Scope (P03-C) |
| D11 | Keep native weather separate during the initial physical alignment investigation | Offset-free labels do not establish DST handling or interval boundaries. Native weather remains available. | Historical gate, superseded for nominal research by D13 |
| D12 | Treat Bull site and hour equality as nominal alignment | Primary sources confirm a local label convention. Physical DST mapping and interval boundaries remain unresolved. D13 authorizes a nominal research join within this limitation. | Evidence in force under D13 |
| D13 | Use the documented Bull nominal weather join for research and portfolio analysis | Owner authorized exact site/label matching. Preserve complete meter-only rows and exclude potential DST labels from the weather pathway. Physical alignment remains unresolved. | Approved — Research Scope (P04) |
| D14 | Use local SQLite for the Batch 02 SQL implementation | PostgreSQL commands are unavailable. Python standard-library SQLite supplies strict types, keys and reproducible analytical views without installation. | Approved — Research Scope (P05) |
| D15 | Fit and select separate meter and nominal weather paths under a frozen research protocol | 2016 training and common validation only. Both ridge candidates won within their pathways by validation MAE. Holdout comparisons do not revise the policy. | Approved — Research Scope (P07) |
| D16 | Screen signed residual episodes with 2016 validation thresholds | Use the meter-only model, per-building median and MAD bounds and a minimum of three consecutive nominal hours. Keep the potential excess quantity separate from causal claims. | Approved — Research Scope (P08) |

The owner authorized these status changes following external review. Nominal alignment is approved for research use. Physical alignment remains unverified, the floor-area definition is provisional and redistribution rights remain unresolved. Batch 03 requires separate authorization, explicit feature and target completeness rules and training-only preprocessing.

| D17 | Record external acceptance of Batch 03 | Owner authorized recording P06, P07 and P08 after external technical and diagnostic review. Frozen models, evaluations, thresholds and diagnostic findings are preserved. | Approved — Research Scope |

On the final holdout, neither ridge improved MAE or WAPE over either reference baseline. Both had lower RMSE than the seasonal reference and higher RMSE than the historical reference. Extreme observed readings dominate squared errors. Anomaly signals are research-level investigation candidates, and potential excess energy is not confirmed waste. Physical timestamp alignment remains unverified, the floor-area definition remains provisional, and redistribution rights remain unresolved.

D18. Use three common positive flat USD tariffs as hypothetical P09 scenarios and rank episodes by approved ties. P10 uses a private local star export and Desktop authoring checkpoint.

D19. Author P10 as native PBIR pages in the private local project. Use the approved palette and measure bindings. Disable report data export. Keep the single-building February 2016 temperature scatter independent of other visual interactions. Use the two disconnected evidence partition slicers to select frozen common-population scores. The page implementation remains pending Desktop validation and review.

D20. Refine P10 presentation on the owner-tested native report using the approved palette. Keep the existing analytical and interaction definitions. The residual chart retains extreme observations and uses visual formatting to manage density. Use display formatting for table numbers and episode sign. Desktop visual review is pending.

D21. Use the owner-reviewed Desktop snapshot as the P10 final polish baseline. Preserve the manually sized model views and the tested analytical behavior. Remove model evidence totals through the native display switch and retain full episode keys in the analytical bindings. Final visual review and approval remain pending.

D22. Record the owner's acceptance of P09 and P10 as Approved — Research Scope. The owner confirmed that the final Desktop Refresh completed without errors and accepted the reviewed KPI displays, visuals and interactions, including minor Executive Overview truncation. This closes the review gates in D19–D21. The manual test evidence is recorded in VALIDATION.md. The report remains private and the research limitations remain in force. Batch 05 requires separate authorization.

Record future changes with evidence, alternatives, rationale and owner approval. Do not silently change scope or test protocol.
