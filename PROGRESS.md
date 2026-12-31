# Progress

## Current status
- P00-A: approved.
- P00-B: approved.
- P01: approved.
- P02-A: approved.
- P02-B: approved.
- P03-A: approved.
- P03-B: approved.
- P03-C: Approved — Research Scope. The owner-authorized cohort policy was verified and the cohort is locked.
- P04: Approved — Research Scope. Weather linkage uses nominal labels.
- P05: Approved — Research Scope. Local SQLite and SQL validation results apply to the authorized scope.
- P06: Approved — Research Scope. 2016 EDA and SQL reconciliation passed.
- P07: Approved — Research Scope. Frozen models evaluated once on 2017.
- P08: Approved — Research Scope. Frozen residual policy evaluated once on 2017.
- P09 through P13: not started.

The 20-building cohort is locked. Batch 02 preparation and local SQL are implemented. Batch 02 is Approved — Research Scope following external review, as authorized by the owner. Batch 03 is Approved — Research Scope following external technical and diagnostic review. Dashboard work has not started.

## Task log

| Date | Task | Status | Evidence / notes |
|---|---|---|---|
| 2026-12-17 | P00-A | Approved | Public repository governance files and starter README; raw data excluded by ignore policy |
| 2026-12-17 | P00-B | Approved | Local environment verified; details below |
| 2026-12-17 | P01 | Approved | Business requirements and nine proposed KPI definitions documented |
| 2026-12-17 | P02-A | Approved | Source metadata and pinned manifest verified; license discrepancy recorded |
| 2026-12-17 | P02-B | Approved | Four files verified against pinned sizes and SHA-256 hashes |
| 2026-12-17 | P03-A | Approved | Four files profiled, structural relationships documented |
| 2026-12-17 | P03-B | Approved | Annual meter and weather quality verified; 541 shared buildings profiled |
| 2026-12-31 | P03-C | Historical hold, superseded | Initial 2016 proposal needed reliability review. The revised cohort was later verified and locked. |

## P00-B — Local environment verification

- Changed files: PROGRESS.md only.
- Working directory: verified Git repository root.
- Git: 2.54.0.windows.1. Branch main; status clean before this update, tracking origin/main. Origin fetch/push URL https://github.com/ramez-alshehri/building-energy-intelligence.git. Remote connectivity and freshness were not checked.
- Python: 3.13.3. pip: 25.0.1 (Python 3.13).
- Power BI Desktop: executable present at C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe, version 2.154.1260.0 (26.05). Application launch was not tested. Optional Store package query returned access denied; desktop executable verification succeeded.
- Governance files present: AGENTS.md, PROJECT_SCOPE.md, PROGRESS.md, IMPLEMENTATION_PLAN.md, VALIDATION.md, DECISIONS.md, DATA_DICTIONARY.md, README.md and .gitignore.
- Commands/tests: Get-Location, git rev-parse --show-toplevel, git --version, git remote -v, git branch --show-current, git status --short --branch, python --version, python -m pip --version, local executable/version and governance file checks.
- Blockers: none for the requested verification. No installations, downloads, network checks, commits or pushes performed.
- Next proposed task: P01 — Business understanding, after owner review and approval.

## P01 — Business understanding

- Changed files: BUSINESS_REQUIREMENTS.md and PROGRESS.md.
- Findings: documented business scope, stakeholder decisions, questions, nine proposed KPIs, expected value, success and acceptance criteria, assumptions and limitations.
- Validation: reviewed definitions for formulas, units, required data, interpretations and limitations; checked electrical/thermal separation and hypothetical tariff labeling. Data availability remains provisional.
- Commands/tests: read governance files and checked git status before editing; inspected document sections and Git diff after editing.
- Blockers: none for documentation. Source availability and quality remain unverified.
- Next proposed task: P02 — Source acquisition, subject to owner approval and separate assignment. Not started.


## P02-A — Source verification

- Changed files: DATA_SOURCES.md and PROGRESS.md.
- Commands/tests: GitHub API commit, license and LFS pointer metadata requests; four HTTP HEAD requests returned 200 with matching lengths; Zenodo record API and DOI HEAD checked.
- Findings: pinned commit 9b97ccbe90096aff42ed4fd6493bf7ae692d7118; four candidate files total 272,810,888 bytes. Documented attribution, raw/cleaned rules and timestamp conventions.
- Limitations: Zenodo lists CC BY 4.0 while the repository LICENSE specifies ShareAlike. Full article text was inaccessible due to a client challenge. Payload checksums and actual data quality remain untested.
- Blockers: license discrepancy must be clarified before redistribution. No datasets or archives downloaded.
- Next proposed task: P02-B only after owner review and separate authorization.


## P02-B — Authorized data acquisition

- Changed files: scripts/download_data.py, data/README.md, PROGRESS.md and four ignored local files in data/raw/.
- Revision: 9b97ccbe90096aff42ed4fd6493bf7ae692d7118.
- Commands/tests: git status, git check-ignore for final and .part paths, disk free-space check, python -B scripts/download_data.py. All four byte counts and SHA-256 hashes matched the pinned manifest.
- Verified payload: electricity.csv 174,239,039 bytes; chilledwater.csv 78,842,043 bytes; metadata.csv 272,024 bytes; weather.csv 19,457,782 bytes. Total 272,810,888 bytes.
- Git exclusion: data/raw/ and .part paths matched .gitignore; no raw files were tracked before acquisition. Post-acquisition index check performed.
- Blockers: none for local acquisition. License discrepancy remains unresolved for redistribution. No CSV contents were inspected or cleaned.
- Next proposed task: P03 — Data understanding, subject to separate authorization.

## P03-A — Dataset profiling

- Changed files: scripts/profile_data.py, DATA_PROFILE.md, DATA_DICTIONARY.md, PROGRESS.md and ignored local artifacts/profiling/profile.json.
- Commands/tests: python -B scripts/profile_data.py; git status, git check-ignore, git ls-files and git diff --check.
- Findings: 17,544 rows each for electricity and chilled water, 1,636 metadata rows, 331,166 weather rows. Shared meter headers 541; metadata and weather each have 19 sites. See DATA_PROFILE.md for counts and limitations.
- Blockers: none for profiling. Type samples, timestamp coverage, site-time alignment and data quality require further validation. Redistribution license discrepancy remains unresolved.
- Next proposed task: P03-B, subject to separate assignment.

## P03-B — Data quality audit

- Changed files: scripts/audit_data_quality.py, DATA_QUALITY_REPORT.md and PROGRESS.md. Detailed JSON outputs are local under artifacts/quality/.
- Commands and tests: ran the audit and its synthetic fixtures using Python standard library. Four pinned sizes and SHA-256 hashes matched. Annual observation counts and join figures reconciled. Git exclusion and whitespace checks passed.
- Findings: complete nominal meter timestamp grids in both years. Missing electricity readings were 5.37% and 4.11% and chilled-water readings were 10.42% and 3.47% in 2016 and 2017 respectively. Weather gaps were 813 and 1,357 nominal site-hours.
- Shared buildings: 105 of 541 had finite readings for both meters at every nominal hour in 2016, and 198 in 2017. These counts include zeros. No cohort selected.
- Blockers: none for the audit. Timezone and daylight-saving alignment, weather sentinel semantics and redistribution terms remain unresolved.
- Next proposed task: P03-C after separate assignment.

## Historical checkpoint — P03-C initial selection

- Batch policy and handoff implemented pending review.
- Ran python -B scripts/select_buildings.py. Synthetic tests, pinned SHA-256 and size checks, and 2016 audit reconciliation passed.
- Screened 541 shared buildings. 377 qualified, including 55 in Bull / Education. Ranked proposal has 20 buildings and is local under artifacts/selection/.
- Cohort lock was paused at this checkpoint. Three proposed buildings had electricity zero runs exceeding 720 hours. The longest run was 3,559 nominal hours. P04 and P05 had not started.
- Owner review was the next action at this checkpoint. The revised cohort now supersedes the initial proposal. See COHORT_SELECTION.md.

## Historical checkpoint — P03-C meter reliability review

- Reviewed three flagged buildings and compared four maximum electricity zero-run limits across all 541 shared buildings using 2016 evidence.
- Proposed a 720-hour maximum. It leaves 362 eligible overall and 52 in Bull / Education. The revised 20-building proposal replaces three candidates. The threshold and cohort awaited owner review at this checkpoint. The owner subsequently approved both decisions, with technical acceptance recorded later for the research scope.
- Ran python -B scripts/review_meter_reliability.py. Synthetic fixtures, annual audit reconciliation, deterministic ranking and all four pinned source hashes passed. Local evidence is in ignored artifacts/selection/meter_reliability.json.
- P04 was pending cohort lock at this checkpoint. Academic schedules and physical cross-meter time alignment remain unverified.

## Historical checkpoint — Cohort lock and independent preparation

The owner authorized the 720-hour electricity criterion and revised cohort. Reranking and direct checks of all 20 buildings passed using 2016 data. The ignored cohort manifest SHA-256 is 844283343acae302d5ea51c9528328171601c2b92cbf562ed08a46af2856ecda. External technical review was pending at this checkpoint.

Ran python -B scripts/prepare_data.py. Pinned inputs matched. Development has 175,680 rows, holdout has 175,200 rows. Independent checks of output digests, partition years, unique keys and quality counts passed. The native weather tables were preserved separately. At this checkpoint, P04 paused at the physical time alignment gate and P05 was pending. The later owner authorization permits nominal research use. See DATA_PREPARATION.md for the evidence and research questions.

## Historical checkpoint — P04 source time investigation

Reviewed the publication, pinned notebooks, Zenodo-linked tag and weather correction history. Sources support intended nominal alignment. Bull physical DST and interval boundaries are unresolved. The old weather pointer differs from the pinned release. See TIME_ALIGNMENT_REVIEW.md.

The existing cohort SHA-256 and all five prepared output digests matched. Native Bull weather includes all four checked Central transition labels. No correction or production weather join had been implemented at this checkpoint. The owner later authorized the nominal research join. Physical alignment remains unverified.

## P04 and P05 completion

P04 produced complete meter-only and nominal research paths and a separately filtered weather path. DST flags cover 40 building-hours and two Bull weather site-hours per year. The weather path has 175,560 rows in 2016 and 174,940 in holdout. The 2016 validation fold starts October 1. Fixtures, input integrity and independent output checks passed. See DATA_PREPARATION.md.

P05 loaded the ignored SQLite database with 350,880 meter rows and 17,529 native weather rows. Integrity, foreign keys, split and join counts and Python KPI reconciliation passed. See DATABASE.md.

Batch 02 entered technical review at this checkpoint. Physical alignment remains unverified and the approved nominal workflow is limited to research and portfolio analysis. No model was fitted.

## Batch 02 technical acceptance audit

Independent review reproduced the locked 20-building ranking from 2016 evidence and reconciled selected raw readings and native weather with the analytical CSV and SQLite outputs. Source and artifact hash checks, unique keys, temporal partitions, SQLite integrity and independent KPI calculations passed. The nominal join overlap check was corrected and an end-to-end synthetic fixture passed. Existing data outputs had zero overlap and were retained.

The technical audit recommended CONDITIONAL PASS for the authorized nominal research and portfolio scope before external review. See BATCH02_TECHNICAL_REVIEW.md for the conditions and complete staging plan. Batch 03 has not started.

## Final Batch 02 acceptance preparation

Python syntax compilation passed for all five new scripts. The three existing synthetic suites passed without running their pipelines. The cohort, four raw files, eleven CSV outputs and the SQLite database matched their recorded fingerprints. Read-only SQLite integrity and foreign-key checks passed. The fold and complete portfolio-hour counts matched the technical review.

Git verified all 19 expected pending paths, 26 ignored local files, an empty staged set and clean whitespace checks. At this checkpoint the technical recommendation was CONDITIONAL PASS for nominal research and portfolio use. See BATCH02_TECHNICAL_REVIEW.md for the commands, values and acceptance conditions.

## External acceptance â€” Batch 02

The owner authorized recording P03-C, P04 and P05 as Approved — Research Scope following external review. Physical timestamp alignment remains unverified, the floor-area definition remains provisional and redistribution rights remain unresolved. Batch 03 requires separate authorization. Before modeling, define feature and target completeness and fit preprocessing on training data only.

## P06 development-period analysis

The 2016 EDA passed input, cohort and SQL reconciliation checks. Results and the local figure are documented in EDA_REPORT.md. MODELING_PROTOCOL.md defines prediction, completeness, splitting and calibration before model fitting. At this checkpoint, P07 and P08 were pending and holdout outcomes had not been opened.

## P07 model development

Training-only models and validation comparisons passed. Meter and nominal weather ridge won within their respective paths on identical validation rows by MAE. See MODEL_REPORT.md. At this checkpoint the holdout had not been opened, pending anomaly calibration and the policy freeze.

## P08 freeze and holdout checkpoint

Calibration used only 2016 validation. The immutable snapshot preceded one 2017 evaluation. The seasonal reference had lower holdout MAE and WAPE than either ridge. The meter-only ledger contains 386 positive and 380 negative qualifying episodes. Tests and integrity checks passed. See ANOMALY_DETECTION.md and MODEL_REPORT.md. External review is next. Batch 04 has not started.

## Batch 03 technical acceptance audit

At the initial audit checkpoint, the recommendation was CONDITIONAL PASS for nominal research and portfolio use. Independent checks reconciled the 2016 EDA, predictor availability, pooled metrics from building summaries, and the 2017 episode ledger and denominators. The extreme residual concentration, published thermal magnitudes and absent hourly prediction ledger limit acceptance. No model was fitted, re-scored or recalibrated during the review. See BATCH03_TECHNICAL_REVIEW.md. Batch 04 has not started.

## Final Batch 03 diagnostic verification

One authorized frozen reconstruction reproduced the original validation and holdout metrics, all 20 validation-derived MAD thresholds and every episode. All 29 checked extreme observations matched the pinned raw file. Prediction and anomaly ledgers are hashed and ignored locally. The diagnostic checkpoint retained the prior CONDITIONAL PASS recommendation before external approval. Batch 04 has not started.

## Batch 03 external approval

The owner authorized recording P06, P07 and P08 as Approved — Research Scope following external technical and diagnostic review. On the final holdout, neither ridge improved MAE or WAPE over either reference baseline. Both had lower RMSE than the seasonal reference and higher RMSE than the historical reference. Extreme observed readings dominate squared errors. Anomaly signals are research-level investigation candidates, and potential excess energy is not confirmed waste. Physical timestamp alignment remains unverified, the floor-area definition remains provisional, and redistribution rights remain unresolved. Batch 04 has not started and requires separate authorization.

## Update template
- Task ID:
- Status (not started / in progress / implemented pending review / approved / blocked):
- Changed files:
- Commands and actual tests:
- Findings:
- Blockers:
- Next proposed task:
