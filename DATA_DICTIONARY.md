# Data Dictionary

## Observed structure and sampled types

CSV fields are strings on input. Types below describe nonempty values in the first 1,000 rows as numeric-parsable, text, mixed or no sampled values. They are not fully validated types. Semantic descriptions drawn from names and DATA_SOURCES.md are provisional unless explicitly documented there. Full meter column names and per-column types are in ignored artifacts/profiling/profile.json.

### electricity.csv

- `timestamp` is sampled text and parsed as a datetime across all rows. Source documentation describes local hourly timestamps.
- 1578 other headers are observed building identifiers. Cells represent electrical meter readings. Source documentation reports kWh. Individual sampled types are in the local JSON.

### chilledwater.csv

- `timestamp` is sampled text and parsed as a datetime across all rows. Source documentation describes local hourly timestamps.
- 555 other headers are observed building identifiers. Cells represent thermal chilled-water meter readings. Source documentation reports kWh. Individual sampled types are in the local JSON.

### metadata.csv

| Observed column | Sampled type | Provisional meaning |
|---|---|---|
| building_id | text | Building identifier |
| site_id | text | Site identifier |
| building_id_kaggle | numeric | Field name observed; semantics require source verification |
| site_id_kaggle | numeric | Field name observed; semantics require source verification |
| primaryspaceusage | text | Primary building use |
| sub_primaryspaceusage | text | Field name observed; semantics require source verification |
| sqm | numeric | Floor area in square metres, confirm definition |
| sqft | numeric | Floor area in square feet, confirm definition |
| lat | numeric | Field name observed; semantics require source verification |
| lng | numeric | Field name observed; semantics require source verification |
| timezone | text | Reported time zone |
| electricity | text | Field name observed; semantics require source verification |
| hotwater | text | Field name observed; semantics require source verification |
| chilledwater | text | Field name observed; semantics require source verification |
| steam | text | Field name observed; semantics require source verification |
| water | text | Field name observed; semantics require source verification |
| irrigation | text | Field name observed; semantics require source verification |
| solar | no sampled value | Field name observed; semantics require source verification |
| gas | text | Field name observed; semantics require source verification |
| industry | text | Field name observed; semantics require source verification |
| subindustry | text | Field name observed; semantics require source verification |
| heatingtype | text | Field name observed; semantics require source verification |
| yearbuilt | numeric | Field name observed; semantics require source verification |
| date_opened | no sampled value | Field name observed; semantics require source verification |
| numberoffloors | numeric | Field name observed; semantics require source verification |
| occupants | numeric | Field name observed; semantics require source verification |
| energystarscore | no sampled value | Field name observed; semantics require source verification |
| eui | numeric, text | Field name observed; semantics require source verification |
| site_eui | no sampled value | Field name observed; semantics require source verification |
| source_eui | no sampled value | Field name observed; semantics require source verification |
| leed_level | text | Field name observed; semantics require source verification |
| rating | text | Field name observed; semantics require source verification |

### weather.csv

| Observed column | Sampled type | Provisional meaning |
|---|---|---|
| timestamp | text | Observation timestamp |
| site_id | text | Site identifier |
| airTemperature | numeric | Air temperature |
| cloudCoverage | numeric | Cloud coverage |
| dewTemperature | numeric | Dew temperature |
| precipDepth1HR | numeric | One-hour precipitation depth |
| precipDepth6HR | numeric | Six-hour precipitation depth |
| seaLvlPressure | numeric | Sea-level pressure |
| windDirection | numeric | Wind direction |
| windSpeed | numeric | Wind speed |

## Derived concepts

Expected electricity, residual and scenario tariff are proposed downstream concepts, not observed CSV columns. Verify all units, keys, missingness and time alignment before analysis.

## P04 prepared table fields

The development and holdout meter tables share a building and nominal hour key. `nominal_timestamp` is the offset-free label from the source. `electricity_kwh_raw` and `chilledwater_thermal_kwh_raw` preserve the source field strings. Their separate quality fields classify each observation as missing, positive, zero, negative, nonnumeric or nonfinite. Metadata retains the original `sqm` and declared `timezone` fields. Weather tables retain the native source columns and the site and nominal timestamp key. See DATA_PREPARATION.md for time alignment and floor-area limits.

## Source time evidence

BDG2 describes native weather, electricity and chilled-water labels as local time. For Bull, US/Central is the declared regional zone. The published keys lack offsets and fold indicators. The source examples join weather by site and exact label. The source does not establish which physical interval these labels represent. See TIME_ALIGNMENT_REVIEW.md for revision-specific evidence and weather observation semantics.

## Nominal join and model pathways

`site_id` and `nominal_timestamp` are the exact published join keys. `weather_source_timestamp` preserves the matched weather label. `weather_matched` flags the existence of a same-site label and `weather_time_eligible` requires a match plus an unflagged DST status. Empty strings and NaN tokens retain the source missing meaning. Time eligibility does not establish variable-level completeness.

`dst_status` flags the two potential invalid spring and two potentially ambiguous fall labels in Bull. `nominal_hour` and `nominal_weekday` are calendar features from the source label with Monday encoded as zero. `fold` separates January to September 2016 training, October to December 2016 validation and the separate 2017 holdout. `source_revision` records the pinned BDG2 revision. The original meter strings and their quality fields are preserved.

Electricity and thermal chilled-water fields have separate kWh units. Native weather temperature and dew point are in degrees Celsius, precipitation depths in mm for the named duration, sea-level pressure in hPa, wind direction in degrees and wind speed in m/s. Cloud coverage retains its source code. Weather fields remain verbatim in analytical exports. The SQL database preserves raw strings and provides nullable numeric energy fields for finite, nonnegative observations.
