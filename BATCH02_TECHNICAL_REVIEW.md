# Batch 02 Technical Review

## Scope and external acceptance

Review baseline is Git HEAD a638d10. The audit covers P03-C cohort selection, P04 data preparation and nominal weather alignment, P05 local SQLite, and all pending tracked and untracked Batch 02 changes. Owner authorization of the selection policy and nominal research join is distinct from technical acceptance.

**External disposition: Approved — Research Scope for P03-C, P04 and P05.** Following external review, the owner authorized recording this disposition. The preceding technical audit recommended CONDITIONAL PASS and found no critical or high issues in the verified outputs. The time, floor-area and future-model interface limitations below remain in force. Physical-time, operational tariff and redistribution claims require separate evidence. Batch 03 requires separate authorization.

## Acceptance evidence

| Area | Evidence and result |
|---|---|
| Cohort | Independently reconstructed the 2016 metadata, site-weather and individual-meter prefilter across all 541 shared buildings from raw metadata and verified audit counters. Applied paired coverage and the 720-hour cap using saved 2016 joint and run statistics. This reproduced 362 eligible buildings, Bull / Education with 52, and the same 20 IDs in order using group size, median joint coverage, stable site/use order, then joint coverage, minimum individual coverage and ID. |
| Eligibility | Independently checked the selected rows against raw 2016 readings, primary use, site, timezone, finite positive area, 95% individual and weather thresholds, 90% paired threshold, positive readings on each meter, and absence of negative or invalid readings. The actual longest electricity zero run among selected buildings was 25 hours. A missing observation separated synthetic 720-hour and 721-hour stretches. Threshold rejection is strictly above 720 and applies only to electricity. |
| Integrity | The locked cohort SHA-256 matched 844283343acae302d5ea51c9528328171601c2b92cbf562ed08a46af2856ecda. All four raw sizes and SHA-256 hashes matched recorded pinned LFS objects. Hashes for the five independent preparation outputs, six analytical outputs and SQLite matched the saved receipts. |
| Original data and keys | Independently streamed the four verified sources and reconciled selected raw strings against prepared CSV, meter-only CSV, nominal CSV and SQLite. All 175,680 development and 175,200 holdout building-hour keys were accounted for once. Missing meter fields remained unchanged in CSV and became SQL NULL in numeric fields. Energy streams retain separate electrical and thermal kWh units. |
| Nominal weather | Independently indexed raw Bull weather by exact label and site, checked source values, and verified every joined, unmatched and time-eligible record. The two native DST site-hours in each year correspond to 40 building-hours each year. There are 80 unmatched building-hours in 2016 and 220 in 2017, disjoint from actual DST flags in these files. Matched-variable missing counts reconciled separately to the receipts. The complete meter-only pathway includes flagged and unmatched hours. |
| Leakage | Re-derived calendar partitions directly from nominal timestamps. Meter-only Jan–Sep 2016 train has 131,520 rows, Oct–Dec validation 44,160 and 2017 holdout 175,200. Weather time-eligible counts are 131,460, 44,100 and 174,940. Selection statistics are sourced from 2016, with no 2017 outcomes in selection or fitting. The existing scripts create no fitted parameters or models. |
| SQLite | Read-only QUICK_CHECK and foreign-key checks passed. The published schema rebuilt in memory with standard-library SQLite. Synthetic inserts exercised duplicate building-hour keys, foreign-key failure, holdout mislabeled as train, and NULL measures. EXPLAIN QUERY PLAN used the covering fold/time index for a fold and timestamp range predicate. |
| Independent KPI reconciliation | Expectations were computed in Python directly from original CSV source strings, not from SQL aggregates, the database loader, or the preparation classifiers. Per-building and portfolio electricity, thermal energy, intensity, coverage and nominal peak agreed. Coincident peaks used only the 8,752 and 8,722 complete electricity hours in 2016 and 2017. A two-building SQL fixture excluded an incomplete 100-kWh hour from the portfolio peak. |
| Publication | Inspected working-tree paths relative to a638d10, tested known building ID tokens and common credential patterns in pending source and documentation, and verified no staged changes or tracked raw, processed or artifact paths. The scan is scoped to pending files and common patterns. Existing approved framework and validation requirements were preserved. |

The audit used the existing saved rankings and digests, one necessary read-only source comparison, and small synthetic fixtures. It did not rerun the full quality audit, prepare new cohorts, regenerate existing outputs, or fit models. The selected group size, ranking and all 20 members were reproduced without 2017 input. The saved all-building joint/run statistics were reused rather than regenerated for every nonselected meter.

## Severity and resolution

- **Critical and High:** None found in the reviewed data and authorized use.
- **Medium, fixed:** Join reconciliation previously added DST exclusions and unmatched weather exclusions without subtracting their intersection. It also required both weather transition records to exist. This did not affect the current output, where the intersection is zero, but rejected valid input with missing weather on a flagged hour. The check now uses the union and records its overlap. An end-to-end in-memory CSV fixture with one missing DST weather row, one matched DST row and one matched row with missing air temperature passed after the fix. The current files and their existing receipts were retained because their data and reported counts are unaffected. A rebuilt receipt includes the explicit overlap count.
- **Medium, accepted scope limitation:** Physical simultaneity, interval closure and DST source mapping remain unverified. Nominal time-eligible rows still can have missing weather variables and require an explicit feature and target completeness rule before modeling. The cross-period SQL views expose fold labels but do not enforce a future client's fitting scope. Future fitting must read train only, use 2016 validation for development and reserve 2017 for final evaluation. Weather realizations can support retrospective estimates. Operational forecasts require verified issuance and availability times.
- **Medium, accepted scope limitation:** The positive and consistent reported area supports provisional electricity intensity. Bull-specific floor-area boundaries remain unverified. Portfolio peaks are nominal coincidences and incomplete hours are excluded. Energy consumption is observed coverage, not grossed up to missing hours.
- **Low, resolved:** Final acceptance preparation corrected stale status wording and labeled superseded checkpoints. Current status is in PROGRESS.md and HANDOFF.md. SQLite and local CSV outputs were ready for external review at that checkpoint. Power BI interoperability and release rights remain outside this review.

No timestamp conversion, inferred offset, imputation, or source-data edits were made during review. External review has concluded for Batch 02. The next action is to wait for separate Batch 03 authorization.

## Final acceptance preparation results

| Check | Actual result |
|---|---|
| Syntax and fixtures | In-memory Python compilation passed for all five Batch 02 scripts. Existing selection, reliability and nominal weather synthetic suites passed. |
| Source and output integrity | SHA-256 matched the locked cohort, all four pinned raw files, five preparation CSVs, six analytical CSVs and the SQLite database. |
| SQLite health | Opened in read-only mode. PRAGMA integrity_check returned ok. PRAGMA foreign_key_check returned no rows. |
| Chronological folds | Training January–September 2016 had 131,520 meter-only and 131,460 weather-eligible rows. Validation October–December 2016 had 44,160 and 44,100. Holdout 2017 had 175,200 and 174,940. First and last meter labels matched each fold. |
| Complete coincident peak hours | An independent SQL count of distinct buildings with non-NULL electricity per nominal hour matched the portfolio view. There were 8,752 complete hours in 2016 and 8,722 in 2017. |
| Git | All 19 expected files matched the proposed staging plan. All 26 local files under raw, processed and artifacts were ignored. The staged set and restricted tracked paths were empty. Git whitespace checks passed. |

The targeted checks used Python compile, existing synthetic test entry points, hashlib, read-only sqlite3 and Git diff, ls-files and check-ignore. No data outputs were regenerated. CONDITIONAL PASS was the technical recommendation before external acceptance for the research scope. Physical alignment is unverified, the floor-area definition is provisional, and redistribution rights remain unresolved. Batch 03 must define feature and target completeness and fit preprocessing exclusively on the training fold before modeling. The owner authorized recording external research-scope approval after these checks. The checks were not rerun when the approval was recorded.

## Proposed staging plan

Run the following only after separate Git staging authorization. It explicitly covers all pending project changes since a638d10 and excludes raw, processed and artifact directories.

```powershell
git add -- AGENTS.md EXECUTION_POLICY.md
git add -- COHORT_SELECTION.md METER_RELIABILITY_REVIEW.md scripts/select_buildings.py scripts/review_meter_reliability.py
git add -- DATA_PREPARATION.md TIME_ALIGNMENT_REVIEW.md DATA_DICTIONARY.md VALIDATION.md scripts/prepare_data.py scripts/join_nominal_weather.py
git add -- DATABASE.md scripts/build_batch02_database.py sql/batch02_schema.sql
git add -- DECISIONS.md PROGRESS.md HANDOFF.md BATCH02_TECHNICAL_REVIEW.md
git diff --cached --check
git diff --cached --name-only
```

Suggested commit message if the owner elects to stage as one change is `Complete and audit Batch 02 data engineering`.
