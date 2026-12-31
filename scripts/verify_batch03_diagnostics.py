"""Reconstruct frozen Batch 03 predictions for diagnostic verification only."""
import csv
import itertools
import json
import math
import platform
import sqlite3
import tempfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median

import analyze_batch03
import detect_batch03_anomalies
import model_batch03
from analyze_batch03 import ANALYTICAL, LOCK_HASH, OUT, ROOT, load, require, sha
from download_data import MANIFEST, verify

DEST = OUT / "diagnostic_verification"
MODELS = ("hour_of_week", "seasonal_naive", "meter_ridge", "weather_ridge")
REL = 1e-10
ABS = 1e-8
PERCENTILES = (0, .01, .05, .5, .95, .99, 1)
FIELDS = ("building_id", "nominal_timestamp", "partition", "observed_kwh", "predicted_kwh",
          "residual_kwh", "absolute_error_kwh", "squared_error_kwh2", "model_id",
          "native_eligible", "common_eligible", "eligibility_reason")


def reconcile(a, b, label):
    if isinstance(a, dict) and isinstance(b, dict):
        require(a.keys() == b.keys(), f"{label} keys differ")
        for k in a:
            reconcile(a[k], b[k], f"{label}.{k}")
    elif isinstance(a, list) and isinstance(b, list):
        require(len(a) == len(b), f"{label} lengths differ")
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            reconcile(x, y, f"{label}.{i}")
    elif isinstance(a, float) and isinstance(b, (int, float)):
        require(math.isclose(a, b, rel_tol=REL, abs_tol=ABS), f"{label} numeric mismatch")
    else:
        require(a == b, f"{label} mismatch")


def metrics(rows):
    n = len(rows)
    if not n:
        return dict(n=0, mae=None, rmse=None, wape=None)
    absolute = math.fsum(abs(r[3]) for r in rows)
    denominator = math.fsum(abs(r[1]) for r in rows)
    return dict(n=n, mae=absolute/n, rmse=math.sqrt(math.fsum(r[3]**2 for r in rows)/n),
                wape=100*absolute/denominator if denominator else None)


def quantiles(values):
    ordered = sorted(values)
    return {str(p): ordered[round(p*(len(ordered)-1))] for p in PERCENTILES}


def verify_frozen():
    freeze, model, validation, holdout = [
        load(p) for p in (model_batch03.FROZEN, model_batch03.MODEL,
                          OUT/"validation_metrics.json", detect_batch03_anomalies.HOLDOUT)]
    frozen_hash = sha(model_batch03.FROZEN)
    require(frozen_hash == holdout["freeze_sha256"] ==
            "7ee37b96e8f8030363a7de93a51efdb04394f482b6d9b7dea7e708058fd349ad",
            "Freeze fingerprint mismatch")
    require(sha(model_batch03.MODEL) == freeze["model_sha256"] and
            sha(OUT/"validation_metrics.json") == freeze["validation_sha256"] and
            sha(ANALYTICAL/"validation.json") == freeze["analytical_receipt_sha256"],
            "Frozen model, metrics or input configuration mismatch")
    paths = (ROOT/"MODELING_PROTOCOL.md", Path(model_batch03.__file__),
             Path(detect_batch03_anomalies.__file__), Path(analyze_batch03.__file__))
    require({p.name:sha(p) for p in paths} == freeze["code_sha256"], "Frozen preprocessing or policy code changed")
    require(sha(paths[0]) == model["protocol_sha256"], "Frozen preprocessing protocol mismatch")
    lock = ROOT/"artifacts/selection/locked_cohort.json"
    require(sha(lock)==freeze["cohort_sha256"]==LOCK_HASH, "Frozen cohort mismatch")
    require(model["selected"] == freeze["model_selection"] == holdout["choices"], "Frozen model selection changed")
    require(freeze["anomaly_model"]=="meter_ridge" and set(model["selected"].values())==
            {"meter_ridge","weather_ridge"}, "Unexpected frozen model identity")
    for fname, _, size, expected in MANIFEST:
        verify(ROOT/"data/raw"/fname,size,expected)
    # Verify both analytical partitions before any prediction call.
    for name in ("development","holdout"):
        analyze_batch03.verify_inputs(name)
    return freeze, frozen_hash, model["models"], validation, holdout


def reconstruct(name, fold, model, target_file):
    population = [r for r in model_batch03.partition(name) if r[2]==fold]
    scored = { (b,t):(y,temp,p,lag) for b,t,y,temp,p,lag in
               model_batch03.predict(population,model,fold,MODELS)}
    rows = defaultdict(list)
    common = defaultdict(list)
    by_building = defaultdict(list)
    counts = Counter()
    with target_file.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.writer(stream,lineterminator="\n")
        writer.writerow(FIELDS)
        for b,t,_,observed,temp in population:
            entry=scored.pop((b,t),None)
            present=entry is not None
            require(present==(observed is not None),"Frozen target eligibility differs")
            predictions={}
            if present:
                y,temp,predictions,lag=entry
                require(y==observed,"Frozen target differs")
                counts["meter"]+=1
                counts["common"]+=temp is not None
                counts["lag_available"]+=lag
            for model_id in MODELS:
                pred=predictions.get(model_id)
                native=present and pred is not None
                on_common=native and temp is not None
                require(native == (present and (model_id!="weather_ridge" or temp is not None)),
                        "Frozen model eligibility differs")
                residual=observed-pred if native else None
                reason="eligible" if native else "target_missing_or_invalid" if not present else "weather_ineligible"
                writer.writerow((b,str(t),fold,observed,pred,residual,
                                 abs(residual) if native else None,residual**2 if native else None,
                                 model_id,int(native),int(on_common),reason))
                if native:
                    record=(b,observed,pred,residual,t)
                    rows[model_id].append(record)
                    if on_common:
                        common[model_id].append(record)
                        by_building[b,model_id].append(record)
    require(not scored and len(population)==(44160 if fold=="validation" else 175200),
            "Nominal grid reconciliation failed")
    result=dict(coverage=dict(counts),
                scores={label:{m:metrics(dataset[m]) for m in MODELS}
                        for label,dataset in (("native",rows),("common",common))},
                building_common={b:{m:metrics(by_building[b,m]) for m in MODELS}
                                 for b in sorted({b for b,m in by_building})})
    require(len({v["n"] for v in result["scores"]["common"].values()})==1,"Unequal common population")
    return result, rows, common


def concentration(rows):
    worst=sorted(rows,key=lambda r:abs(r[3]),reverse=True)
    total=math.fsum(r[3]**2 for r in worst)
    top_n=math.ceil(len(rows)*.01)
    by_building=defaultdict(list)
    for b,y,p,r,t in rows:
        by_building[b].append(r**2)
    building_sse={b:math.fsum(r) for b,r in sorted(by_building.items())}
    shares=sorted(building_sse.values(),reverse=True)
    return dict(rows=len(rows), max_absolute_error=abs(worst[0][3]),
                residual_quantiles=quantiles([r[3] for r in rows]), total_squared_error=total,
                largest_1_percent_rows=top_n,
                largest_1_percent_share=math.fsum(r[3]**2 for r in worst[:top_n])/total if total else None,
                top_building_share=shares[0]/total if total else None,
                top_three_buildings_share=math.fsum(shares[:3])/total if total else None,
                building_squared_error=building_sse,
                extremes=[dict(building_id=b,nominal_timestamp=str(t),observed_kwh=y,predicted_kwh=p,residual_kwh=r)
                          for b,y,p,r,t in worst[:10]])


def source_check(cases, output):
    grouped=defaultdict(dict)
    for (b,label),actual in cases.items():
        grouped[label][b]=actual
    fields=("building_id","nominal_timestamp","source_electricity_raw","observed_kwh")
    raw=ROOT/"data/raw/electricity.csv"
    verified=0
    with raw.open(encoding="utf-8-sig",newline="") as src, output.open("w",encoding="utf-8",newline="") as dst:
        reader=csv.reader(src,strict=True)
        writer=csv.writer(dst,lineterminator="\n")
        writer.writerow(fields)
        header=next(reader)
        columns={b:header.index(b) for b,label in cases}
        for row in reader:
            if row[0] not in grouped:
                continue
            for b,actual in grouped.pop(row[0]).items():
                token=row[columns[b]]
                require(float(token)==actual,"Extreme differs from pinned raw reading")
                writer.writerow((b,row[0],token,actual))
                verified+=1
            if not grouped:
                break
    require(not grouped and verified==len(cases),"Extreme source coverage incomplete")
    return verified


def ordinal(t):
    return t.toordinal()*24+t.hour


def thresholds(rows):
    by=defaultdict(list)
    for b,y,p,r,t in rows:
        by[b].append(r)
    result={}
    for b,values in by.items():
        center=median(values)
        mad=median(abs(x-center) for x in values)
        distance=max(1.,4*1.4826*mad)
        result[b]=dict(center=center,distance=distance,lower=min(0.,center-distance),
                       upper=max(0.,center+distance),validation_rows=len(values))
    return result


def independent_episodes(rows, limits):
    by=defaultdict(list)
    for row in rows:
        b,_,_,r,t=row
        limit=limits[b]
        sign="positive" if r>limit["upper"] else "negative" if r<limit["lower"] else None
        if sign:
            by[b].append((sign,t,row))
    episodes=defaultdict(list)
    for b,values in by.items():
        # Consecutive same-sign flags have a constant hour minus running-index key.
        for _,group in itertools.groupby(enumerate(values),lambda item:
                                        (item[1][0], ordinal(item[1][1])-item[0])):
            flags=[entry for _,entry in group]
            if len(flags)>=3:
                episodes[b].append((flags[0][0],[row for _,_,row in flags]))
    return episodes


def anomaly(rows, limits, original, phase, episode_writer, flag_writer):
    grouped=independent_episodes(rows,limits)
    denominator=Counter(r[0] for r in rows)
    receipt={}; signed=defaultdict(Counter); by_excess=defaultdict(list); positive=[]
    for b in sorted(denominator):
        receipt[b]=[]
        for sign,values in grouped[b]:
            start=str(values[0][-1]); end=str(values[-1][-1]); n=len(values)
            excess=math.fsum(r[3] for r in values) if sign=="positive" else 0.
            receipt[b].append(dict(start=start,end=end,hours=n,sign=sign,excess_kwh=excess))
            signed[b][sign+"_hours"]+=n
            signed[b][sign+"_episodes"]+=1
            by_excess[b].append(excess)
            episode_writer.writerow((phase,b,start,end,sign,n,excess))
            for who,y,p,residual,t in values:
                flag_writer.writerow((phase,who,str(t),start,sign,residual,residual if sign=="positive" else 0.))
                if sign=="positive":
                    positive.append(residual)
    reconcile(receipt,original["episodes"],phase+" episodes")
    building={b:dict(evaluable=n,positive_hours=signed[b]["positive_hours"],
                    negative_hours=signed[b]["negative_hours"],positive_episodes=signed[b]["positive_episodes"],
                    negative_episodes=signed[b]["negative_episodes"],excess_kwh=math.fsum(by_excess[b]))
              for b,n in denominator.items()}
    reconcile(building,original["buildings"],phase+" building anomalies")
    total={k:sum(v[k] for v in building.values()) for k in next(iter(building.values()))}
    total["residual_quantiles"]=quantiles([row[3] for row in rows])
    reconcile(total,original["total"],phase+" anomalies")
    descending=sorted(positive,reverse=True)
    subset=math.ceil(len(positive)*.01)
    largest_buildings=sorted((v["excess_kwh"] for v in building.values()),reverse=True)
    excess=total["excess_kwh"]
    total.update(top_positive_hour_share=descending[0]/excess if excess else None,
                 top_one_percent_positive_rows=subset,
                 top_one_percent_positive_share=math.fsum(descending[:subset])/excess if excess else None,
                 top_building_share=largest_buildings[0]/excess if excess else None,
                 top_three_buildings_share=math.fsum(largest_buildings[:3])/excess if excess else None,
                 excess_by_building={b:v["excess_kwh"] for b,v in building.items()})
    return total


def tests():
    d=datetime(2016,10,1)
    from datetime import timedelta
    values=[("A",9,6,3,d+timedelta(hours=i)) for i in (0,1,3,4,5)]
    values += [("A",0,3,-3,d+timedelta(hours=i)) for i in (6,7,8)]
    values += [("B",9,6,3,d+timedelta(hours=i)) for i in (0,1)]
    r=independent_episodes(values,{"A":{"upper":2,"lower":-2},"B":{"upper":2,"lower":-2}})
    require([(sign,len(group)) for sign,group in r["A"]]==[("positive",3),("negative",3)] and
            "B" not in r,"Episode fixture failed")
    zeros=[("A",0,0,0,d)]
    require(thresholds(zeros)["A"]["distance"]==1 and metrics(zeros)["wape"] is None,
            "Zero-MAD or WAPE fixture failed")
    print("PASS: independent episode fixture, gaps, signs, building separation, zero MAD and zero WAPE denominator")


def main():
    require(not DEST.exists(),"A diagnostic reconstruction already exists")
    freeze, frozen_hash, model, original_val, original_hold=verify_frozen()
    print("PASS: model, preprocessing, cohort, anomaly freeze and source hashes before scoring",flush=True)
    tests()
    with tempfile.TemporaryDirectory(prefix="diagnostic_work_",dir=OUT) as work:
        temp=Path(work)/"release"
        temp.mkdir()
        details={}; cases={}; gate=None
        with (temp/"episodes.csv").open("w",encoding="utf-8",newline="") as es, (temp/"flagged_hours.csv").open("w",encoding="utf-8",newline="") as fs:
            ew=csv.writer(es,lineterminator="\n"); fw=csv.writer(fs,lineterminator="\n")
            ew.writerow(("partition","building_id","start_nominal","end_nominal","sign","hours","potential_excess_kwh"))
            fw.writerow(("partition","building_id","nominal_timestamp","episode_start_nominal","sign","residual_kwh","potential_excess_kwh"))
            for name,fold,official,anom_original in (
                    ("development","validation",original_val,load(OUT/"validation_anomalies.json")),
                    ("holdout","holdout",original_hold["model_metrics"],original_hold["anomalies"])):
                reconstructed,native,common=reconstruct(name,fold,model,temp/f"predictions_{fold}.csv")
                reconcile(reconstructed,official,fold+" metrics")
                if fold=="validation":
                    gate=thresholds(native[freeze["anomaly_model"]])
                    reconcile(gate,freeze["anomaly_limits"],"validation MAD thresholds")
                signals=anomaly(native[freeze["anomaly_model"]],gate,anom_original,fold,ew,fw)
                tails={label:{m:concentration(rows) for m,rows in population.items()}
                       for label,population in (("native",native),("common",common))}
                for population in tails.values():
                    for stats in population.values():
                        for case in stats["extremes"]:
                            cases[case["building_id"],case["nominal_timestamp"]]=case["observed_kwh"]
                details[fold]=dict(metrics=reconstructed,diagnostics=tails,anomalies=signals)
                print(f"PASS: {fold} metrics, thresholds or episodes and energy reconciliation",flush=True)
                del native,common
        verified=source_check(cases,temp/"extreme_source_readings.csv")
        require(sha(model_batch03.FROZEN)==frozen_hash and sha(model_batch03.MODEL)==freeze["model_sha256"],
                "Frozen evidence changed during diagnostic execution")
        result=dict(frozen_sha256=frozen_hash,cohort_sha256=LOCK_HASH,relative_tolerance=REL,
                    absolute_tolerance=ABS,raw_extreme_keys_verified=verified,
                    thresholds=gate,partitions=details,
                    python=platform.python_version(),sqlite=sqlite3.sqlite_version)
        (temp/"diagnostics.json").write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
        manifest={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(temp.iterdir())}
        (temp/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
        temp.replace(DEST)
    # Terminal summary excludes building IDs, source times and fitting data.
    report={p:dict(coverage=d["metrics"]["coverage"],
                   tail={m:{k:v[k] for k in ("max_absolute_error","residual_quantiles","largest_1_percent_share",
                         "top_building_share","top_three_buildings_share")} for m,v in d["diagnostics"]["native"].items()},
                   anomalies={k:v for k,v in d["anomalies"].items() if k!="excess_by_building"})
            for p,d in details.items()}
    print(json.dumps(dict(raw_extreme_keys_verified=verified,partitions=report),allow_nan=False))


if __name__=="__main__":
    main()
