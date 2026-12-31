# Building Energy Intelligence | Power BI Desktop handoff

## Historical manual-authoring checkpoint

Power BI Desktop is installed locally at version 2.154.1260.0 (26.05). The installed directory contains Desktop and its Analysis Services engine. No installed pbi-tools, Tabular Editor or supported report-authoring CLI was found. A native editable project requires the Desktop user interface in this environment. No native PBIX or PBIP was created, opened or rendered. Power Query and DAX definitions and checks below are prepared for Desktop execution. Local CSV, model grain, SQL/Python reconciliation and definition-file structural checks passed. Desktop M execution, DAX execution, filter behavior, refresh, render and PBIP content inspection are pending.

## Historical local semantic-model checkpoint

The local Power BI Desktop session was verified before mutation. It had zero tables, measures and relationships and an existing Batch04Folder parameter pointing to the eight verified local CSVs. The parameter was preserved. The local MCP created the shared Batch04Tables M expression and eight Import tables, applied types, disabled implicit column aggregation, set formats and key visibility, sorted month, weekday and hour labels, and marked Calendar as a date table. Six active one-to-many dimension-to-fact relationships were verified as single direction. Tariff, ModelMetrics and ModelErrorTail remain disconnected.

Full local XMLA refresh loaded Building 20, Calendar 731, Hour 24, ObservationHour 350,880, Episode 964, Tariff 3, ModelMetrics 16 and ModelErrorTail 16 rows. The model was recalculated after relationships were created. All 26 documented measures are present and report no semantic errors. The source DAX Investigation Priority was corrected for a dangling RETURN and the reserved variable name, with ordering unchanged.

Desktop DAX returned both years and all three observation folds. It matched 31 SQL/Python receipt fields and four independent SQLite building/year/hour filter cases. It reproduced the 2017 peak of 226,913 kW over 8,722 complete hours and validated the three tariff amounts. All 198 validation and 766 holdout episode ranks matched the frozen ranking and were invariant under tested positive rates. Training expected consumption, excess, cost and anomaly rate are blank. No report pages were authored.

The verified model is loaded in an unsaved Desktop session. Before report authoring, await owner review, turn off the remaining per-file Auto date/time setting in Desktop Options, and use **Save As** to a new PBIP or PBIX under ignored `artifacts/batch04/`. Keep the model open until it is saved. Do not overwrite an existing report or publish. Native save, reopen and visuals have not been verified. P09 and P10 are not approved.

## Historical native report authoring checkpoint

The saved local P10 project now contains five native PBIR pages and the approved embedded theme. Static validation passed for 103 PBIR definition documents, 95 visuals (48 data-bound), 11 configured filter expressions and all navigation targets. All 15 semantic-model files in the pre-authoring hash manifest remain byte-identical. Desktop reopening, rendering and live report interactions remain pending. P09 and P10 remain pending review.

Open `artifacts/batch04/Building Energy Intelligence.pbip` for the Desktop review. The blank original report and native project definitions are backed up in `artifacts/batch04/backups/pre-pbir-20261231-143556/project.zip`. The native report now embeds `powerbi/theme.json`. The model comparison and error-tail visuals have separate holdout-by-default selectors. The Energy Performance scatter uses one fixed building and 1–7 February 2016 and is isolated from page slicers. Use the validation checklist below on the authored project. The following manual build instructions are retained for reference.

## Historical visual refinement checkpoint

The owner confirmed that the prior report functionality, slicers, model metrics and chart interactions worked in Desktop. The refined native report is saved locally and awaits manual visual review in Fit to page. P09 and P10 remain pending review.

The report uses a 1600 × 900 Fit to page canvas, two executive KPI rows with enlarged values, lightweight navigation, and table width budgets. Episode sign cells use restrained amber text for positive deviations. The residual chart retains its original nominal-hour query and filters and uses a thinner line and no markers. The methodology copy is laid out in wider text panels with shorter lines. The report keeps the saved slicer selections and opening page from the tested Desktop project.

The ignored pre-refinement backup is `artifacts/batch04/backups/pre-visual-refinement-20261231-150412/project.zip`. To reproduce the design from that backup with Desktop closed, use a fresh ignored candidate folder. The apply command expects the live report to match the supplied backup.

```powershell
python -B scripts/author_batch04_pbir.py 'artifacts/batch04/backups/pre-visual-refinement-20261231-150412' --refine-design --stage artifacts/batch04/pbir_refinement_candidate
python -B scripts/author_batch04_pbir.py 'artifacts/batch04/backups/pre-visual-refinement-20261231-150412' --refine-design --stage artifacts/batch04/pbir_refinement_candidate --apply
```

Inspect the updated PBIP in Desktop Fit to page. Check all KPI values with annual and two-year selections, navigation contrast, date axis density, the residual chart at broad and narrow scopes, long episode keys, and the methodology text panels. The refined layout was not rendered by the authoring script.

## Historical final visual polish checkpoint

The owner visually reviewed the saved five-page PBIP in Desktop and confirmed that its filters and analytical interactions work. The final polish is applied to that saved report and awaits a focused Desktop visual check. P09 and P10 remain pending approval.

The polish compacts the executive tables and investigation queue, widens building and episode columns, and clarifies the energy and temperature axes. It retains the six Desktop-saved model chart, evidence table and partition slicer rectangles. The expected KPI has 10.71 px clearance above the model charts. Both evidence tables use the native totals switch set to off. The methodology panels retain their findings and use smaller vertical insets.

Reproduce the final layout from the private Desktop snapshot. This mode overlays the saved report geometry. A new ignored candidate directory is required for each regeneration.

~~~powershell
python -B scripts/author_batch04_pbir.py 'artifacts/batch04/backups/pre-final-polish-20261231-152453' --final-polish --stage artifacts/batch04/pbir_final_polish_reproduction
~~~

Open the local PBIP in Desktop Fit to page. Confirm four visible model rows without totals in each evidence table, the expected-card gap, the nominal-hour and residual labels, both scatter units, full episode-key access, and the source panel without internal scrolling. Long episode IDs may still appear shortened in the executive table. The investigation table gives them more width and both retain the original field. The residual axis retains full source timestamp strings. Broad-scope scale compression remains part of the displayed evidence. The current polish was not visually tested in Desktop.

## Current owner review and acceptance

Batch 04 is Approved — Research Scope. The owner accepted P09 and P10 and explicitly confirmed that the final Power BI Desktop Refresh completed without errors. Overall progress is 11/14 approved stages (78.6%), counting P00 through P13 as stages. P11, P12 and P13 have not started.

The owner confirmed successful rendering on all five pages, accepted the final OpenBlue-inspired visual design, verified complete KPI values and tested navigation and slicers. All four models were visible in each evidence table. Full episode identifiers were readable on Anomaly Investigation. The owner accepted minor truncation on Executive Overview. Refresh and these visual tests were performed by the owner. See VALIDATION.md for the seven visually verified 2017 KPI values and the read-only inspection. The report remains in the ignored local project folder.

## Local inputs and semantic model

Run `python -B scripts/build_batch04.py` from the repository root. Use ignored `data/processed/batch04/` as the value of the Power Query parameter `Batch04Folder`. It contains restricted tables and a SHA-256 validation receipt. Never embed a personal absolute path in a publishable project.

| Table | Grain and key | Relationships |
|---|---|---|
| Building | One locked building, building_id | One to many to both facts |
| Calendar | One calendar date, date_key | One to many to ObservationHour.date_key and Episode.start_date_key |
| Hour | One nominal hour of day, hour_key | One to many to ObservationHour.hour_key and Episode.start_hour_key |
| ObservationHour | One building and nominal hour, building_id + nominal_timestamp | Many side, observed streams and hourly paired prediction and flag fields |
| Episode | One episode, partition + building_id + start_nominal | Many side, full episode properties and cost; same dimensions as ObservationHour |
| Tariff | One hypothetical scenario | Disconnected single-select slicer |
| ModelMetrics | One partition, population and model | Disconnected evidence table |
| ModelErrorTail | One partition, population and model | Disconnected evidence table |

Set every relationship single direction from the dimension to the fact. Create no fact-to-fact relationship. Disable auto date/time for this file and mark Calendar as a date table using its unique date field. Sort Calendar month and weekday labels by their number fields and Hour label by hour_key. Set ID, ordinal and hour key display columns to Do not summarize. Hourly energy facts carry coverage and preserve nulls. A matched weather temperature is supplied only for eligible nominal hours. Flags and expected electricity exist only for 2016 validation and 2017 holdout.

Use Building, Calendar and Hour filters on the analytical pages. Episode visuals use the start date/hour and report entire qualifying episode durations and costs. Hourly visuals sum only hours inside the selected window. A partial window may thus produce a different episode-start total from the hourly total. Keep those labels explicit. On the model page use separate evidence-table partition/population filters or page defaults for each visual and do not imply that building or short date filters recalculate frozen model scores.

## Manual authoring and refresh

1. Open Power BI Desktop and start a blank report. Choose **Transform data**. Create a required Text parameter `Batch04Folder` and set it locally to the verified output folder. Create a blank query `Batch04Tables` and paste `powerbi/Batch04Tables.pq` into Advanced Editor. Disable load for that record-valued query.
2. Create eight blank queries named exactly like the table names above. For each, use an expression such as `= Batch04Tables[ObservationHour]` with the corresponding record field. Enable load for all eight typed tables, apply changes and create the single-direction relationships above. The code treats empty CSV values as null and retains observed zeros. Time labels remain source text without offset conversion.
3. Add each definition in `powerbi/Measures.dax` as a separate model measure. Percent formats apply to Anomaly Rate, WAPE, Model Coverage and Top One Percent Squared Error Share. Use decimal kWh and kW and USD currency formats where indicated. Use Hypothetical in all tariff and cost labels. Add a single-select scenario slicer with Reference illustrative as the default. Use `powerbi/theme.json` via View and Browse for themes.
4. Create the five English report pages below, then save through Desktop. Prefer **Power BI Project (.pbip)** if available in the installed Save As choice. If required, enable the local PBIP preview option in Desktop and restart only with the project operator's consent. If PBIP is unavailable, save a genuine PBIX. Save only inside ignored `artifacts/batch04/`, so PBIP components, local caches and PBIX files with imported data stay private. Do not publish to the Power BI Service.
5. To refresh, rerun the Python exporter, verify its receipt, update Batch04Folder if relocated, then use Desktop Refresh. If the project is opened on a different machine, reset the local path. Before even proposing publication, inspect all PBIP contents for embedded/imported data, caches, absolute paths and credentials. Use clearly labeled synthetic demonstration data if a public report is separately authorized.

## Report layout

Use a 16:9 canvas and a consistent enterprise smart-building style inspired by OpenBlue. Keep the Building Energy Intelligence name and use original text and standard report controls, without Johnson Controls logos, proprietary assets or claims of affiliation, sponsorship or endorsement.

| Role | Color | Application across all five pages |
|---|---|---|
| Deep Corporate Blue | #003B70 | Current navigation tab, titles and key figures |
| Primary Blue | #0072CE | Observed electricity |
| Cooling Cyan | #00A9CE | Cooling thermal energy |
| Expected Energy Green | #00A878 | Expected electricity |
| Anomaly Amber | #D97706 | Anomalies and investigation signals |
| Background | #F3F6FA | Canvas |
| Card Surface | #FFFFFF | Cards, filters, charts and tables |
| Text | #24364B | Primary text |
| Borders | #DCE5EF | Panel outlines and gridlines |

Use Segoe UI throughout. Align cards and visual edges to a common grid, with generous whitespace and clear reading order. Keep navigation, titles, filter placement and scope footers consistent. Use flat fills, subtle borders and chart tooltips with coverage and units. Keep thermal and electrical scales separate.

Import `powerbi/theme.json` via **View > Browse for themes** when report authoring is authorized. The theme sets canvas, visual surfaces, typography and palette defaults. Explicitly bind the intended series colors on each visual because Power BI's default series order varies with the visual and filters. Use dark text labels and high-contrast legends, and combine color with line styles, markers or descriptive labels. Green, cyan and amber are visual encodings. Avoid using them alone for small text on light backgrounds. This specification supersedes the previous visual styling only.

| Page | Layout and defaults |
|---|---|
| Executive Overview | Cards across the top for observed electricity, EUI, complete coincident peak and thermal cooling. Second card row for potential excess, anomaly rate and hypothetical USD cost. Monthly electrical and thermal lines in separate panels. Sorted building excess table and a separately labeled episode priorities table below. Provide year, building and scenario slicers. Open at 2017 holdout. |
| Energy Performance | Building electricity and reported-area EUI bars at left. Monthly and hour-of-day lines with coverage tooltips at right. Show complete-hour peak and denominator. Use a separate thermal trend. Show a paired temperature/energy scatter on nominal labels restricted to one building and an intentionally short date range; hide blank temperature and blank energy. Explicitly label the observational and nominal basis. |
| Expected Consumption & Model Performance | Paired actual and expected monthly lines on shared valid hours, then residual versus nominal time. Add the frozen model comparison table on common population and a separate extreme-error concentration table, each defaulted to holdout but with a validation view. Show MAE, RMSE, WAPE and coverage. Disclosure states ridge did not improve MAE or WAPE over either reference on holdout. |
| Anomaly Investigation | Show positive and negative episode counts by start date and positive hourly excess by building. Use date, building and hypothetical tariff slicers. Episode table includes unique key, building, start/end, sign, duration, excess, episode cost and investigation priority. Sort by priority ascending. Clearly label start-date semantics and distinguish full episode costs from filtered hourly exposure. |
| Methodology & Data Quality | Cards for source revision and locked cohort, paired/electrical/cooling coverage by year, chronological folds, units, missing data, nominal hour and DST handling, provisional floor area and extreme-error concentration. Add a plain-language research-level interpretation and redistribution restriction. |

On the methodology page cite the BDG2 revision recorded in DATA_SOURCES.md and the frozen cohort and policy receipts in HANDOFF.md. Retain the distinction between potential excess, confirmed waste and actual savings. Add an explicit text banner that physical timestamp alignment is unverified.

## Desktop validation to execute

Run `powerbi/ValidationQueries.dax` in DAX Query View after adding measures. Compare both sets of query results to `data/processed/batch04/validation.json` and BUSINESS_ANALYSIS.md. Display-level tolerance is USD 0.01 for costs, 0.01 for displayed kWh, kW and EUI, and 0.01 percentage points for rates. Use exact counts and full-precision totals for underlying reconciliation. In particular, 2017 electricity is 49,921,802.54 kWh, complete coincident peak 226,913.00 kW over 8,722 hours, expected electricity 51,088,224.74 kWh, evaluable hours 175,027 and flagged hours 15,628. The annual 2016 expected and anomaly measures apply only to the validation portion of the year.

- Test one building, two buildings, a selected nominal hour and a date crossing month end. Compare electricity and peak with a SQLite grouping of the identical subset. Exclude a high incomplete hour and keep a valid zero. Confirm the complete-hour count responds to the selected building set.
- Confirm no-pair filters leave anomaly rate and expected electricity blank as appropriate. Distinguish missing observed values from observed zero. Confirm thermal energy never enters electricity intensity, peak or cost.
- Confirm positive and negative episode counts with matching start-date filters. Compare cost and priority under 0.08, 0.12 and 0.18 USD per kWh. Positive rates must change costs without changing order, including ties. For DAX priority, test building and episode sign filters and keep the episode key in the table grain. Compare to the same-scope rows ranked by cost, duration, stable building ID and start. Compare frozen_priority_in_partition only against unfiltered order within a single partition.
- Confirm hourly cost respects the hour scope, and full episodes starting in range retain their full amount. Verify explicit captions explain the distinction.
- Verify eight imported tables, unique dimension keys, one-way filters, all five pages, readability, no blank visual errors, and separate validation/holdout performance. Save and reopen the genuine native project, then refresh it and document actual results. These Desktop-only checks remain unexecuted.

## Proposed staging plan

The 13 paths below are eligible for a future Batch 04 commit. Obtain separate Git authorization before staging. Keep the native report and all inputs, receipts, caches and backups local.

```powershell
git add -- BUSINESS_ANALYSIS.md POWER_BI_GUIDE.md scripts/build_batch04.py scripts/author_batch04_pbir.py
git add -- powerbi/Batch04Tables.pq powerbi/Measures.dax powerbi/ValidationQueries.dax powerbi/tariff_scenarios.csv powerbi/theme.json
git add -- DECISIONS.md HANDOFF.md PROGRESS.md VALIDATION.md
git diff --cached --check
```

Suggested commit message is `Implement business KPIs and prepare Power BI Desktop authoring`. Investigation Priority uses potential excess energy for numerical ordering under a common positive tariff, which is equivalent to ordering by cost and preserves exact ties under tariff changes.
