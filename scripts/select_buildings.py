"""Reproduce the BDG2 cohort proposal using 2016 evidence only."""
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from itertools import takewhile
from statistics import median

from audit_data_quality import GRID, ROOT, classify
from download_data import MANIFEST, REVISION, verify

YEAR = "2016"
HOURS = sorted(key.isoformat(sep=" ") for key in GRID[int(YEAR)])
N = len(HOURS)
METERS = ("electricity", "chilledwater")
LIMITS = (24, 168, 720)


def eligible_meter(record):
    return (100 * record["finite"] >= 95 * N and
            record["positive"] > 0 and record["negative"] == record["invalid"] == 0)


def measure(values):
    counts = Counter(values)
    longest = active = 0
    runs = dict.fromkeys(LIMITS, 0)
    for value in (*values, 255):
        if value == 2:
            active += 1
            longest = max(longest, active)
        elif active:
            for limit in LIMITS:
                runs[limit] += active > limit
            active = 0
    return dict(finite=counts[1] + counts[2] + counts[3], positive=counts[1],
                negative=counts[3], invalid=counts[4] + counts[5],
                positive_percent=100 * counts[1] / len(values),
                longest_zero=longest, zero_runs_over_hours=runs)


def overlap(left, right):
    return sum(1 <= a <= 3 and 1 <= b <= 3 for a, b in zip(left, right, strict=True))


def development_rows(reader):
    return takewhile(lambda row: row[0].startswith(YEAR + "-"), reader)


def read_meter(name, candidates):
    values = {building: bytearray() for building in candidates}
    with (ROOT / "data/raw" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        header = next(reader)
        if header[0] != "timestamp" or len(set(header)) != len(header):
            raise ValueError(f"Invalid header in {name}")
        index = {value: i for i, value in enumerate(header)}
        columns = [(index[building], series) for building, series in values.items()]
        for hour, row in zip(HOURS, development_rows(reader), strict=True):
            if row[0] != hour or len(row) != len(header):
                raise ValueError(f"Invalid 2016 grid in {name}")
            for i, series in columns:
                series.append(classify(row[i]))
    return values


def choose(groups):
    viable = [(key, records) for key, records in groups.items() if len(records) >= 10]
    if not viable:
        return None, []
    key, records = min(viable, key=lambda group: (
        -len(group[1]), -median(r["joint"] for r in group[1]), *group[0]))
    return key, sorted(records, key=lambda r: (
        -r["joint"], -min(r[m]["finite"] for m in METERS), r["building"]))[:20]


def test():
    assert N == 8784
    assert not eligible_meter(dict(finite=N, positive=0, negative=0, invalid=0))
    assert eligible_meter(dict(finite=8345, positive=1, negative=0, invalid=0))
    assert not eligible_meter(dict(finite=8344, positive=1, negative=0, invalid=0))
    assert overlap([1, 2, 0, 4], [0, 2, 1, 1]) == 1
    values = [2] * 24 + [0] + [2] * 169 + [1] + [2] * 721
    assert measure(values)["zero_runs_over_hours"] == {24: 2, 168: 2, 720: 1}
    assert measure(values)["longest_zero"] == 721
    rows = [["2016-01-01", "1"], ["2017-01-01", "999"]]
    assert list(development_rows(iter(rows))) == list(development_rows(iter(rows[:1])))
    records = [dict(building=str(i), joint=N, electricity={"finite": N},
                    chilledwater={"finite": N}) for i in range(12)]
    groups = {("B", "Office"): records, ("A", "Office"): records[::-1]}
    assert choose(groups) == choose(dict(reversed(list(groups.items()))))
    assert choose(groups)[0] == ("A", "Office")
    assert choose({("A", "Office"): records[:9]}) == (None, [])
    print("PASS: thresholds, all-zero rejection, overlap, zero runs, tie ordering and holdout exclusion")


def main():
    test()
    if sys.argv[1:] == ["--self-test"]:
        return
    directory = ROOT / "artifacts/quality"
    audit, buildings, sites = [
        json.loads((directory / (name + ".json")).read_text(encoding="utf-8"))
        for name in ("audit", "buildings", "sites")]
    if audit["revision"] != REVISION:
        raise ValueError("Audit revision differs from pinned manifest")
    for name, _, size, digest in MANIFEST:
        if audit["integrity"][name] != dict(bytes=size, sha256=digest):
            raise ValueError(f"Audit provenance differs for {name}")
        verify(ROOT / "data/raw" / name, size, digest)
    with (ROOT / "data/raw/metadata.csv").open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        metadata = {}
        for row in reader:
            building = row["building_id"]
            if building in metadata:
                raise ValueError("Duplicate metadata building ID")
            metadata[building] = row
    candidates, exclusions = {}, Counter()
    for building, record in buildings.items():
        row = metadata[building]
        site, use, zone = (row[key].strip() for key in ("site_id", "primaryspaceusage", "timezone"))
        area_ok = classify(row["sqm"]) == 1
        prior = record["metadata"]
        if (site, zone, bool(use), area_ok) != (
                prior["site"], prior["timezone"], prior["primary_use_available"],
                prior["area"]["sqm"] == "positive"):
            raise ValueError("Building audit metadata does not match raw metadata")
        weather = sites.get(site, {}).get(YEAR, {})
        air = weather.get("air_nominal", 0)
        if site and (weather.get("expected") != N or
                     weather != record["years"][YEAR]["weather"] or not 0 <= air <= N):
            raise ValueError("Building and site weather audit evidence disagrees")
        meter_ok = all(eligible_meter(record["years"][YEAR][name]) for name in METERS)
        if not (site and use and zone and area_ok):
            exclusions["metadata"] += 1
        elif 100 * air < 95 * N:
            exclusions["weather"] += 1
        elif not meter_ok:
            exclusions["individual_meter"] += 1
        else:
            candidates[building] = dict(building=building, site=site, use=use, timezone=zone,
                                        sqm=float(row["sqm"]), air_hours=air)

    meter_values = {name: read_meter(name, candidates) for name in METERS}
    groups = defaultdict(list)
    for building, result in candidates.items():
        for name in METERS:
            measured = measure(meter_values[name][building])
            prior = buildings[building]["years"][YEAR][name]
            if any(measured[key] != prior[key] for key in ("finite", "positive", "negative", "invalid")):
                raise ValueError("Meter audit disagrees with the pinned 2016 observations")
            result[name] = measured
        result["joint"] = overlap(*(meter_values[name][building] for name in METERS))
        if 100 * result["joint"] < 90 * N:
            exclusions["joint_meter"] += 1
        else:
            groups[result["site"], result["use"]].append(result)
    key, proposal = choose(groups)
    output = ROOT / "artifacts/selection"
    output.mkdir(parents=True, exist_ok=True)
    details = dict(revision=REVISION, year=int(YEAR), nominal_hours=N, status="proposal",
                   group=key, exclusions=exclusions, candidates=candidates,
                   proposed_buildings=[record["building"] for record in proposal])
    (output / "selection.json").write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(shared=len(buildings), eligible=sum(map(len, groups.values())),
                          largest_groups=sorted(map(len, groups.values()), reverse=True)[:8],
                          group=key, selected=len(proposal), exclusions=exclusions,
                          minimum_joint=min((r["joint"] for r in proposal), default=None),
                          sustained={m: dict(
                              max_run=max((r[m]["longest_zero"] for r in proposal), default=0),
                              buildings_over_720=sum(r[m]["longest_zero"] > 720 for r in proposal),
                              runs={n:sum(r[m]["zero_runs_over_hours"][n] for r in proposal) for n in LIMITS})
                                     for m in METERS}), indent=2))


if __name__ == "__main__":
    main()
