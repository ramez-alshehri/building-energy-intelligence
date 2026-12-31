PRAGMA foreign_keys = ON;

CREATE TABLE provenance (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
) STRICT, WITHOUT ROWID;

CREATE TABLE site (
    site_id TEXT PRIMARY KEY,
    declared_timezone TEXT NOT NULL
) STRICT, WITHOUT ROWID;

CREATE TABLE building (
    building_id TEXT PRIMARY KEY,
    site_id TEXT NOT NULL REFERENCES site(site_id),
    primary_use TEXT NOT NULL,
    floor_area_sqm REAL NOT NULL CHECK (floor_area_sqm > 0),
    UNIQUE (building_id, site_id)
) STRICT, WITHOUT ROWID;

CREATE TABLE meter_hour (
    building_id TEXT NOT NULL,
    site_id TEXT NOT NULL,
    nominal_timestamp TEXT NOT NULL,
    fold TEXT NOT NULL CHECK (
        (fold = 'train' AND substr(nominal_timestamp,1,4) = '2016' AND nominal_timestamp < '2016-10-01 00:00:00')
        OR (fold = 'validation' AND substr(nominal_timestamp,1,4) = '2016' AND nominal_timestamp >= '2016-10-01 00:00:00')
        OR (fold = 'holdout' AND substr(nominal_timestamp,1,4) = '2017')
    ),
    nominal_hour INTEGER NOT NULL CHECK (nominal_hour BETWEEN 0 AND 23),
    nominal_weekday INTEGER NOT NULL CHECK (nominal_weekday BETWEEN 0 AND 6),
    dst_status TEXT NOT NULL CHECK (dst_status IN ('unflagged','potential_invalid_wall_time','potential_ambiguous_wall_time')),
    electricity_kwh_raw TEXT NOT NULL,
    electricity_quality TEXT NOT NULL,
    electricity_kwh REAL,
    chilledwater_thermal_kwh_raw TEXT NOT NULL,
    chilledwater_quality TEXT NOT NULL,
    chilledwater_thermal_kwh REAL,
    PRIMARY KEY (building_id, nominal_timestamp),
    FOREIGN KEY (building_id, site_id) REFERENCES building(building_id, site_id)
) STRICT, WITHOUT ROWID;

CREATE INDEX meter_hour_by_fold ON meter_hour(fold, nominal_timestamp);

CREATE TABLE weather_hour (
    site_id TEXT NOT NULL REFERENCES site(site_id),
    nominal_timestamp TEXT NOT NULL,
    airTemperature TEXT NOT NULL,
    cloudCoverage TEXT NOT NULL,
    dewTemperature TEXT NOT NULL,
    precipDepth1HR TEXT NOT NULL,
    precipDepth6HR TEXT NOT NULL,
    seaLvlPressure TEXT NOT NULL,
    windDirection TEXT NOT NULL,
    windSpeed TEXT NOT NULL,
    PRIMARY KEY (site_id, nominal_timestamp)
) STRICT, WITHOUT ROWID;

CREATE VIEW meter_only_baseline AS SELECT * FROM meter_hour;

CREATE VIEW nominal_weather AS
SELECT m.*, w.nominal_timestamp AS weather_source_timestamp,
       w.nominal_timestamp IS NOT NULL AS weather_matched,
       w.nominal_timestamp IS NOT NULL AND m.dst_status = 'unflagged' AS weather_time_eligible,
       w.airTemperature, w.cloudCoverage, w.dewTemperature, w.precipDepth1HR,
       w.precipDepth6HR, w.seaLvlPressure, w.windDirection, w.windSpeed
FROM meter_hour AS m
LEFT JOIN weather_hour AS w USING (site_id, nominal_timestamp);

CREATE VIEW weather_model_eligible AS
SELECT * FROM nominal_weather WHERE weather_time_eligible = 1;

CREATE VIEW building_period_kpis AS
SELECT m.building_id, substr(m.nominal_timestamp, 1, 4) AS year,
       COUNT(*) AS nominal_hours,
       COUNT(m.electricity_kwh) AS observed_electricity_hours,
       COUNT(m.chilledwater_thermal_kwh) AS observed_cooling_hours,
       SUM(m.electricity_kwh) AS observed_electricity_kwh,
       SUM(m.chilledwater_thermal_kwh) AS observed_cooling_thermal_kwh,
       SUM(m.electricity_kwh) / b.floor_area_sqm AS observed_electricity_kwh_per_sqm,
       MAX(m.electricity_kwh) AS observed_hourly_average_peak_kw
FROM meter_hour AS m JOIN building AS b USING (building_id)
GROUP BY m.building_id, substr(m.nominal_timestamp, 1, 4);

CREATE VIEW portfolio_period_kpis AS
WITH totals AS (
    SELECT year, SUM(observed_electricity_kwh) AS observed_electricity_kwh,
           SUM(observed_cooling_thermal_kwh) AS observed_cooling_thermal_kwh,
           SUM(nominal_hours) AS nominal_building_hours,
           SUM(observed_electricity_hours) AS observed_electricity_hours,
           SUM(observed_cooling_hours) AS observed_cooling_hours
    FROM building_period_kpis GROUP BY year
), complete_hours AS (
    SELECT substr(nominal_timestamp, 1, 4) AS year, SUM(electricity_kwh) AS peak_candidate_kw
    FROM meter_hour GROUP BY nominal_timestamp
    HAVING COUNT(electricity_kwh) = (SELECT COUNT(*) FROM building)
), peaks AS (
    SELECT year, MAX(peak_candidate_kw) AS nominal_coincident_peak_kw,
           COUNT(*) AS complete_electricity_hours
    FROM complete_hours GROUP BY year
)
SELECT t.*, t.observed_electricity_kwh / (SELECT SUM(floor_area_sqm) FROM building)
       AS observed_electricity_kwh_per_sqm,
       p.nominal_coincident_peak_kw, COALESCE(p.complete_electricity_hours, 0) AS complete_electricity_hours
FROM totals AS t LEFT JOIN peaks AS p USING (year);
