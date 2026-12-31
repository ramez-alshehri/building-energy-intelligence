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

The owner authorized these status changes following external review. Nominal alignment is approved for research use. Physical alignment remains unverified, the floor-area definition is provisional and redistribution rights remain unresolved. Batch 03 requires separate authorization, explicit feature and target completeness rules and training-only preprocessing.

Record future changes with evidence, alternatives, rationale and owner approval. Do not silently change scope or test protocol.
