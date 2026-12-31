"""Build separate meter-only and owner-authorized nominal weather pathways."""
import csv
import hashlib
import json
from collections import Counter
from contextlib import ExitStack
from datetime import datetime

from download_data import MANIFEST, REVISION, verify
from prepare_data import OUTPUT, SELECTION, canonical

DEST = OUTPUT / "analytical"
VALIDATION_START = "2016-10-01 00:00:00"
DST_LABELS = {
    "2016-03-13 02:00:00": "potential_invalid_wall_time",
    "2016-11-06 01:00:00": "potential_ambiguous_wall_time",
    "2017-03-12 02:00:00": "potential_invalid_wall_time",
    "2017-11-05 01:00:00": "potential_ambiguous_wall_time",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dst(site, label):
    return DST_LABELS.get(label, "unflagged") if site == "Bull" else "unflagged"


def fold(label):
    if label.startswith("2016-"):
        return "train" if label < VALIDATION_START else "validation"
    if label.startswith("2017-"):
        return "holdout"
    raise ValueError("Unexpected year")


def insert_unique(index, key, value):
    if key in index:
        raise ValueError("Duplicate join key")
    index[key] = value


def missing(value):
    """Published empty and NaN markers remain verbatim in output."""
    return value.strip().casefold() in {"", "nan"}


def match_weather(index, site, label, fields):
    weather = index.get((site, label))
    status = dst(site, label)
    found = weather is not None
    eligible = found and status == "unflagged"
    values = [weather[key] for key in fields] if found else [""] * len(fields)
    return status, found, eligible, values


def check_exclusion_counts(metrics, expected):
    excluded = (metrics["dst_building_hours"] + metrics["missing_weather_join"]
                - metrics["dst_missing_weather_overlap"])
    if metrics["rows"] != expected or metrics["eligible"] + excluded != expected:
        raise ValueError("Unexpected join cardinality or exclusion counts")


def self_test():
    check_exclusion_counts(Counter(rows=2, eligible=1, dst_building_hours=1,
                                  missing_weather_join=1, dst_missing_weather_overlap=1), 2)
    for label, expected in DST_LABELS.items():
        assert dst("Bull", label) == expected
        assert dst("Other", label) == "unflagged"
        _, found, eligible, _ = match_weather({("Bull", label): {"temp": "0"}}, "Bull", label, ["temp"])
        assert found and not eligible
    label = "2016-09-30 23:00:00"
    rows = {("Bull", label): {"temp": "NaN", "wind": "0"}}
    assert match_weather(rows, "Bull", label, ["temp", "wind"]) == ("unflagged", True, True, ["NaN", "0"])
    assert match_weather(rows, "Other", label, ["temp"]) == ("unflagged", False, False, [""])
    assert missing(" NaN ") and missing("") and not missing("0")
    assert fold(label) == "train" and fold(VALIDATION_START) == "validation" and fold("2017-01-01") == "holdout"
    try:
        insert_unique(rows, ("Bull", label), {})
    except ValueError:
        pass
    else:
        raise AssertionError("Duplicate key accepted")
    print("PASS: DST edges, exact site/time matching, missing markers, split boundaries and duplicate rejection")


def partition(name, year, metadata, expected, temporary):
    metrics, affected, weather_missing, eligible_missing = Counter(), Counter(), Counter(), Counter()
    index, seen = {}, set()
    with (OUTPUT / f"weather_native_{year}.csv").open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = [field for field in reader.fieldnames if field not in ("site_id", "timestamp")]
        for weather in reader:
            key = weather["site_id"], weather["timestamp"]
            if not key[1].startswith(f"{year}-"):
                raise ValueError("Weather partition year mismatch")
            insert_unique(index, key, weather)
    metrics["dst_weather_site_hours"] = sum(dst(*key) != "unflagged" for key in index)

    with ExitStack() as stack:
        source = stack.enter_context((OUTPUT / f"{name}.csv").open(newline="", encoding="utf-8"))
        reader = csv.DictReader(source, strict=True)
        baseline_fields = reader.fieldnames + ["site_id", "fold", "nominal_hour", "nominal_weekday",
                                               "dst_status", "source_revision"]
        joined_fields = baseline_fields + ["weather_matched", "weather_time_eligible",
                                           "weather_source_timestamp"] + fields
        writers = {}
        for kind, header in (("meter_only", baseline_fields), ("weather_nominal", joined_fields),
                             ("weather_time_eligible", joined_fields)):
            path = DEST / f"{name}_{kind}.csv.part"
            temporary.append(path)
            output = stack.enter_context(path.open("w", newline="", encoding="utf-8"))
            writers[kind] = csv.writer(output, lineterminator="\n")
            writers[kind].writerow(header)
        for row in reader:
            building, label = row["building_id"], row["nominal_timestamp"]
            if building not in metadata or not label.startswith(f"{year}-") or (building, label) in seen:
                raise ValueError("Invalid or duplicate building-hour key")
            seen.add((building, label))
            site = metadata[building]
            status, found, eligible, values = match_weather(index, site, label, fields)
            nominal = datetime.fromisoformat(label)
            split = fold(label)
            baseline = [row[k] for k in reader.fieldnames] + [
                site, split, nominal.hour, nominal.weekday(), status, REVISION]
            joined = baseline + [int(found), int(eligible), label if found else ""] + values
            writers["meter_only"].writerow(baseline)
            writers["weather_nominal"].writerow(joined)
            metrics["rows"] += 1
            metrics[split] += 1
            metrics["missing_weather_join"] += not found
            if status != "unflagged":
                metrics["dst_building_hours"] += 1
                affected[label] += 1
                metrics["dst_missing_weather_overlap"] += not found
            if found:
                weather_missing.update(key for key, value in zip(fields, values) if missing(value))
            if eligible:
                writers["weather_time_eligible"].writerow(joined)
                metrics["eligible"] += 1
                metrics["eligible_" + split] += 1
                eligible_missing.update(key for key, value in zip(fields, values) if missing(value))
    check_exclusion_counts(metrics, expected)
    if metrics["dst_building_hours"] != 2 * len(metadata):
        raise ValueError("Unexpected DST diagnostic coverage in the Bull meter grid")
    return dict(counts=dict(metrics), dst_building_hours_by_label=affected,
                missing_among_matched={k: weather_missing[k] for k in fields},
                missing_among_eligible={k: eligible_missing[k] for k in fields},
                native_weather_site_hours=len(index),
                dst_weather_labels=sorted(label for site, label in index if dst(site,label) != "unflagged"))


def main():
    self_test()
    receipt = json.loads((OUTPUT / "validation.json").read_text(encoding="utf-8"))
    lock_path = SELECTION / "locked_cohort.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if (lock["revision"] != REVISION or receipt["revision"] != REVISION or
            digest(lock_path) != receipt["cohort_sha256"]):
        raise ValueError("Cohort or provenance mismatch")
    for filename, sha in receipt["files_sha256"].items():
        if digest(OUTPUT / filename) != sha:
            raise ValueError(f"Preparation hash mismatch: {filename}")
    for name, _, size, sha in MANIFEST:
        verify(OUTPUT.parent.parent / "raw" / name, size, sha)
    with (OUTPUT / "cohort_metadata.csv").open(newline="", encoding="utf-8") as stream:
        metadata = {}
        for row in csv.DictReader(stream):
            insert_unique(metadata, row["building_id"], row["site_id"])
    if len(metadata) != 20 or set(metadata) != set(lock["ranked_building_ids"]) or set(metadata.values()) != {"Bull"}:
        raise ValueError("Locked cohort mismatch")
    DEST.mkdir(exist_ok=True)
    temporary = []
    result = {name: partition(name, year, metadata, receipt["meters"][name]["rows"], temporary)
              for name, year in (("development", 2016), ("holdout", 2017))}
    result.update(cohort_sha256=receipt["cohort_sha256"], revision=REVISION,
                  validation_start=VALIDATION_START, physical_alignment="unverified",
                  hashes={p.name.removesuffix(".part"): digest(p) for p in temporary})
    for path in temporary:
        path.replace(path.with_suffix(""))
    pending = DEST / "validation.json.part"
    pending.write_bytes(canonical(result))
    pending.replace(DEST / "validation.json")
    print(canonical(result).decode("utf-8"))


if __name__ == "__main__":
    main()
