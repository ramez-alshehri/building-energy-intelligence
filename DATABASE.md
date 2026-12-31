# P05 Local Analytical Database

The implementation uses SQLite 3.49.1 through Python standard library. PostgreSQL was a preference in the project scope, with no local psql or postgres command available. SQLite supports the required keys, constraints and reproducible local workflow without installation. Power BI ingestion and connector compatibility remain for their own stage.

Run `python -B scripts/build_batch02_database.py` after P04. The loader validates the input digests and locked cohort fingerprint, creates a fresh database from `sql/batch02_schema.sql`, runs SQL and Python reconciliation before publication to the ignored output path, and records a local database SHA-256 receipt. The database and receipt reside in `data/processed/batch02/analytical/`.

| Name | Grain and use |
|---|---|
| site, building | One row per site and building with site FK, reported area and building use |
| meter_hour | One row per building and nominal hour, with fold, DST flag, original strings, quality and separate nullable numeric kWh values |
| weather_hour | One row per native site and nominal hour, preserving each source field as text |
| provenance | One row per evidence key, with the pinned revision, cohort and upstream digest, units and time basis |
| meter_only_baseline | Complete meter-only pathway |
| nominal_weather | Exact site/label left join, including unmatched and DST-flagged rows |
| weather_model_eligible | Matched weather labels excluding the four potential DST labels, while variable-level missingness remains |
| building_period_kpis | Observed electricity and thermal cooling, building area intensity, observed one-hour average electrical peak and coverage |
| portfolio_period_kpis | Separate energy totals, actual coverage, area counted once per building and nominal coincident peak over hours with complete portfolio electricity |

The database loaded 350,880 meter rows and 17,529 weather rows. Train, validation and holdout contain 131,520, 44,160 and 175,200 meter rows. The portfolio nominal peak considers 8,752 complete hours in 2016 and 8,722 in 2017. Zero readings remain valid. The observed totals and intensity do not extrapolate missing observations. Intensity uses reported floor area. Portfolio peaks are nominal, with time conventions still unresolved. The scope excludes weather-normalized, expected consumption, anomaly and savings claims until their respective batches.

`PRAGMA integrity_check` and foreign-key checks passed. SQL join counts and fold membership reconciled with the P04 receipt. Independent Python calculations matched SQL annual energy totals, coverage counts, intensity and nominal peaks. The building-year view contains 40 keys. No model was fitted.
