"""Audit the pinned BDG2 CSVs without changing source observations."""
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from download_data import MANIFEST, REVISION, verify

ROOT = Path(__file__).resolve().parents[1]
YEARS = (2016, 2017)
HOUR = timedelta(hours=1)
CLASSES = ("missing", "positive", "zero", "negative", "nonnumeric", "nonfinite")
FIELDS = ("airTemperature", "cloudCoverage", "dewTemperature", "precipDepth1HR",
          "precipDepth6HR", "seaLvlPressure", "windDirection", "windSpeed")
GRID = {year: {datetime(year, 1, 1) + i * HOUR
               for i in range((datetime(year + 1, 1, 1) - datetime(year, 1, 1)).days * 24)}
        for year in YEARS}
NOMINAL = set.union(*GRID.values())


def classify(value):
    token = value.strip()
    if token.lower() in {"", "nan"}:
        return 0
    try:
        number = float(token)
    except ValueError:
        return 4
    if not math.isfinite(number):
        return 5
    return 2 if number == 0 else (1 if number > 0 else 3)


def timestamp(value):
    try:
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo is None else None
    except ValueError:
        return None


def coverage(keys, year):
    expected = GRID[year]
    actual = {key for key in keys if key.year == year}
    matched = len(expected & actual)
    return dict(expected=len(expected), present=matched,
                missing=len(expected - actual), unexpected=len(actual - expected),
                percent=100 * matched / len(expected))


class Runs:
    def __init__(self):
        self.active = 0
        self.longest = 0
        self.over_24 = 0

    def finish(self):
        self.over_24 += self.active > 24
        self.active = 0

    def step(self, matches, consecutive):
        if not consecutive or not matches:
            self.finish()
        if matches:
            self.active += 1
            self.longest = max(self.longest, self.active)


def update_runs(runs, kind, consecutive):
    runs[0].step(kind == 0, consecutive)
    runs[1].step(kind == 2, consecutive)


def counts_dict(counts):
    total = sum(counts)
    finite = sum(counts[1:4])
    return dict(zip(CLASSES, counts), total=total, finite=finite,
                invalid=sum(counts[4:]), missing_percent=100 * counts[0] / total if total else None,
                zero_percent=100 * counts[2] / total if total else None,
                finite_percent=100 * finite / total if total else None)


def records(filename, structure):
    with (ROOT / "data/raw" / filename).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader)
        structure.update(rows=0, malformed_rows=0, duplicate_headers=len(header)-len(set(header)),
                         blank_headers=sum(not name.strip() for name in header))
        if structure["duplicate_headers"] or structure["blank_headers"]:
            raise ValueError(f"Ambiguous header in {filename}")
        yield header
        for row in reader:
            structure["rows"] += 1
            if len(row) == len(header):
                yield row
            else:
                structure["malformed_rows"] += 1
                yield None


def audit_meter(filename):
    structure = {}
    rows = records(filename, structure)
    header = next(rows)
    if header[0] != "timestamp":
        raise ValueError(f"Timestamp must be first in {filename}")
    width = len(header) - 1
    keys, time_issues = Counter(), Counter()
    issues_by_year = defaultdict(Counter)
    data = {year: [[0] * len(CLASSES) for _ in range(width)] for year in YEARS}
    annual = {year: [(Runs(), Runs()) for _ in range(width)] for year in YEARS}
    overall = [(Runs(), Runs()) for _ in range(width)]
    previous = None
    for row in rows:
        key = timestamp(row[0]) if row else None
        if key is None or key.year not in YEARS:
            time_issues["invalid" if row and key is None else "outside_years" if key else "malformed"] += 1
            previous = None
            continue
        year = key.year
        if previous is not None and key < previous:
            time_issues["out_of_order"] += 1
            issues_by_year[year]["out_of_order"] += 1
        keys[key] += 1
        consecutive = previous is not None and key - previous == HOUR and key in NOMINAL and previous in NOMINAL
        boundary = previous is not None and previous.year != year
        for i, value in enumerate(row[1:]):
            kind = classify(value)
            data[year][i][kind] += 1
            if key in NOMINAL:
                update_runs(overall[i], kind, consecutive)
                update_runs(annual[year][i], kind, consecutive and not boundary)
        previous = key

    def summarize(counts, runs):
        for pair in runs:
            for run in pair:
                run.finish()
        totals = counts_dict([sum(c[i] for c in counts) for i in range(len(CLASSES))])
        totals.update(entirely_missing_columns=sum(c[0] == sum(c) > 0 for c in counts),
                      longest_missing=max(pair[0].longest for pair in runs),
                      longest_zero=max(pair[1].longest for pair in runs),
                      zero_runs_over_24=sum(pair[1].over_24 for pair in runs))
        return totals

    by_year = {}
    for year in YEARS:
        summary = summarize(data[year], annual[year])
        summary.update(hourly_grid=coverage(keys, year), duplicate_timestamps=sum(
            n - 1 for key, n in keys.items() if key.year == year),
            out_of_order=issues_by_year[year]["out_of_order"])
        assert summary["total"] == width * sum(n for key, n in keys.items() if key.year == year)
        by_year[year] = summary
    assert sum(v["total"] for v in by_year.values()) + width * sum(time_issues[k] for k in
        ("invalid", "outside_years", "malformed")) == width * structure["rows"]
    combined = [[sum(data[y][i][j] for y in YEARS) for j in range(len(CLASSES))]
                for i in range(width)]
    return (dict(structure=structure, columns=width, time_issues=dict(time_issues),
                 by_year=by_year, overall=summarize(combined, overall)),
            keys, {name: {year: counts_dict(data[year][i]) for year in YEARS}
                   for i, name in enumerate(header[1:])})


def audit_metadata():
    structure, issues, buildings = {}, Counter(), {}
    zones = defaultdict(set)
    rows = records("metadata.csv", structure)
    header = next(rows)
    for values in rows:
        if values is None:
            continue
        row = dict(zip(header, values))
        building, site, zone = (row[k] for k in ("building_id", "site_id", "timezone"))
        for label, value, pattern in (("building_id", building, r"[A-Za-z0-9_]+"),
                                      ("site_id", site, r"[A-Za-z][A-Za-z0-9_]*")):
            if not value.strip():
                issues[label + "_missing"] += 1
            elif not re.fullmatch(pattern, value):
                issues[label + "_invalid_format"] += 1
        if building in buildings:
            issues["duplicate_building_id"] += 1
        if site and not building.startswith(site + "_"):
            issues["building_site_prefix_mismatch"] += 1
        if not zone.strip():
            issues["timezone_missing"] += 1
        elif site:
            zones[site].add(zone)
        area = {}
        for field in ("sqm", "sqft"):
            kind = classify(row[field])
            area[field] = CLASSES[kind]
            issues[field + "_" + CLASSES[kind]] += 1
        if area["sqm"] == area["sqft"] == "positive":
            issues["area_pairs_checked"] += 1
            sqm, sqft = float(row["sqm"]), float(row["sqft"])
            if abs(sqft - sqm / 0.09290304) / (sqm / 0.09290304) > 0.01:
                issues["area_pairs_over_1_percent"] += 1
        has_use = bool(row["primaryspaceusage"].strip())
        issues["primary_use_missing"] += not has_use
        if building:
            buildings[building] = dict(site=site, timezone=zone, area=area, primary_use_available=has_use)
    issues["sites_with_multiple_timezones"] = sum(len(values) > 1 for values in zones.values())
    unavailable = []
    transition_hours = {}
    for name in sorted(set.union(set(), *zones.values())):
        try:
            zone = ZoneInfo(name)
        except (ZoneInfoNotFoundError, ValueError):
            unavailable.append(name)
            continue
        transition_hours[name] = {year: sum(
            key.replace(tzinfo=zone, fold=0).utcoffset() !=
            key.replace(tzinfo=zone, fold=1).utcoffset() for key in GRID[year])
            for year in YEARS}
    return dict(structure=structure, issues=dict(issues), buildings=len(buildings),
                sites=len({row["site"] for row in buildings.values() if row["site"]}),
                declared_timezones=sorted(set.union(set(), *zones.values())),
                zones_unavailable=unavailable, dst_sensitive_wall_hours=transition_hours), buildings


def audit_weather(meter_keys):
    structure, issues = {}, Counter()
    keys, air_keys = defaultdict(Counter), defaultdict(set)
    fields = defaultdict(lambda: defaultdict(Counter))
    site_rows = Counter()
    rows = records("weather.csv", structure)
    header = next(rows)
    for values in rows:
        if values is None:
            continue
        row = dict(zip(header, values))
        site, key = row["site_id"], timestamp(row["timestamp"])
        issues["missing_site"] += not site.strip()
        if key is None or key.year not in YEARS:
            issues["invalid_timestamp" if key is None else "outside_years"] += 1
            continue
        keys[site][key] += 1
        site_rows[site, key.year] += 1
        for field in FIELDS:
            kind = classify(row[field])
            fields[key.year][field][kind] += 1
            if field == "airTemperature" and kind in (1, 2, 3):
                air_keys[site].add(key)
    sites = {}
    for site, observed in keys.items():
        sites[site] = {}
        for year in YEARS:
            details = coverage(observed, year)
            actual = {key for key in observed if key.year == year}
            details.update(rows=site_rows[site, year], duplicate_keys=sum(observed[k]-1 for k in actual),
                           air_nominal=coverage(air_keys[site], year)["present"])
            for meter, index in meter_keys.items():
                expected = {key for key in index if key.year == year}
                details[meter] = dict(meter_without_weather=len(expected-actual),
                                      weather_without_meter=len(actual-expected))
            sites[site][year] = details
    yearly = {year: {field: counts_dict([fields[year][field][i] for i in range(len(CLASSES))])
                     for field in FIELDS} for year in YEARS}
    for year in YEARS:
        assert all(row["total"] == sum(n for (_, y), n in site_rows.items() if y == year)
                   for row in yearly[year].values())
    assert sum(site_rows.values()) + structure["malformed_rows"] + issues["invalid_timestamp"] + issues["outside_years"] == structure["rows"]
    return dict(structure=structure, issues=dict(issues), variables=yearly), sites


def self_test():
    assert [classify(x) for x in ("", " NaN ", "2.5", "-0", "-2", "err", "inf", "1e999")] == [0, 0, 1, 2, 3, 4, 5, 5]
    assert timestamp("2016-01-01T00:00:00+00:00") is None and timestamp("bad") is None
    sample = {datetime(2016, 1, 1), datetime(2016, 1, 1, 0, 30)}
    summary = coverage(sample, 2016)
    assert (summary["expected"], summary["present"], summary["missing"], summary["unexpected"]) == (8784, 1, 8783, 1)
    assert summary["percent"] == 100 / 8784
    readings = counts_dict([1, 1, 1, 1, 0, 0])
    assert readings["total"] == 4 and readings["finite"] == 3 and readings["zero_percent"] == 25
    runs = Runs(), Runs()
    for i, kind in enumerate([0, 0, 1] + [2] * 25 + [2] * 24):
        update_runs(runs, kind, i not in {0, 28})
    for run in runs:
        run.finish()
    assert runs[0].longest == 2 and runs[1].longest == 25 and runs[1].over_24 == 1
    print("PASS: classification, parsing, grid coverage, denominators and consecutive runs", flush=True)


def main():
    self_test()
    if sys.argv[1:] == ["--self-test"]:
        return
    integrity, snapshots = {}, {}
    for name, _, size, digest in MANIFEST:
        path = ROOT / "data/raw" / name
        snapshots[path] = (path.stat().st_size, path.stat().st_mtime_ns)
        actual_size, actual_digest = verify(path, size, digest)
        integrity[name] = dict(bytes=actual_size, sha256=actual_digest)
    meters, keys, columns = {}, {}, {}
    for name in ("electricity", "chilledwater"):
        meters[name], keys[name], columns[name] = audit_meter(name + ".csv")
    metadata, buildings = audit_metadata()
    weather, sites = audit_weather(keys)
    shared = set(columns["electricity"]) & set(columns["chilledwater"])
    shared_details = {}
    for name in sorted(shared):
        details = buildings.get(name, {})
        shared_details[name] = dict(metadata=details or None, years={
            year: dict(electricity=columns["electricity"][name][year],
                       chilledwater=columns["chilledwater"][name][year],
                       weather=sites.get(details.get("site"), {}).get(year))
            for year in YEARS})
    alignment = {year: {
        meter: sum(key.year == year for key in set(keys[meter])-set(keys[other]))
        for meter, other in (("electricity", "chilledwater"), ("chilledwater", "electricity"))}
        for year in YEARS}
    report = dict(revision=REVISION, integrity=integrity, meters=meters, metadata=metadata,
                  weather=weather, meter_keys_without_other=alignment,
                  meter_columns_missing_metadata={meter: sorted(index.keys()-buildings.keys())
                                                  for meter, index in columns.items()},
                  metadata_sites_missing_weather=sorted({r["site"] for r in buildings.values()}-sites.keys()),
                  weather_sites_missing_metadata=sorted(sites.keys()-{r["site"] for r in buildings.values()}))
    for path, snapshot in snapshots.items():
        if (path.stat().st_size, path.stat().st_mtime_ns) != snapshot:
            raise RuntimeError(f"Raw file changed during audit: {path.name}")
    output = ROOT / "artifacts/quality"
    output.mkdir(parents=True, exist_ok=True)
    for filename, value in (("audit.json", report), ("buildings.json", shared_details), ("sites.json", sites)):
        (output / filename).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: four pinned hashes, observation reconciliation and {len(shared_details)} shared buildings")


if __name__ == "__main__":
    main()

