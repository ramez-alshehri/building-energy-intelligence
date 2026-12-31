# Cohort Selection

## Current status

The owner approved the revised 20-building Bull / Education cohort and the 720-hour electricity screening policy. The cohort was independently verified from 2016 evidence and locked. P03-C remains pending external technical acceptance.

## Historical method — Initial proposal

Run `python -B scripts/select_buildings.py` from the repository root. Use `--self-test` to run only synthetic validation. The script checks the audit revision and manifest records, verifies all four original SHA-256 digests and byte counts, reconciles site and building audit evidence and compares the rescanned meter counts with the annual audit. The targeted scan classifies candidate columns on the 8,784 nominal 2016 hours. It can inspect the first 2017 timestamp label to detect the boundary. No 2017 observations or audit metrics enter selection.

The fixed eligibility criteria are at least 95% finite electricity, 95% finite chilled-water, 90% paired finite meter coverage and 95% nominal site air-temperature coverage. Each denominator is 8,784 hours. Require positive finite square metres, known primary use and site, declared timezone, zero negative or invalid readings, and at least one positive reading per meter. Zeros count as finite and sustained runs are flagged separately. Positive-reading percentages use all 8,784 nominal hours.

Group by site and primary use. Select the largest eligible group of at least 10, using descending median joint coverage, ascending site and ascending category for ties. Rank by descending joint coverage, descending lower individual coverage and ascending building ID. Retain up to 20 as a proposal for reliability review.

## Historical results — Superseded initial proposal

Of 541 shared buildings, 377 were eligible. Sequential screens excluded 18 at metadata and 146 at individual meters. No additional buildings were excluded at weather or joint coverage. The largest site/use group was Bull / Education with 55 eligible buildings, followed by groups of 52 and 45. The initial proposal contained its first 20. Joint coverage ranges from 8,765 to 8,783 hours. Bull has 8,775 nominal hours with finite air temperature. Positive electricity coverage ranges from 39.16% to 97.64% and positive chilled-water coverage from 39.16% to 97.77%.

| Meter | Runs over 24 hours | Runs over 168 hours | Runs over 720 hours | Buildings with a run over 720 hours | Longest run |
|---|---:|---:|---:|---:|---:|
| Electricity | 15 | 4 | 4 | 3 | 3,559 hours |
| Chilled water | 22 | 5 | 3 | 2 | 3,559 hours |

These are consecutive nominal hour labels. Seasonal cooling shutdowns can produce real zeros. In particular, months of continuous zero electricity are material to baseline eligibility, and the available evidence does not establish their cause. This initial proposal was paused before acceptance. The meter reliability review led to the revised 2016-only screening policy and locked cohort documented below.

## Evidence and constraints at the initial checkpoint

Synthetic tests passed for coverage thresholds, wholly zero series, paired coverage, consecutive zero runs, deterministic ordering and holdout exclusion. Pinned integrity checks and 2016 meter/audit reconciliation passed. Git ignores `artifacts/selection/selection.json`, which holds building-level evidence and the ranked proposal locally. The site/weather comparison is nominal and physical time alignment remains unresolved. P04 and P05 were pending at this checkpoint. Both have since been implemented under the authorized Batch 02 scope.

## Owner authorization and cohort lock

The owner approved the 720-hour maximum consecutive nominal electricity zero-run rule for eligibility and authorized the revised group conditional on verification. The rule is an electricity eligibility screen. Chilled-water readings retain their separate treatment.

Reproduction from 2016 evidence matched the revised 20-building Bull / Education proposal in its exact rank order, including after reversing input order. Independently checked all selected buildings against the pinned raw file hashes, 2016 meter criteria, joint coverage, metadata and nominal air-temperature coverage. The original and revised proposals and reliability review remain available locally for comparison.

The final ranked cohort is locked in ignored `artifacts/selection/locked_cohort.json`. Its SHA-256 is `844283343acae302d5ea51c9528328171601c2b92cbf562ed08a46af2856ecda`. Owner authorization covers the policy and verified membership. External technical review of the implementation remains pending.
