# P06 Exploratory Data Analysis

Run `python -B scripts/analyze_batch03.py`. All analyses use 2016 and the 20 locked Bull / Education buildings. Detailed distributions, building summaries, hourly, weekday, month and seasonal profiles and temperature associations are stored under ignored `artifacts/batch03/`. The SVG has separate scales and units for electricity and chilled water.

| 2016 observation | Electricity | Chilled water |
|---|---:|---:|
| Nominal building-hours | 175,680 | 175,680 |
| Missing readings | 320 | 176 |
| Zero readings | 4,254 | 6,473 |
| Observed summed energy | 51,112,658 kWh | 381,813,442 thermal kWh |
| Median per observed building-hour | 149 kWh | 1,070 thermal kWh |
| 95th percentile per observed building-hour | 1,084 kWh | 7,148 thermal kWh |
| Range of observed building totals | 0.254–12.281 million kWh | 2.905–111.817 million thermal kWh |

Observed portfolio electricity intensity was 159.24 kWh per reported square metre. Bull floor-area definitions are provisional. Coverage varies by building and observed totals are not extrapolated. The portfolio peak of 28,765.4 kW hourly average is the largest sum across 8,752 complete nominal coincident hours. Some individual readings exceeded this value on incomplete hours, so the complete-hour peak cannot characterize all source hours. Retain large readings pending source evidence rather than applying an unapproved filter.

Means over finite observations peaked at nominal hour 15 for electricity and 01 for cooling. Wednesday and Tuesday had their highest respective weekday means. September and July had their highest respective monthly means. Fall and summer had the highest respective seasonal means. These pooled descriptive patterns do not control for missingness, reporting conventions or building operations. Each profile reports its observation denominator and includes zero readings.

Within-building Pearson associations with paired finite air temperatures ranged from -0.036 to 0.345 across 175,140 electricity pairs and 0.349 to 0.816 across 175,284 cooling pairs. Weather pairs exclude flagged time labels. Nominal matching, seasonal confounding and differences in area, use and operating schedules limit interpretation. Associations do not establish causation or physical time alignment.

Cohort and input digests, 2016 keys and counts passed. Calculated totals, reported-area intensity, complete-hour count and nominal peak matched the approved local SQLite KPIs. No 2017 observations entered this analysis.
