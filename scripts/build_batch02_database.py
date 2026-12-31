"""Build and reconcile an ignored SQLite database from validated Batch 02 outputs."""
import csv
import json
import math
import sqlite3
from collections import defaultdict

from join_nominal_weather import DEST, OUTPUT, digest
from prepare_data import ROOT, SELECTION, canonical

FIELDS = ("airTemperature", "cloudCoverage", "dewTemperature", "precipDepth1HR",
          "precipDepth6HR", "seaLvlPressure", "windDirection", "windSpeed")
SCHEMA = ROOT / "sql" / "batch02_schema.sql"
DB = DEST / "portfolio.sqlite"


def records(path):
    with path.open(newline="", encoding="utf-8") as stream:
        yield from csv.DictReader(stream, strict=True)


def value(raw, quality):
    if quality not in ("positive", "zero"):
        return None
    number = float(raw)
    if not math.isfinite(number) or number < 0:
        raise ValueError("Invalid quality/value combination")
    return number


def reconcile(db, evidence, yearly, area):
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or db.execute(
            "PRAGMA foreign_key_check").fetchall():
        raise ValueError("SQLite integrity or foreign keys failed")
    expected_folds = {}
    for partition in ("development", "holdout"):
        counts = evidence[partition]["counts"]
        for fold in ("train", "validation", "holdout"):
            if fold in counts:
                expected_folds[fold] = (counts[fold], counts["eligible_" + fold])
    actual_folds = {fold: (total, eligible) for fold, total, eligible in db.execute(
        "SELECT fold, COUNT(*), SUM(weather_time_eligible) FROM nominal_weather GROUP BY fold")}
    if expected_folds != actual_folds:
        raise ValueError("Database nominal join row counts differ")
    actual_weather = dict(db.execute(
        "SELECT substr(nominal_timestamp,1,4),COUNT(*) FROM weather_hour GROUP BY 1"))
    if actual_weather != {year: evidence[name]["native_weather_site_hours"]
                          for year, name in (("2016", "development"), ("2017", "holdout"))}:
        raise ValueError("Database native weather row counts differ")
    output = {}
    for row in db.execute("SELECT * FROM portfolio_period_kpis ORDER BY year"):
        year, electricity, cooling, total, valid_e, valid_c, intensity, peak, complete = row
        hours = yearly[year]
        observed_e = [e for values, _ in hours.values() for e in values if e is not None]
        observed_c = [c for _, values in hours.values() for c in values if c is not None]
        complete_hours = [math.fsum(values) for values, _ in hours.values()
                          if len(values) == 20 and all(e is not None for e in values)]
        if (total != 20 * len(hours) or valid_e != len(observed_e) or valid_c != len(observed_c) or
                complete != len(complete_hours) or any(not math.isclose(a, b, rel_tol=1e-12)
                for a, b in ((electricity, math.fsum(observed_e)), (cooling, math.fsum(observed_c)),
                             (intensity, math.fsum(observed_e)/area), (peak, max(complete_hours))))):
            raise ValueError("Portfolio SQL KPIs differ from independent Python calculations")
        output[year] = dict(meter_rows=total, complete_electricity_hours=complete)
    if set(output) != {"2016", "2017"} or db.execute(
            "SELECT COUNT(*) FROM building_period_kpis").fetchone() != (40,):
        raise ValueError("Unexpected year or building-year coverage")
    return dict(folds=actual_folds, years=output, weather_rows=actual_weather)


def main():
    evidence_path = DEST / "validation.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    prior = json.loads((OUTPUT / "validation.json").read_text(encoding="utf-8"))
    if (digest(SELECTION / "locked_cohort.json") != evidence["cohort_sha256"] or
            evidence["revision"] != prior["revision"] or evidence["cohort_sha256"] != prior["cohort_sha256"]):
        raise ValueError("Cohort or source provenance mismatch")
    for name, sha in evidence["hashes"].items():
        if digest(DEST / name) != sha:
            raise ValueError(f"Invalid analytical digest for {name}")
    for name, sha in prior["files_sha256"].items():
        if digest(OUTPUT / name) != sha:
            raise ValueError(f"Invalid input digest for {name}")

    temporary = DB.with_name(DB.name + ".part")
    if temporary.exists():
        temporary.unlink()
    db = sqlite3.connect(temporary)
    yearly = defaultdict(lambda: defaultdict(lambda: ([], [])))
    try:
        db.executescript(SCHEMA.read_text(encoding="utf-8-sig"))
        with db:
            metadata = list(records(OUTPUT / "cohort_metadata.csv"))
            db.executemany("INSERT INTO site VALUES (?,?)",
                           sorted({(r["site_id"], r["timezone"]) for r in metadata}))
            db.executemany("INSERT INTO building VALUES (?,?,?,?)",
                           ((r["building_id"], r["site_id"], r["primaryspaceusage"], float(r["sqm"]))
                            for r in metadata))
            for year in (2016, 2017):
                db.executemany("INSERT INTO weather_hour VALUES (?,?,?,?,?,?,?,?,?,?)",
                               ((r["site_id"], r["timestamp"], *(r[field] for field in FIELDS))
                                for r in records(OUTPUT / f"weather_native_{year}.csv")))
            for partition in ("development", "holdout"):
                def meter_rows():
                    for r in records(DEST / f"{partition}_meter_only.csv"):
                        e = value(r["electricity_kwh_raw"], r["electricity_quality"])
                        c = value(r["chilledwater_thermal_kwh_raw"], r["chilledwater_quality"])
                        label = r["nominal_timestamp"]
                        values = yearly[label[:4]][label]
                        values[0].append(e)
                        values[1].append(c)
                        yield (r["building_id"], r["site_id"], label, r["fold"], int(r["nominal_hour"]),
                               int(r["nominal_weekday"]), r["dst_status"], r["electricity_kwh_raw"],
                               r["electricity_quality"], e, r["chilledwater_thermal_kwh_raw"],
                               r["chilledwater_quality"], c)
                db.executemany("INSERT INTO meter_hour VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", meter_rows())
            db.executemany("INSERT INTO provenance VALUES (?,?)", (
                ("source_revision", evidence["revision"]), ("cohort_sha256", evidence["cohort_sha256"]),
                ("nominal_join_receipt_sha256", digest(evidence_path)),
                ("time_basis", "nominal source labels, physical alignment unverified"),
                ("electricity_unit", "kWh electrical"), ("chilledwater_unit", "kWh thermal")))
            result = reconcile(db, evidence, yearly, math.fsum(float(r["sqm"]) for r in metadata))
    finally:
        db.close()
    temporary.replace(DB)
    pending = DEST / "database_validation.json.part"
    pending.write_bytes(canonical(result | dict(database_sha256=digest(DB), sqlite=sqlite3.sqlite_version)))
    pending.replace(DEST / "database_validation.json")
    print("PASS: SQLite integrity, foreign keys, split and weather counts, and Python KPI reconciliation")
    print(canonical(result).decode("utf-8"))


if __name__ == "__main__":
    main()
