import csv, json, hashlib
from pathlib import Path
from datetime import datetime
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/profiling/profile.json"
result = {"files": {}}
meta_ids, meta_sites, uses, weather_sites = Counter(), Counter(), Counter(), Counter()
site_times = Counter()
for name in ("electricity", "chilledwater", "metadata", "weather"):
    path = ROOT / "data/raw" / (name + ".csv")
    before = (path.stat().st_size, path.stat().st_mtime_ns)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        header = next(reader)
        types = [set() for _ in header]
        timestamps, bad_time, rows, malformed = [], 0, 0, 0
        min_time = max_time = None
        for row in reader:
            rows += 1
            if len(row) != len(header):
                malformed += 1
                continue
            if rows <= 1000:
                for i, value in enumerate(row):
                    if not value.strip(): continue
                    try: float(value); kind = "numeric"
                    except ValueError: kind = "text"
                    types[i].add(kind)
            if "timestamp" in header:
                v = row[header.index("timestamp")]
                try:
                    t = datetime.fromisoformat(v)
                    min_time = t if min_time is None or t < min_time else min_time
                    max_time = t if max_time is None or t > max_time else max_time
                except ValueError: bad_time += 1
            if name == "metadata":
                meta_ids[row[header.index("building_id")]] += 1
                meta_sites[row[header.index("site_id")]] += 1
                uses[row[header.index("primaryspaceusage")]] += 1
            if name == "weather":
                site = row[header.index("site_id")]
                weather_sites[site] += 1
                site_times[(site, row[header.index("timestamp")])] += 1
    after = (path.stat().st_size, path.stat().st_mtime_ns)
    if before != after: raise RuntimeError("Input changed during profiling")
    result["files"][name] = {"bytes": before[0], "rows": rows, "columns": header,
        "column_count": len(header), "sample_type_first_1000_rows": {h: sorted(t) for h,t in zip(header,types)},
        "timestamp_min": str(min_time) if min_time else None,
        "timestamp_max": str(max_time) if max_time else None, "unparseable_timestamps": bad_time,
        "malformed_rows": malformed}
electricity = set(result["files"]["electricity"]["columns"][1:])
cooling = set(result["files"]["chilledwater"]["columns"][1:])
ids = set(meta_ids) - {""}
result["relationships"] = {
 "electricity_columns": len(electricity), "chilledwater_columns": len(cooling),
 "shared_buildings": len(electricity & cooling), "metadata_unique_buildings": len(ids),
 "metadata_duplicate_building_ids": {k:v for k,v in meta_ids.items() if k and v>1},
 "electricity_missing_metadata": sorted(electricity-ids), "chilledwater_missing_metadata": sorted(cooling-ids),
 "metadata_sites": dict(meta_sites), "building_uses": dict(uses), "weather_sites": dict(weather_sites),
 "metadata_sites_missing_weather": sorted(set(meta_sites)-set(weather_sites)),
 "weather_sites_missing_metadata": sorted(set(weather_sites)-set(meta_sites)),
 "weather_duplicate_site_timestamp_pairs": sum(v-1 for v in site_times.values() if v>1)}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps({"files":{k:{x:v[x] for x in ("rows","column_count","bytes","timestamp_min","timestamp_max","unparseable_timestamps","malformed_rows")} for k,v in result["files"].items()}, "relationships":{k:(len(v) if isinstance(v,list) else v) for k,v in result["relationships"].items()}},indent=2))

