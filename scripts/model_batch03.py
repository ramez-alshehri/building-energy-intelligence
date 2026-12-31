"""Fit 2016-only reference and ridge models and evaluate validation."""
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from analyze_batch03 import ANALYTICAL, OUT, numeric, records, require, sha, verify_inputs

MODEL = OUT / "model.json"
FROZEN = OUT / "frozen_policy.json"
FEATURES = ("intercept","hour_sin","hour_cos","hour2_sin","hour2_cos","weekend",
            "year_sin","year_cos","weekend_hour_sin","weekend_hour_cos")
WEATHER = ("temperature_centered","heating_degree","cooling_degree")
REFERENCES = ("hour_of_week", "seasonal_naive")
PATHS = {"meter": REFERENCES+("meter_ridge",), "weather": REFERENCES+("weather_ridge",)}
RIDGE = 10.0
WEEK = timedelta(hours=168)


def write_json(path, obj):
    payload = json.dumps(obj, sort_keys=True, indent=2, allow_nan=False)+"\n"
    pending = path.with_suffix(path.suffix+".part")
    pending.write_text(payload, encoding="utf-8")
    pending.replace(path)


def predictors(t, temp=None):
    h = math.tau*t.hour/24
    annual = math.tau*(t.timetuple().tm_yday-1)/365.25
    weekend = int(t.weekday()>=5)
    values = (1.,math.sin(h),math.cos(h),math.sin(2*h),math.cos(2*h),weekend,
              math.sin(annual),math.cos(annual),weekend*math.sin(h),weekend*math.cos(h))
    if temp is None:
        return values
    degrees = (temp-18)/10
    return values+(degrees,max(0,-degrees),max(0,degrees))


def actual(value):
    val = numeric(value)
    return val if val is not None and val >= 0 else None


def partition(name):
    require(name in ("development","holdout"), "Unexpected data partition")
    ids = set(verify_inputs(name))
    temps = {}
    for r in records(ANALYTICAL/f"{name}_weather_time_eligible.csv"):
        key = r["building_id"],r["nominal_timestamp"]
        require(key not in temps and key[0] in ids and r["dst_status"]=="unflagged", "Invalid weather eligibility")
        temps[key] = numeric(r["airTemperature"])
    last = None
    seen = set()
    for r in records(ANALYTICAL/f"{name}_meter_only.csv"):
        b,label = r["building_id"],r["nominal_timestamp"]
        t = datetime.fromisoformat(label)
        require(t.tzinfo is None, "Offset-bearing label")
        expected = "holdout" if t.year==2017 else "train" if t.month<10 else "validation"
        require(t.year==(2016 if name=="development" else 2017) and r["fold"]==expected and b in ids,
                "Split or cohort mismatch")
        if label != last:
            require(last is None or label>last and seen==ids, "Invalid meter hour order or membership")
            last = label
            seen = set()
        require(b not in seen, "Duplicate building-hour")
        seen.add(b)
        yield b,t,expected,actual(r["electricity_kwh_raw"]),temps.get((b,label))
    require(seen==ids, "Incomplete final meter hour")


class Ridge:
    def __init__(self, n):
        self.matrix = [[0.]*n for _ in range(n)]
        self.rhs = [0.]*n
        self.rows = 0

    def add(self, x, y):
        self.rows += 1
        for i,a in enumerate(x):
            self.rhs[i] += a*y
            for j in range(i+1):
                self.matrix[i][j] += a*x[j]

    def coefficients(self):
        n = len(self.rhs)
        require(self.rows>0,"Empty fit")
        matrix = [[self.matrix[max(i,j)][min(i,j)] + (RIDGE if i==j and i else 0.)
                   for j in range(n)] + [self.rhs[i]] for i in range(n)]
        for i in range(n):
            pivot = max(range(i,n),key=lambda k:abs(matrix[k][i]))
            matrix[i],matrix[pivot] = matrix[pivot],matrix[i]
            scale = matrix[i][i]
            require(abs(scale)>1e-10,"Singular ridge system")
            matrix[i] = [v/scale for v in matrix[i]]
            for k in range(n):
                if k!=i:
                    factor=matrix[k][i]
                    matrix[k]=[a-factor*b for a,b in zip(matrix[k],matrix[i])]
        return [row[-1] for row in matrix]


def train(rows):
    models = {}
    for b,t,fold,y,temp in rows:
        if fold!="train" or y is None:
            continue
        if b not in models:
            models[b] = (Ridge(len(FEATURES)),Ridge(len(FEATURES+WEATHER)),Counter(),Counter())
        meter,weather,sums,counts = models[b]
        meter.add(predictors(t),y)
        if temp is not None:
            weather.add(predictors(t,temp),y)
        key = str(t.weekday()*24+t.hour)
        sums[key] += y
        counts[key] += 1
    return {b:dict(meter_ridge=m.coefficients(),weather_ridge=w.coefficients(),
                   history={k:sums[k]/counts[k] for k in counts},fallback=sum(sums.values())/sum(counts.values()),
                   train=m.rows,weather_train=w.rows)
            for b,(m,w,sums,counts) in models.items()}


def predict(rows, model, fold, options):
    history = defaultdict(dict)
    for b,t,split,y,temp in rows:
        if split!=fold:
            continue
        # Get the past key before inserting the current observation.
        store = history[b]
        past = store.get(t-WEEK)
        store[t] = y
        store.pop(t-WEEK-timedelta(hours=1),None)
        if y is None:
            continue
        state = model[b]
        how = state["history"].get(str(t.weekday()*24+t.hour),state["fallback"])
        forecasts = dict(hour_of_week=how,seasonal_naive=past if past is not None else how)
        for name in options:
            if name=="meter_ridge" or name=="weather_ridge" and temp is not None:
                x = predictors(t,temp if name=="weather_ridge" else None)
                forecasts[name] = max(0.,math.fsum(a*v for a,v in zip(state[name],x,strict=True)))
        yield b,t,y,temp,forecasts,past is not None


class Scores:
    def __init__(self):
        self.n=0
        self.absolute=0.
        self.squared=0.
        self.actual=0.

    def add(self,y,p):
        self.n+=1
        self.absolute+=abs(y-p)
        self.squared+=(y-p)**2
        self.actual+=abs(y)

    def result(self):
        return dict(n=self.n,mae=self.absolute/self.n if self.n else None,
                    rmse=math.sqrt(self.squared/self.n) if self.n else None,
                    wape=100*self.absolute/self.actual if self.actual else None)


def evaluate(predictions, options):
    scores = defaultdict(Scores)
    building = defaultdict(Scores)
    counts = Counter()
    for b,t,y,temp,forecast,lag in predictions:
        counts["meter"] += 1
        counts["lag_available"] += lag
        if temp is not None:
            counts["common"] += 1
        for name in options:
            if name not in forecast:
                continue
            scores["native",name].add(y,forecast[name])
            if temp is not None:
                scores["common",name].add(y,forecast[name])
                building[b,name].add(y,forecast[name])
    return dict(coverage=counts,
                scores={kind:{m:scores[kind,m].result() for m in options} for kind in ("native","common")},
                building_common={b:{m:building[b,m].result() for m in options} for b in sorted({b for b,m in building})})


def self_test():
    t=datetime(2016,10,1)
    state={"B":{"history":{},"fallback":7.}}
    fake=[("B",t,"validation",0.,None),("B",t+WEEK,"validation",20.,None),
          ("B",t+2*WEEK,"validation",30.,None)]
    preds=list(predict(fake,state,"validation",REFERENCES))
    assert [r[4]["seasonal_naive"] for r in preds]==[7.,0.,20.]
    assert actual("NaN") is None and actual("-1") is None and actual("0")==0
    s=Scores();s.add(0,4)
    assert s.result()==dict(n=1,mae=4,rmse=4,wape=None)
    s.add(4,0)
    assert s.result()==dict(n=2,mae=4,rmse=4,wape=200)
    system=Ridge(2);system.add((1.,0.),2.);system.add((1.,0.),2.)
    assert system.coefficients()==[2.,0.]
    print("PASS: strictly prior lag, valid zero, missing target, WAPE and ridge fixture")


def main():
    self_test()
    require(not FROZEN.exists(),"Frozen experiment already exists")
    rows=list(partition("development"))
    require(len(rows)==175680,"Unexpected development size")
    mdl=train(rows)
    require(len(mdl)==20,"Fitted cohort size mismatch")
    methods=REFERENCES+("meter_ridge","weather_ridge")
    results=evaluate(predict(rows,mdl,"validation",methods),methods)
    common=results["scores"]["common"]
    require(len({x["n"] for x in common.values()})==1 and min(x["n"] for x in common.values())>0,
            "Unequal common evaluation populations")
    selected={p:min(candidates,key=lambda k:common[k]["mae"]) for p,candidates in PATHS.items()}
    OUT.mkdir(parents=True,exist_ok=True)
    write_json(MODEL,dict(models=mdl,selected=selected,features=FEATURES,weather_features=WEATHER,
                          ridge_penalty=RIDGE,train_end="2016-09-30 23:00:00",protocol_sha256=sha(OUT.parents[1]/"MODELING_PROTOCOL.md")))
    write_json(OUT/"validation_metrics.json",results)
    print(json.dumps(dict(selected=selected,coverage=results["coverage"],scores=results["scores"],
                          n_train=sum(x["train"] for x in mdl.values()),
                          n_weather_train=sum(x["weather_train"] for x in mdl.values()))))
    print("PASS: fit on training only, identical 2016 validation keys, no holdout evaluation")


if __name__=="__main__":
    main()
