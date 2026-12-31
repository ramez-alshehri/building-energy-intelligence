"""Lock the approved 2016 cohort and prepare separate, nominal-time tables."""
import csv
import hashlib
import json
import math
from collections import Counter
from contextlib import ExitStack
from itertools import zip_longest

from audit_data_quality import GRID
from download_data import MANIFEST, REVISION, verify
from review_meter_reliability import compare, zero_runs
from select_buildings import ROOT, N, METERS, classify, eligible_meter, measure, overlap

SELECTION = ROOT / "artifacts/selection"
OUTPUT = ROOT / "data/processed" / "batch02"
LIMIT = 720
FLAGS = ("missing", "positive", "zero", "negative", "nonnumeric", "nonfinite")
WEATHER_YEAR = {key.isoformat(sep=" "): year for year, keys in GRID.items() for key in keys}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode("utf-8")


def write_lock(path, value):
    payload = canonical(value)
    if path.exists():
        if path.read_bytes() != payload:
            raise ValueError("Existing cohort lock differs")
    else:
        with path.open("xb") as stream:
            stream.write(payload)
    return hashlib.sha256(payload).hexdigest()


def approved_ranking():
    proposal = json.loads((SELECTION / "selection.json").read_text(encoding="utf-8"))
    review = json.loads((SELECTION / "meter_reliability.json").read_text(encoding="utf-8"))
    if proposal["year"] != 2016 or review["year"] != 2016 or proposal["nominal_hours"] != N:
        raise ValueError("Selection evidence is outside the development period")
    if proposal["revision"] != REVISION or review["revision"] != REVISION:
        raise ValueError("Selection evidence revision mismatch")
    longest = review["longest_by_building"]
    base = {b: row for b, row in proposal["candidates"].items() if 100 * row["joint"] >= 90*N}
    ranked = compare(longest, base)[LIMIT]
    reversed_rank = compare(dict(reversed(list(longest.items()))),
                            dict(reversed(list(base.items()))))[LIMIT]
    approved = review["thresholds"][str(LIMIT)]["proposal"]
    if (len(longest) != 541 or len(base) != 377 or ranked != reversed_rank or
            ranked["proposal"] != approved or len(set(approved)) != 20 or
            ranked["group"] != ("Bull", "Education")):
        raise ValueError("Reproduced ranking differs from the approved proposal")
    return approved, base, longest


def open_reader(stack, name):
    stream = stack.enter_context((ROOT / "data/raw" / (name + ".csv")).open(
        encoding="utf-8-sig", newline=""))
    return csv.reader(stream, strict=True)


def open_writer(stack, name, header):
    stream = stack.enter_context((OUTPUT / (name + ".csv.part")).open(
        "w", encoding="utf-8", newline=""))
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    return writer


def verify_development(ids, observed, evidence, longest, metadata, weather_air):
    for b in ids:
        detail, row = evidence[b], metadata[b]
        sqm = float(row["sqm"])
        if (not math.isfinite(sqm) or sqm <= 0 or sqm != detail["sqm"] or
                not row["timezone"].strip() or row["timezone"] != detail["timezone"] or
                row["site_id"] != detail["site"] or row["primaryspaceusage"] != detail["use"] or
                100 * weather_air < 95*N or weather_air != detail["air_hours"]):
            raise ValueError("Approved metadata or weather criteria failed")
        paired = overlap(*(observed[m][b] for m in METERS))
        if 100 * paired < 90*N or paired != detail["joint"]:
            raise ValueError("Approved joint coverage criterion failed")
        for meter in METERS:
            measured = measure(observed[meter][b])
            if not eligible_meter(measured) or any(
                measured[key] != detail[meter][key] for key in ("finite", "positive", "negative", "invalid")
            ):
                raise ValueError("Approved individual meter criteria failed")
        run = max((end-start for start, end in zero_runs(observed["electricity"][b])), default=0)
        if run > LIMIT or run != longest[b]:
            raise ValueError("Approved electricity zero-run criterion failed")


def read_metadata(ids):
    with (ROOT / "data/raw/metadata.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = [r for r in csv.DictReader(stream, strict=True) if r["building_id"] in ids]
    unique = {r["building_id"]: r for r in rows}
    if len(rows) != len(ids) or unique.keys() != set(ids):
        raise ValueError("Metadata cardinality failed")
    return unique


def prepare_weather():
    counts, air, keys = Counter(), Counter(), set()
    with ExitStack() as stack:
        reader = open_reader(stack, "weather")
        header = next(reader)
        timestamp, site, temperature = map(header.index, ("timestamp", "site_id", "airTemperature"))
        writers = {year: open_writer(stack, f"weather_native_{year}", header) for year in GRID}
        for row in reader:
            if row[site] != "Bull":
                continue
            label = row[timestamp]
            if label in keys or label not in WEATHER_YEAR or len(row) != len(header):
                raise ValueError("Invalid native weather key")
            keys.add(label)
            year = WEATHER_YEAR[label]
            counts[year] += 1
            air[year] += classify(row[temperature]) in (1, 2, 3)
            writers[year].writerow(row)
    return counts, air


def prepare_meters(ids, evidence, longest, metadata, weather_air):
    observed = {meter: {b: bytearray() for b in ids} for meter in METERS}
    counts, digest = {}, None
    with ExitStack() as stack:
        readers = [open_reader(stack, meter) for meter in METERS]
        headers = [next(reader) for reader in readers]
        if any(h[0] != "timestamp" or len(set(h)) != len(h) for h in headers):
            raise ValueError("Invalid meter headers")
        indexes = [[header.index(building) for building in ids] for header in headers]
        stream = zip_longest(*readers)
        for year, partition in ((2016, "development"), (2017, "holdout")):
            flags = {meter: Counter() for meter in METERS}
            expected = sorted(t.isoformat(sep=" ") for t in GRID[year])
            with ExitStack() as year_stack:
                writer = open_writer(year_stack, partition, (
                    "building_id", "nominal_timestamp", "electricity_kwh_raw",
                    "electricity_quality", "chilledwater_thermal_kwh_raw", "chilledwater_quality"))
                for label in expected:
                    rows = next(stream, None)
                    if rows is None or any(row is None or row[0] != label or
                                           len(row) != len(header) for row, header in zip(rows, headers)):
                        raise ValueError(f"Invalid meter grid in {year}")
                    for b, left, right in zip(ids, *indexes, strict=True):
                        values = rows[0][left], rows[1][right]
                        kinds = [classify(value) for value in values]
                        for meter, kind in zip(METERS, kinds, strict=True):
                            flags[meter][FLAGS[kind]] += 1
                            if year == 2016:
                                observed[meter][b].append(kind)
                        writer.writerow((b, label, values[0], FLAGS[kinds[0]], values[1], FLAGS[kinds[1]]))
            total = len(ids)*len(expected)
            if any(sum(counter.values()) != total for counter in flags.values()):
                raise ValueError("Meter observation reconciliation failed")
            counts[partition] = dict(rows=total, quality=flags)
            if year == 2016:
                verify_development(ids, observed, evidence, longest, metadata, weather_air)
                digest = write_lock(SELECTION / "locked_cohort.json", dict(
                    revision=REVISION, selection_year=2016, nominal_hours=N,
                    electricity_max_zero_run_hours=LIMIT, group=["Bull", "Education"],
                    ranked_building_ids=ids))
                print("PASS: 2016-only cohort locked, SHA-256 " + digest, flush=True)
        if next(stream, None) is not None:
            raise ValueError("Unexpected trailing meter rows")
    return counts, digest


def main():
    ids, evidence, longest = approved_ranking()
    for name, _, size, digest in MANIFEST:
        verify(ROOT / "data/raw" / name, size, digest)
    metadata = read_metadata(ids)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    weather, air = prepare_weather()
    counts, digest = prepare_meters(ids, evidence, longest, metadata, air[2016])
    with ExitStack() as stack:
        fields = ("building_id", "site_id", "primaryspaceusage", "sqm", "timezone")
        writer = open_writer(stack, "cohort_metadata", fields)
        writer.writerows([metadata[b][field] for field in fields] for b in ids)
    parts = ("development", "holdout", "cohort_metadata", "weather_native_2016", "weather_native_2017")
    hashes = {}
    for name in parts:
        path = OUTPUT / (name + ".csv.part")
        with path.open("rb") as stream:
            hashes[name + ".csv"] = hashlib.file_digest(stream, "sha256").hexdigest()
    receipt = dict(revision=REVISION, cohort_sha256=digest, meters=counts,
                   native_weather_rows=weather, native_weather_finite_air=air, files_sha256=hashes,
                   time_basis="offset-free source labels, physical alignment unresolved")
    for name in parts:
        (OUTPUT / (name + ".csv.part")).replace(OUTPUT / (name + ".csv"))
    temporary_receipt = OUTPUT / "validation.json.part"
    temporary_receipt.write_bytes(canonical(receipt))
    temporary_receipt.replace(OUTPUT / "validation.json")
    print(canonical(receipt).decode("utf-8"))


if __name__ == "__main__":
    main()
