"""Calibrate validation residuals, freeze policy, and score holdout once."""
import argparse
import json
import math
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
from statistics import median

import analyze_batch03
import model_batch03
from analyze_batch03 import ANALYTICAL, LOCK_HASH, OUT, ROOT, load, require, sha
from download_data import MANIFEST, verify
from model_batch03 import FROZEN, MODEL, REFERENCES, evaluate, partition, predict, self_test as model_test, write_json

MIN_HOURS = 3
SCALE = 4*1.4826
FLOOR = 1.
HOUR = timedelta(hours=1)
HOLDOUT = OUT/"holdout_evaluation.json"
SCRIPT = Path(__file__).resolve()


def thresholds(values):
    center = median(values)
    distance = max(FLOOR,SCALE*median(abs(v-center) for v in values))
    return dict(lower=min(0.,center-distance),upper=max(0.,center+distance),
                center=center,distance=distance,validation_rows=len(values))


def episodes(rows, limits):
    active=[]
    sign=0
    for t,r in rows:
        direction = 1 if r>limits["upper"] else -1 if r<limits["lower"] else 0
        if active and (direction!=sign or t-active[-1][0]!=HOUR):
            if len(active)>=MIN_HOURS:
                yield episode(active,sign)
            active=[]
        if direction:
            active.append((t,r))
            sign=direction
    if len(active)>=MIN_HOURS:
        yield episode(active,sign)


def episode(active, sign):
    return dict(start=str(active[0][0]),end=str(active[-1][0]),hours=len(active),
                sign="positive" if sign>0 else "negative",
                excess_kwh=math.fsum(r for _,r in active) if sign>0 else 0.)


def self_test():
    from datetime import datetime
    start=datetime(2016,10,1)
    rows=[(start+i*HOUR,v) for i,v in [(0,5),(1,4),(2,4),(3,2),(4,4),(5,4),
                                      (7,-4),(8,-5),(9,-4),(10,5)]]
    found=list(episodes(rows,dict(lower=-2,upper=2)))
    assert [(a["hours"],a["sign"],a["excess_kwh"]) for a in found]==[(3,"positive",13),(3,"negative",0)]
    assert thresholds([0,0,0])["upper"]==1
    assert thresholds([-100]*5)["upper"]==0 and thresholds([100]*5)["lower"]==0
    two=[(start,5),(start+2*HOUR,5),(start+3*HOUR,5)]
    assert not list(episodes(two,dict(lower=-2,upper=2)))
    assert not list(episodes([(start+i*HOUR,2) for i in range(4)],dict(lower=-2,upper=2)))
    print("PASS: exact thresholds, missing-hour breaks, duration, sign isolation and positive excess")


def residuals(preds, chosen):
    values=defaultdict(list)
    for b,t,y,_,pred,_ in preds:
        values[b].append((t,y-pred[chosen]))
    return values


def summarize(values, policy):
    building={}
    detail={}
    all_residuals=[]
    for b,rows in values.items():
        found=list(episodes(rows,policy[b]))
        detail[b]=found
        all_residuals.extend(r for _,r in rows)
        building[b]=dict(evaluable=len(rows),positive_hours=sum(x["hours"] for x in found if x["sign"]=="positive"),
                         negative_hours=sum(x["hours"] for x in found if x["sign"]=="negative"),
                         positive_episodes=sum(x["sign"]=="positive" for x in found),
                         negative_episodes=sum(x["sign"]=="negative" for x in found),
                         excess_kwh=math.fsum(x["excess_kwh"] for x in found))
    total={key:sum(x[key] for x in building.values()) for key in next(iter(building.values()))}
    require(total["positive_hours"]+total["negative_hours"]<=total["evaluable"],"Episode count inconsistent")
    require(math.isclose(total["excess_kwh"],math.fsum(x["excess_kwh"] for v in detail.values() for x in v)),
            "Excess energy reconciliation failed")
    ordered=sorted(all_residuals)
    total["residual_quantiles"]={str(p):ordered[round(p*(len(ordered)-1))] for p in (0,.01,.05,.5,.95,.99,1)}
    return dict(total=total,buildings=building,episodes=detail)


def code_digests():
    return {p.name:sha(p) for p in (SCRIPT,Path(model_batch03.__file__),Path(analyze_batch03.__file__),
                                    ROOT/"MODELING_PROTOCOL.md")}


def calibrate():
    require(not FROZEN.exists() and not HOLDOUT.exists(),"A freeze or evaluation already exists")
    self_test()
    model_test()
    model=load(MODEL)
    require(model["protocol_sha256"]==sha(ROOT/"MODELING_PROTOCOL.md"),"Training protocol changed")
    rows=list(partition("development"))
    metric=load(OUT/"validation_metrics.json")
    options=REFERENCES+("meter_ridge","weather_ridge")
    actual=evaluate(predict(rows,model["models"],"validation",options),options)
    require(actual==metric,"Deterministic validation replay differs")
    chosen=model["selected"]["meter"]
    obs=residuals(predict(rows,model["models"],"validation",(chosen,)),chosen)
    require(len(obs)==20 and sum(map(len,obs.values()))==metric["coverage"]["meter"],"Calibration coverage mismatch")
    policy={b:thresholds([r for _,r in v]) for b,v in obs.items()}
    receipt=load(ANALYTICAL/"validation.json")
    snapshot=dict(model_sha256=sha(MODEL),validation_sha256=sha(OUT/"validation_metrics.json"),
                  cohort_sha256=LOCK_HASH,analytical_receipt_sha256=sha(ANALYTICAL/"validation.json"),
                  source_revision=receipt["revision"],code_sha256=code_digests(),
                  evaluation_year=2017,model_selection=model["selected"],anomaly_model=chosen,
                  anomaly_limits=policy,minimum_hours=MIN_HOURS,multiplier=SCALE,floor_kwh=FLOOR)
    summary=summarize(obs,policy)
    write_json(OUT/"validation_anomalies.json",summary)
    with FROZEN.open("x",encoding="utf-8",newline="\n") as stream:
        stream.write(json.dumps(snapshot,indent=2,sort_keys=True,allow_nan=False)+"\n")
    print(json.dumps(dict(freeze_sha256=sha(FROZEN),validation_anomalies=summary["total"])))
    print("PASS: deterministic replay, threshold calibration on 2016 validation only; frozen before holdout")


def holdout():
    require(FROZEN.is_file() and not HOLDOUT.exists(),"Freeze missing or holdout already evaluated")
    frozen=load(FROZEN)
    require(frozen["code_sha256"]==code_digests() and frozen["model_sha256"]==sha(MODEL) and
            frozen["validation_sha256"]==sha(OUT/"validation_metrics.json") and
            frozen["analytical_receipt_sha256"]==sha(ANALYTICAL/"validation.json"),
            "Frozen code or evidence changed")
    for name,_,size,digest in MANIFEST:
        verify(ROOT/"data/raw"/name,size,digest)
    model=load(MODEL)
    choices=frozen["model_selection"]
    require(model["selected"]==choices,"Model choice changed")
    options=tuple(dict.fromkeys((*REFERENCES,*choices.values())))
    rows=list(partition("holdout"))
    require(len(rows)==175200,"Unexpected holdout row count")
    pred=list(predict(rows,model["models"],"holdout",options))
    scores=evaluate(pred,options)
    common=scores["scores"]["common"]
    require(len({m["n"] for m in common.values()})==1 and common[choices["weather"]]["n"]>0,"Unequal comparison populations")
    anomaly=summarize(residuals(pred,frozen["anomaly_model"]),frozen["anomaly_limits"])
    require(anomaly["total"]["evaluable"]==scores["coverage"]["meter"],"Residual coverage mismatch")
    result=dict(freeze_sha256=sha(FROZEN),choices=choices,model_metrics=scores,anomalies=anomaly)
    write_json(HOLDOUT,result)
    spread={m:{k:[min(x[m][k] for x in scores["building_common"].values() if x[m][k] is not None),
                  max(x[m][k] for x in scores["building_common"].values() if x[m][k] is not None)]
               for k in ("mae","rmse","wape")} for m in options}
    print(json.dumps(dict(freeze_sha256=result["freeze_sha256"],coverage=scores["coverage"],
                          metrics=scores["scores"],anomaly=anomaly["total"],building_spread=spread)))
    print("PASS: frozen code, pinned source hashes, locked cohort, holdout counts and excess reconciliation")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("self-test","calibrate","holdout"))
    mode=parser.parse_args().mode
    {"self-test":self_test,"calibrate":calibrate,"holdout":holdout}[mode]()
