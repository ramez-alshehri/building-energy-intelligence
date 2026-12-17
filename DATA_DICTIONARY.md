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
