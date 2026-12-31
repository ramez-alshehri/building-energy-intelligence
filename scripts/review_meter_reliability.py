"""Review 2016 electricity zero runs without locking a cohort."""
import csv
import json
import math
from collections import Counter, defaultdict
from itertools import groupby

from select_buildings import (HOURS, N, ROOT, YEAR, choose, classify,
                              development_rows, measure)


LIMITS = (168, 336, 720, 1440)
RECOMMENDED = 720
WINDOW = 168
CLASSES = ("missing", "positive", "zero", "negative", "nonnumeric", "nonfinite")


def zero_runs(values):
    start = 0
    for kind, group in groupby(values):
        end = start + sum(1 for _ in group)
        if kind == 2:
            yield start, end
        start = end


def scan(meter, ids, retain):
    classes = {building: bytearray() for building in ids}
    readings = {building: [] for building in retain}
    with (ROOT / "data/raw" / (meter + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader)
        if header[0] != "timestamp" or len(set(header)) != len(header):
            raise ValueError("Invalid meter header")
        columns = [(header.index(building), building) for building in sorted(ids)]
        for hour, row in zip(HOURS, development_rows(reader), strict=True):
            if row[0] != hour or len(row) != len(header):
                raise ValueError("Invalid nominal hour grid")
            for index, building in columns:
                value = row[index]
                kind = classify(value)
                classes[building].append(kind)
                if building in readings:
                    readings[building].append(float(value) if kind in (1, 2, 3) else None)
    return classes, readings


def window(values, readings, start, end):
    counts = Counter(values[start:end])
    finite = [value for value in readings[start:end] if value is not None]
    return dict(hours=end-start, counts={name: counts[i] for i, name in enumerate(CLASSES)},
                finite_energy_kwh=math.fsum(finite) if finite else None)


def investigate(building, electric, cooling, electricity, chilled, metadata):
    monthly = defaultdict(Counter)
    for hour, kind in zip(HOURS, electric, strict=True):
        monthly[hour[:7]][CLASSES[kind]] += 1
    monthly = {month: {name: counts[name] for name in CLASSES} for month, counts in monthly.items()}
    assert sum(sum(counts.values()) for counts in monthly.values()) == N
    spans = []
    for start, end in zero_runs(electric):
        if end - start <= 24:
            continue
        spans.append(dict(first=HOURS[start], last=HOURS[end-1], hours=end-start,
                          before=window(electric, electricity, max(0, start-WINDOW), start),
                          after=window(electric, electricity, end, min(N, end+WINDOW)),
                          chilled_during=window(cooling, chilled, start, end)))
    return dict(building=building, annual_zero_percent=100 * electric.count(2) / N,
                longest=max(span["hours"] for span in spans), sustained=spans,
                monthly=monthly, metadata=metadata)


def compare(longest, base):
    outcomes = {}
    for limit in LIMITS:
        excluded = {building for building, hours in longest.items() if hours > limit}
        groups = defaultdict(list)
        for building, row in base.items():
            if building not in excluded:
                groups[row["site"], row["use"]].append(row)
        key, proposal = choose(groups)
        leading = min(groups, key=lambda pair: (-len(groups[pair]), pair)) if groups else None
        outcomes[limit] = dict(excluded_shared=len(excluded), excluded_base=len(excluded & base.keys()),
                               remaining=sum(map(len, groups.values())), group=key or leading,
                               largest=len(groups[key or leading]) if groups else 0,
                               bull_education=len(groups.get(("Bull", "Education"), [])),
                               feasible=bool(proposal), proposal=[r["building"] for r in proposal])
    return outcomes


def test():
    assert list(zero_runs([2, 2, 0, 2, 1, 2])) == [(0, 2), (3, 4), (5, 6)]
    counts = window([0, 2, 1], [None, 0.0, 3.0], 0, 3)
    assert counts["counts"]["missing"] == 1 and counts["finite_energy_kwh"] == 3
    assert window([0], [None], 0, 1)["finite_energy_kwh"] is None
    outcome = compare({"exact": 720, "above": 721}, {})
    assert outcome[720]["excluded_shared"] == 1 and outcome[1440]["excluded_shared"] == 0


def main():
    test()
    directory = ROOT / "artifacts/selection"
    source = json.loads((directory / "selection.json").read_text(encoding="utf-8"))
    shared = json.loads((ROOT / "artifacts/quality/buildings.json").read_text(encoding="utf-8"))
    assert source["year"] == int(YEAR) and source["nominal_hours"] == N
    candidates = source["candidates"]
    base = {building: row for building, row in candidates.items() if 100 * row["joint"] >= 90*N}
    longest = {building: row["electricity"]["longest_zero"] for building, row in candidates.items()}
    flagged = {building for building in source["proposed_buildings"] if longest[building] > 720}
    assert len(flagged) == 3 and longest.keys() <= shared.keys()
    electric, electricity = scan("electricity", (shared.keys()-longest.keys()) | flagged, flagged)
    cooling, chilled = scan("chilledwater", flagged, flagged)
    for building, values in electric.items():
        prior = shared[building]["years"][YEAR]["electricity"]
        actual = measure(values)
        assert all(actual[key] == prior[key] for key in ("finite", "positive", "negative", "invalid"))
        hours = max((end-start for start, end in zero_runs(values)), default=0)
        if building in longest:
            assert hours == longest[building]
        longest[building] = hours
    assert longest.keys() == shared.keys()
    for building, values in cooling.items():
        prior = shared[building]["years"][YEAR]["chilledwater"]
        actual = measure(values)
        assert all(actual[key] == prior[key] for key in ("finite", "positive", "negative", "invalid"))
    with (ROOT / "data/raw/metadata.csv").open(encoding="utf-8-sig", newline="") as stream:
        metadata = {row["building_id"]: row for row in csv.DictReader(stream)
                    if row["building_id"] in flagged}
    assert metadata.keys() == flagged
    details = [investigate(b, electric[b], cooling[b], electricity[b], chilled[b], metadata[b])
               for b in sorted(flagged)]
    outcomes = compare(longest, base)
    assert all(row["remaining"] == len(base)-row["excluded_base"] for row in outcomes.values())
    assert all(outcomes[a]["remaining"] <= outcomes[b]["remaining"] for a,b in zip(LIMITS, LIMITS[1:]))
    proposal = outcomes[RECOMMENDED]["proposal"]
    assert len(proposal) == len(set(proposal)) and 10 <= len(proposal) <= 20
    assert all(longest[b] <= RECOMMENDED and b in base for b in proposal)
    assert compare(dict(reversed(list(longest.items()))), dict(reversed(list(base.items())))) == outcomes
    result = dict(year=int(YEAR), revision=source["revision"], shared=len(shared),
                  reused=len(candidates), new_zero_run_metrics=len(shared)-len(candidates),
                  base_eligible=len(base), flagged=details, longest_by_building=longest,
                  thresholds=outcomes, recommended_hours=RECOMMENDED, status="proposal_pending_review")
    (directory / "meter_reliability.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    public = {limit: {key: value for key, value in row.items() if key != "proposal"} |
              {"proposed_size": len(row["proposal"])} for limit, row in outcomes.items()}
    print(json.dumps(dict(shared=len(shared), reused=len(candidates), thresholds=public,
                          proposed_replacements=len(set(proposal)-set(source["proposed_buildings"])),
                          revised_longest=max(longest[b] for b in proposal)), indent=2))
    print("PASS: fixtures, audit reconciliation, 541-building scope, monotonicity and deterministic ranking")


if __name__ == "__main__":
    main()
