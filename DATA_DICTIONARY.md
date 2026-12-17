# Data dictionary (provisional)

Candidate concepts only. Exact source headers, types, units, timezone, grain and null semantics must be checked against BDG2 documentation and files in P02–P03.

| Concept | Intended use | Verification needed |
|---|---|---|
| timestamp | Hourly observation key | timezone, DST, interval start/end |
| building_id | Building key | uniqueness and mapping |
| site_id | Weather/metadata join | cardinality and time alignment |
| meter_type | Separate electricity and chilled water | available categories |
| meter_reading | Interval energy or source quantity | units, interval semantics, conversion |
| air_temperature | Weather association | units and coverage |
| dew_temperature | Optional weather predictor | units and coverage |
| floor_area | Normalization | source units and area definition |
| primary_use | Comparable cohort | category meanings |
| expected_electricity_kwh | Model output | consistent electricity units and evaluation protocol |
| residual_kwh | Actual minus expected electricity | only valid paired rows |
| scenario_tariff | Cost assumption | currency/unit and source or explicit hypothetical value |

Proposed meter-table grain: one reading per building, meter type (and meter ID if needed), timestamp. Confirm key before enforcing it. Keep original source units and transformation metadata. Do not infer missing readings as zero.
