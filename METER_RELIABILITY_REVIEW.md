# Meter Reliability Review

## Current disposition

The owner approved the 720-hour electricity screening rule and the revised 20-building Bull / Education cohort after verification. The cohort is locked. External technical acceptance is pending. The original recommendation and screening results are preserved below.

## Findings

The three flagged Bull / Education buildings had longest electricity zero runs between 1,233 and 3,559 nominal hours. Annual zero shares ranged from 16.47% to 60.83% of 8,784 hours. Across the three buildings, five runs exceeded 24 hours and four exceeded 720 hours. The longest runs span parts of January through October across the three cases. One building had two multi-month zero runs separated by a missing hourly reading. In two buildings, electricity was positive in at least 162 of the 168 hours immediately before the longest run. All three recorded positive electricity in at least 167 of the 168 hours after their longest run. In two, chilled water was positive in approximately 96% and 98% of the nominal hours of the longest electricity zero run. The other had no positive chilled-water readings during its longest electricity zero run.

Metadata identifies two college laboratories and one college classroom. Dates overlap portions of summer in all three longest runs, but no approved local calendar or operating records establish academic holidays or closures. Month and use alone cannot explain the runs. Chilled-water activity is a cross-check under nominal timestamp matching. Physical time alignment and meter boundaries remain unverified. The observations support a reliability screen and do not establish equipment faults.

Exact inclusive start and end labels, monthly positive, zero and missing counts, source metadata and 168-hour before and after summaries are local. Each comparison includes the count of finite values and their observed energy sum in the applicable electrical or thermal kWh. Windows stop at the 2016 boundary. Chilled-water readings are summarized across each sustained electricity zero interval.

## Sensitivity

The rule excludes a building when its longest electricity zero run **exceeds** the stated limit. Exactly equal runs pass. Missing and other nonzero categories break runs. Counts use 2016 only. The 541 shared buildings were screened consistently. The pre-existing eligibility rules passed 377 buildings before the reliability test.

| Maximum hours | Excluded among all 541 | Excluded among the 377 | Remaining eligible | Largest site/use group | Bull / Education eligible | Cohort feasible |
|---:|---:|---:|---:|---|---:|---|
| 168 | 72 | 40 | 337 | Bull / Education | 51 | Yes, 20 |
| 336 | 66 | 34 | 343 | Bull / Education | 52 | Yes, 20 |
| 720 | 39 | 15 | 362 | Bull / Education | 52 | Yes, 20 |
| 1,440 | 32 | 9 | 368 | Bull / Education | 53 | Yes, 20 |

## Historical recommendation — Superseded proposal status

The review recommended a maximum of 720 consecutive nominal electricity zero hours for cohort eligibility. All three reviewed buildings are screened out at this limit. At 1,440 hours, one remains eligible despite prolonged activity on the chilled-water meter during the electricity zero run. The 336-hour rule excludes 19 more otherwise eligible buildings across sites with no improvement in Bull / Education candidate count. The 168-hour rule removes 25 more overall and one more in the winning group. A 30-day limit therefore addresses the reviewed patterns while retaining more candidates whose shorter zero runs could reflect low activity. Verified closures could still be screened out, and shorter unreliable periods could still pass. This is a selection rule rather than a diagnosis or an instruction to alter observations. It applies to electricity only.

The original ranking yields a revised proposal of 20 Bull / Education buildings from 52 eligible in that group. It replaces three original candidates. The longest electricity zero run among the revised candidates is 25 nominal hours. Both proposals remain in ignored local artifacts. The revised membership was subsequently verified and locked as documented in COHORT_SELECTION.md.

## Reproduction and checks

Run `python -B scripts/review_meter_reliability.py`. The script reuses 377 existing zero-run summaries and fills 164 electricity summaries in one targeted pass that also reads the three flagged electricity series. The chilled-water pass examines only the three corresponding series. It validates the nominal 2016 hour grid and checks classified totals against the existing 2016 audit. Synthetic checks covered run boundaries, the exact threshold, missing-window handling, nested exclusions and deterministic ranking. All four source sizes and SHA-256 hashes matched the pinned manifest. Detailed building IDs, records and proposed membership are stored in ignored `artifacts/selection/meter_reliability.json`.
