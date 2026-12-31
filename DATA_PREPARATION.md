# Data Preparation

## Reproduction and transformations

Run `python -B scripts/prepare_data.py` from the repository root. The pipeline verifies the four pinned source hashes and sizes, reranks the saved 2016 eligibility evidence in both input orders, independently verifies all 20 selected buildings against 2016 meter and metadata records and checks the 2016 native weather coverage. It writes or verifies the cohort lock before advancing to the 2017 meter partition. No fitted preprocessing parameters are used. The local validation receipt records output SHA-256 digests. Reuse the outputs only when they match the receipt.

Outputs are local in `data/processed/batch02/`. The two meter tables have one row per locked building and nominal hour. One electricity value and one chilled-water value are aligned on equal source labels, with separate units and quality flags. The raw CSV field strings and missing markers are preserved. Electricity is electrical kWh and chilled water is thermal kWh according to source documentation. The hour-label convention below limits interpretation of physical simultaneity. Metadata has one row per building, with the original positive square-metre field and reported site, use and timezone. The floor-area measurement basis remains unverified. Weather remains in separate source-native site/hour tables, without imputation or a weather-meter join.

| Output year | Meter rows | Missing electricity | Missing chilled water | Weather rows | Finite air temperature |
|---|---:|---:|---:|---:|---:|
| 2016 development | 175,680 | 320 | 176 | 8,780 | 8,775 |
| 2017 holdout | 175,200 | 173 | 350 | 8,749 | 8,721 |

The 2016 and 2017 weather tables are missing 4 and 11 nominal site-hour labels respectively. Weather labels belong to the corresponding nominal meter grid. This is a key-coverage comparison. All meter rows use the same 20 locked IDs, partitions are calendar-year disjoint, and each building-hour key is unique. Persisted output hashes, keys and quality totals were rechecked independently. The meteorological coverage and metadata do not modify membership using 2017 information.

## Original physical alignment investigation

The pinned meter sources describe local hourly energy sums. The meter and weather timestamps are offset-free. All 20 buildings declare US/Central. The meter files contain every nominal hour once, including 02:00 on 2016-03-13 and 2017-03-12 and 01:00 on 2016-11-06 and 2017-11-05. The installed Windows Central Standard Time rules flag the spring labels as invalid wall-clock times and the fall labels as ambiguous. This comparison is a diagnostic and provides no mapping for the published values. Local evidence does not establish how the authors represented these hours, the weather clock basis, or the interval boundary on either side.

Before any production weather-meter join, seek pinned source documentation or maintainer confirmation of the following questions.

1. For Bull in each file, do the published timestamps use UTC, fixed local standard time or a daylight-saving wall clock? What transformation produced the complete nominal meter grid?
2. Which intervals or original records correspond to the spring gap and fall fold, and were any values shifted, combined, dropped or filled?
3. Does a meter label denote interval start or end? Does a weather label denote an instantaneous sample or an aggregation window, and which boundary?
4. Can one documented reference interval, ideally near each transition, be traced through the source export for electricity, chilled water and weather? What floor-area definition does Bull's sqm field use?

No time correction was applied. At the original checkpoint, P04 was blocked at physical alignment and P05 was pending. Targeted primary-source research confirmed nominal site/hour linkage and left physical alignment unresolved. See TIME_ALIGNMENT_REVIEW.md. Bull-specific source mapping and interval documentation would be required for a physically aligned join. The owner subsequently authorized the nominal research pathway documented below.

## Owner-authorized nominal research pathway

Run `python -B scripts/join_nominal_weather.py`. The owner authorized a research and portfolio left join using published site and identical timestamp labels. Keep original labels, original electrical and thermal readings, original weather field strings, meter quality and source provenance. The regional site metadata stays separate from the offset-free labels. No timestamp conversion, offset inference or imputation is used. The physical-time limitations in TIME_ALIGNMENT_REVIEW.md remain in force.

For Bull, the Central wall-clock diagnostic flags spring 02:00 on 2016-03-13 and 2017-03-12 as potentially invalid and fall 01:00 on 2016-11-06 and 2017-11-05 as potentially ambiguous. Each exact label has 20 building-hours and one weather site-hour. The weather modeling pathway excludes these flags and label misses. The complete nominal and meter-only datasets retain all records and flags. The four flags do not establish the exact physical rows affected by the publishing convention.

| Partition | Complete meter / nominal join rows | Unmatched building-hours (site-hours) | Flagged building-hours (site-hours) | Weather time eligible |
|---|---:|---:|---:|---:|
| 2016 development | 175,680 | 80 (4) | 40 (2) | 175,560 |
| 2017 holdout | 175,200 | 220 (11) | 40 (2) | 174,940 |

Individual weather missing counts below use the matched rows before DST filtering. Unmatched rows are counted separately. The validation receipt also records the counts after filtering.

| Variable | 2016 missing / 175,600 matched | 2017 missing / 174,980 matched |
|---|---:|---:|
| airTemperature | 100 | 560 |
| cloudCoverage | 69,060 | 69,440 |
| dewTemperature | 140 | 2,420 |
| precipDepth1HR | 140 | 260 |
| precipDepth6HR | 170,440 | 170,620 |
| seaLvlPressure | 4,780 | 5,380 |
| windDirection | 51,140 | 51,800 |
| windSpeed | 1,940 | 2,720 |

Weather time eligibility concerns match and DST status. A future analysis must specify the selected feature and target completeness rules. Report baseline and weather comparisons on common evaluation rows, with a full meter-only comparison also available. The meter-only pathway contains nominal calendar features and fold labels without fitted parameters or future-derived features. Train covers January through September 2016 with 131,520 building-hours. Validation covers October through December 2016 with 44,160 building-hours. The corresponding weather pathway has 131,460 and 44,100 time-eligible rows. Use only 2016 for model development. The 2017 holdout remains separate and no model was fitted.

Synthetic checks passed for DST flags, exact site and label matching, unmatched keys, missing markers, fold boundaries and duplicate key rejection. Pinned raw SHA-256 hashes, locked membership and input digests matched. Independent output checks verified the six hashes, original meter fields, flag placement and exact filtering. The six tables and validation receipt remain local in `data/processed/batch02/analytical/`.
