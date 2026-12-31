"""Aggregate 2016 nominal energy observations and reconcile them to SQLite."""
import csv
import hashlib
import json
import math
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from statistics import correlation

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/processed/batch02"
ANALYTICAL = BASE / "analytical"
OUT = ROOT / "artifacts/batch03"
STREAMS = {"electricity": "electricity_kwh_raw", "cooling": "chilledwater_thermal_kwh_raw"}
LOCK_HASH = "844283343acae302d5ea51c9528328171601c2b92cbf562ed08a46af2856ecda"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def records(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream, strict=True)


def numeric(value):
    try:
        result = float(value)
    except (ValueError, TypeError):
        return None
    return result if math.isfinite(result) else None


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_inputs(partition, database=False):
    receipt = load(ANALYTICAL / "validation.json")
    lock = ROOT / "artifacts/selection/locked_cohort.json"
    require(sha(lock) == LOCK_HASH == receipt["cohort_sha256"], "Cohort fingerprint mismatch")
    for f in (f"{partition}_meter_only.csv", f"{partition}_weather_time_eligible.csv"):
        require(sha(ANALYTICAL / f) == receipt["hashes"][f], f"Digest mismatch: {f}")
    if database:
        info = load(ANALYTICAL / "database_validation.json")
        require(sha(ANALYTICAL / "portfolio.sqlite") == info["database_sha256"], "Database digest mismatch")
    return load(lock)["ranked_building_ids"]


def stats(values):
    finite = sorted(v for v in values if v is not None)
    n = len(finite)
    return dict(nominal=len(values), finite=n, missing=len(values)-n, zeros=finite.count(0),
                total=math.fsum(finite), mean=math.fsum(finite)/n if n else None,
                quantiles={str(p): finite[round(p*(n-1))] for p in (0, .25, .5, .75, .95, 1)} if n else {})


def plot_profiles(profiles):
    colors = ("#24456b", "#007d79")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="820" height="500" viewBox="0 0 820 500">',
           '<rect width="100%" height="100%" fill="white"/>',
           '<text x="42" y="36" font-family="sans-serif" font-size="22">Bull cohort | 2016 nominal hourly profiles</text>']
    for pane, measure in enumerate(STREAMS):
        values = [profiles[measure][str(h)]["mean"] for h in range(24)]
        top = 66 + pane*200
        scale = max(values) or 1
        title = "Electricity (kWh)" if pane == 0 else "Chilled water (thermal kWh)"
        svg.append(f'<text x="42" y="{top+18}" font-family="sans-serif" font-size="16">{title} per observed building-hour</text>')
        for f in (0, .5, 1):
            y = top+151-f*115
            svg.append(f'<path d="M 85 {y} H 770" stroke="#d6dce2"/><text x="43" y="{y+4}" font-family="sans-serif" font-size="11">{f*scale:.0f}</text>')
        pts = " ".join(f"{85+i*29},{top+151-v/scale*115:.2f}" for i,v in enumerate(values))
        svg.append(f'<polyline points="{pts}" fill="none" stroke="{colors[pane]}" stroke-width="3"/>')
        for h in (0, 6, 12, 18, 23):
            svg.append(f'<text x="{81+h*29}" y="{top+170}" font-family="sans-serif" font-size="12">{h}</text>')
    svg.append('<text x="42" y="477" font-family="sans-serif" font-size="13">Published hour label | missing values excluded; zeros retained</text></svg>')
    (OUT/"eda_hourly.svg").write_text("\n".join(svg), encoding="utf-8")


def main():
    cohort = verify_inputs("development", database=True)
    features = defaultdict(lambda: defaultdict(list))
    groups = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    by_time = defaultdict(dict)
    observed = 0
    for r in records(ANALYTICAL / "development_meter_only.csv"):
        label, b = r["nominal_timestamp"], r["building_id"]
        require(label.startswith("2016-") and b in cohort and b not in by_time[label], "Invalid development key")
        month = int(label[5:7])
        season = ("winter", "spring", "summer", "fall")[(month % 12)//3]
        for name, field in STREAMS.items():
            val = numeric(r[field])
            require(val is None or val >= 0, "Invalid observed energy")
            features[name][b].append(val)
            for category, key in (("hour", r["nominal_hour"]), ("weekday", r["nominal_weekday"]),
                                  ("month", str(month)), ("season", season)):
                groups[name][category][key].append(val)
            if name == "electricity":
                by_time[label][b] = val
        observed += 1
    require(observed == 175680 and len(by_time) == 8784, "Invalid development coverage")
    complete = [(label, math.fsum(row.values())) for label,row in by_time.items()
                if len(row)==len(cohort) and all(v is not None for v in row.values())]
    peak_label, peak = max(complete, key=lambda item: item[1])
    db = ANALYTICAL / "portfolio.sqlite"
    with sqlite3.connect(db.as_uri()+"?mode=ro", uri=True) as con:
        area = dict(con.execute("SELECT building_id,floor_area_sqm FROM building"))
        sql = con.execute("SELECT observed_electricity_kwh,observed_cooling_thermal_kwh,"
                          "observed_electricity_kwh_per_sqm,nominal_coincident_peak_kw,complete_electricity_hours "
                          "FROM portfolio_period_kpis WHERE year='2016'").fetchone()
    require(set(area)==set(cohort) and min(area.values())>0, "Invalid metadata")
    overall = {m:stats([v for a in features[m].values() for v in a]) for m in STREAMS}
    intensity = overall["electricity"]["total"]/math.fsum(area.values())
    expected = (overall["electricity"]["total"], overall["cooling"]["total"], intensity, peak, len(complete))
    require(all(math.isclose(x,y,rel_tol=1e-12) for x,y in zip(expected,sql)), "SQL KPI disagreement")
    pairs = defaultdict(lambda: defaultdict(lambda: ([], [])))
    for r in records(ANALYTICAL / "development_weather_time_eligible.csv"):
        require(r["nominal_timestamp"].startswith("2016-") and r["dst_status"]=="unflagged", "Invalid weather row")
        temp = numeric(r["airTemperature"])
        for name, field in STREAMS.items():
            val = numeric(r[field])
            if val is not None and temp is not None:
                a,b = pairs[name][r["building_id"]]
                a.append(temp); b.append(val)
    assoc = {name:{b:dict(rows=len(x), pearson=correlation(x,y) if len(set(x))>1 and len(set(y))>1 else None)
                   for b,(x,y) in data.items()} for name,data in pairs.items()}
    profiles = {m:{g:{k:stats(v) for k,v in by.items()} for g,by in d.items()} for m,d in groups.items()}
    buildings = {b:{m:stats(features[m][b]) for m in STREAMS} | {
        "electricity_kwh_per_reported_sqm": math.fsum(v for v in features["electricity"][b] if v is not None)/area[b]}
        for b in cohort}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"eda.json").write_text(json.dumps(dict(overall=overall, profiles=profiles, buildings=buildings,
        weather=assoc, complete_hours=len(complete), peak_label=peak_label, peak_kw=peak, intensity=intensity),
        indent=2,allow_nan=False),encoding="utf-8")
    plot_profiles({m:d["hour"] for m,d in profiles.items()})
    public = dict(overall=overall, intensity=intensity, peak_kw=peak, complete=len(complete),
                  hourly={m:min(d["hour"],key=lambda k:d["hour"][k]["mean"])+"–"+
                          max(d["hour"],key=lambda k:d["hour"][k]["mean"]) for m,d in profiles.items()},
                  weekday_max={m:max(d["weekday"],key=lambda k:d["weekday"][k]["mean"]) for m,d in profiles.items()},
                  month_max={m:max(d["month"],key=lambda k:d["month"][k]["mean"]) for m,d in profiles.items()},
                  season_max={m:max(d["season"],key=lambda k:d["season"][k]["mean"]) for m,d in profiles.items()},
                  building_total_range={m:[min(d[m]["total"] for d in buildings.values()),max(d[m]["total"] for d in buildings.values())] for m in STREAMS},
                  weather={m:dict(pairs=sum(x["rows"] for x in d.values()),
                    min_r=min(x["pearson"] for x in d.values() if x["pearson"] is not None),
                    max_r=max(x["pearson"] for x in d.values() if x["pearson"] is not None))
                    for m,d in assoc.items()})
    print(json.dumps(public))
    print("PASS: 2016 keys and coverage, locked cohort, input fingerprints and independent SQL KPI checks")


if __name__ == "__main__":
    main()
