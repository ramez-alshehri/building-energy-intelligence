"""Reconcile Batch 04 KPIs and export a local, restricted Power BI star model."""
import csv
import hashlib
import json
import math
import sqlite3
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
DB = DATA / "batch02/analytical/portfolio.sqlite"
ART = ROOT / "artifacts/batch03"
DIAG = ART / "diagnostic_verification"
DEST = DATA / "batch04"
SCENARIOS = ROOT / "powerbi/tariff_scenarios.csv"
LOCK = ROOT / "artifacts/selection/locked_cohort.json"
FOLD_YEAR = {"validation": 2016, "holdout": 2017}
EPS = 1e-10


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def records(path):
    with path.open(newline="",encoding="utf-8-sig") as stream:
        yield from csv.DictReader(stream, strict=True)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close(a,b):
    return math.isclose(a,b,rel_tol=EPS,abs_tol=1e-7)


def table(name, header, data):
    path=DEST/(name+".csv")
    part=path.with_suffix(".csv.part")
    with part.open("w",newline="",encoding="utf-8") as stream:
        w=csv.writer(stream,lineterminator="\n")
        w.writerow(header)
        w.writerows(data)
    return part


def format_date(d):
    return int(d.replace("-",""))


def priority(episodes, rate):
    require(rate>0,"Tariff must be positive")
    return sorted(episodes,key=lambda e:(-Decimal(e["potential_excess_kwh"])*rate,
                                        -int(e["hours"]),e["building_id"],e["start_nominal"]))


def complete_peak(hours, expected):
    totals=[math.fsum(values) for values in hours.values() if len(values)==expected]
    return (max(totals),len(totals)) if totals else (None,0)


def tests():
    peak=complete_peak({"early":[0.,5.],"later":[100.]},2)
    assert peak==(5.,1) and complete_peak({"early":[0.]},2)==(None,0)
    fixture=[dict(potential_excess_kwh="12",hours="4",building_id=b,start_nominal=t)
             for b,t in (("C","02"),("A","03"),("A","01"))]
    fixture += [dict(potential_excess_kwh="12",hours="5",building_id="Z",start_nominal="01")]
    assert [(r["building_id"],r["start_nominal"]) for r in priority(fixture,Decimal(".08"))]==[
        ("Z","01"),("A","01"),("A","03"),("C","02")]
    assert priority(fixture,Decimal(".08"))==priority(fixture,Decimal(".18"))
    print("PASS: complete-hour peak, valid zero, incomplete high interval, tariff invariance and tie order")


def check_inputs():
    frozen=load(ART/"frozen_policy.json")
    holdout=load(ART/"holdout_evaluation.json")
    diag=load(DIAG/"diagnostics.json")
    dbase=load(DB.with_name("database_validation.json"))
    require(sha(ART/"frozen_policy.json")==holdout["freeze_sha256"]==diag["frozen_sha256"],"Freeze mismatch")
    require(sha(ART/"model.json")==frozen["model_sha256"] and sha(LOCK)==frozen["cohort_sha256"]==
            diag["cohort_sha256"],"Model or cohort mismatch")
    require(sha(DB)==dbase["database_sha256"],"SQLite fingerprint mismatch")
    require(sha(ART/"validation_metrics.json")==frozen["validation_sha256"],"Validation receipt mismatch")
    for name,meta in load(DIAG/"manifest.json").items():
        path=DIAG/name
        require(path.stat().st_size==meta["bytes"] and sha(path)==meta["sha256"],"Diagnostic fingerprint mismatch")
    require(frozen["anomaly_model"]=="meter_ridge","Unexpected official anomaly model")
    return set(load(LOCK)["ranked_building_ids"]), holdout


def annual_reference(db, observed, areas):
    reference={}
    sql="SELECT * FROM portfolio_period_kpis ORDER BY year"
    for r in db.execute(sql):
        y=int(r["year"])
        m=observed[y]
        peak,hours=complete_peak(m["hours"],len(areas))
        summary=dict(nominal=m["nominal"],electricity=math.fsum(m["e"]),cooling=math.fsum(m["c"]),
                     electricity_count=len(m["e"]),cooling_count=len(m["c"]),
                     eui=math.fsum(m["e"])/math.fsum(areas.values()),peak_kw=peak,complete_hours=hours)
        sql_fields=dict(nominal="nominal_building_hours",electricity="observed_electricity_kwh",
                        cooling="observed_cooling_thermal_kwh",electricity_count="observed_electricity_hours",
                        cooling_count="observed_cooling_hours",eui="observed_electricity_kwh_per_sqm",
                        peak_kw="nominal_coincident_peak_kw",complete_hours="complete_electricity_hours")
        for k,v in sql_fields.items():
            require(close(summary[k],r[v]),f"SQL/Python {y} KPI mismatch for {k}")
        reference[y]=summary
    return reference


def main():
    tests()
    cohort,holdout=check_inputs()
    scenarios=list(records(SCENARIOS))
    rates={r["scenario"]:Decimal(r["usd_per_kwh"]) for r in scenarios}
    require(len(rates)==len(scenarios) and all(v>0 for v in rates.values()) and
            all(r["assumption"]=="Hypothetical" and r["currency"]=="USD" for r in scenarios),"Tariff input invalid")
    model_rows={}
    for phase in FOLD_YEAR:
        for r in records(DIAG/f"predictions_{phase}.csv"):
            if r["model_id"]=="meter_ridge" and r["native_eligible"]=="1":
                key=r["building_id"],r["nominal_timestamp"]
                require(key not in model_rows and r["partition"]==phase and key[0] in cohort,
                        "Prediction grain or phase mismatch")
                model_rows[key]=(r["observed_kwh"],r["predicted_kwh"],r["residual_kwh"],phase)
    flags={}
    hour_excess=defaultdict(list)
    for r in records(DIAG/"flagged_hours.csv"):
        k=r["building_id"],r["nominal_timestamp"]
        require(k not in flags and k in model_rows and model_rows[k][3]==r["partition"],"Invalid flagged-hour key")
        require(r["sign"] in ("positive","negative") and
                close(float(r["residual_kwh"]),float(model_rows[k][2])),"Flagged residual mismatch")
        e=float(r["potential_excess_kwh"])
        require(close(e,max(0.,float(model_rows[k][2])) if r["sign"]=="positive" else 0.),"Flagged excess mismatch")
        flags[k]=r
        hour_excess[r["partition"],k[0],r["episode_start_nominal"]].append(r)
    episodes=list(records(DIAG/"episodes.csv"))
    by_phase=defaultdict(list)
    episode_keys=set()
    for r in episodes:
        key=r["partition"],r["building_id"],r["start_nominal"]
        group=hour_excess[key]
        require(key not in episode_keys and int(r["hours"])>=3 and len(group)==int(r["hours"]) and
                {a["sign"] for a in group}=={r["sign"]},"Episode grain mismatch")
        labels=sorted(datetime.fromisoformat(a["nominal_timestamp"]) for a in group)
        require(str(labels[0])==r["start_nominal"] and str(labels[-1])==r["end_nominal"] and
                all(b-a==timedelta(hours=1) for a,b in zip(labels,labels[1:])) and
                close(math.fsum(float(a["potential_excess_kwh"]) for a in group),float(r["potential_excess_kwh"])),
                "Episode bounds or aggregate mismatch")
        episode_keys.add(key)
        by_phase[r["partition"]].append(r)
    require(episode_keys==hour_excess.keys(),"Orphan flag groups")
    rankings={}
    for phase,group in by_phase.items():
        ranks={s:priority(group,rate) for s,rate in rates.items()}
        ordered=next(iter(ranks.values()))
        require(all(rows==ordered for rows in ranks.values()),"Flat tariff changed rankings")
        rankings.update({(phase,r["building_id"],r["start_nominal"]):i for i,r in enumerate(ordered,1)})

    observed=defaultdict(lambda:dict(nominal=0,e=[],c=[],hours=defaultdict(list)))
    cohort_summary=defaultdict(lambda:dict(expected=[],evaluated=0,flagged=Counter(),excess=[]))
    found=set()
    DEST.mkdir(parents=True,exist_ok=True)
    files=[]
    with sqlite3.connect(DB.as_uri()+"?mode=ro",uri=True) as db:
        db.row_factory=sqlite3.Row
        buildings=list(db.execute("SELECT building_id,site_id,primary_use,floor_area_sqm FROM building ORDER BY building_id"))
        areas={r["building_id"]:r["floor_area_sqm"] for r in buildings}
        require(set(areas)==cohort and len(cohort)==20 and min(areas.values())>0,"Invalid dimension")
        files.append(table("building",("building_id","site_id","primary_use","reported_floor_area_sqm"),buildings))

        def observations():
            seen=set()
            for r in db.execute("""SELECT building_id,nominal_timestamp,fold,dst_status,
                                  electricity_kwh,chilledwater_thermal_kwh,airTemperature,weather_time_eligible
                                  FROM nominal_weather ORDER BY nominal_timestamp,building_id"""):
                b,t,fold,dst,e,c,temp,eligible=tuple(r)
                key=b,t
                require(key not in seen and b in cohort,"Observation key mismatch")
                seen.add(key)
                y=int(t[:4]); m=observed[y]; m["nominal"]+=1
                if e is not None:
                    m["e"].append(e); m["hours"][t].append(e)
                if c is not None:
                    m["c"].append(c)
                pred=model_rows.get(key); flag=flags.get(key)
                if pred is not None:
                    found.add(key)
                    require(e is not None and close(float(pred[0]),e) and fold==pred[3],"Expected pairing mismatch")
                    z=cohort_summary[fold]; z["expected"].append(float(pred[1])); z["evaluated"]+=1
                    if flag:
                        z["flagged"][flag["sign"]]+=1
                    z["excess"].append(float(flag["potential_excess_kwh"]) if flag else 0.)
                try:
                    temperature=float(temp) if eligible else None
                except (TypeError,ValueError):
                    temperature=None
                if temperature is not None and not math.isfinite(temperature):
                    temperature=None
                yield (b,t,format_date(t[:10]),int(t[11:13]),fold,dst,e,c,temperature,
                       pred[1] if pred else None,pred[2] if pred else None,int(pred is not None),
                       int(flag is not None),flag["sign"] if flag else "",
                       flag["potential_excess_kwh"] if flag else 0 if pred else None)

        files.append(table("observation_hour",("building_id","nominal_timestamp","date_key","hour_key","partition",
                     "dst_status","electricity_kwh","cooling_thermal_kwh","air_temperature_c",
                     "expected_electricity_kwh","residual_kwh","evaluable","flagged","flag_sign","potential_excess_kwh"),
                     observations()))
        require(found==model_rows.keys(),"Orphan prediction key")
        years=annual_reference(db,observed,areas)
    date_start=date(2016,1,1)
    date_end=date(2018,1,1)
    dates=(date_start+timedelta(days=i) for i in range((date_end-date_start).days))
    files.append(table("date",("date_key","date","year","month_number","month","weekday_number","weekday","month_start"),
                       ((format_date(day.isoformat()),day.isoformat(),day.year,day.month,day.strftime("%b"),
                         day.isoweekday(),day.strftime("%a"),day.replace(day=1).isoformat()) for day in dates)))
    files.append(table("hour",("hour_key","nominal_hour_label"),((h,f"{h:02}:00") for h in range(24))))
    files.append(table("tariff",("scenario","currency","usd_per_kwh","assumption"),
                       ((r["scenario"],r["currency"],r["usd_per_kwh"],r["assumption"]) for r in scenarios)))
    files.append(table("episode",("partition","building_id","start_nominal","end_nominal","start_date_key",
                       "start_hour_key","sign","hours","potential_excess_kwh","frozen_priority_in_partition"),
                       ((r["partition"],r["building_id"],r["start_nominal"],r["end_nominal"],
                         format_date(r["start_nominal"][:10]),int(r["start_nominal"][11:13]),r["sign"],r["hours"],
                         r["potential_excess_kwh"],rankings[r["partition"],r["building_id"],r["start_nominal"]])
                        for r in episodes)))
    files.append(table("model_metrics",("partition","population","model_id","rows","mae_kwh","rmse_kwh","wape_percent",
                       "nominal_building_hours","coverage_fraction"),
                       ((p,pop,m,v["n"],v["mae"],v["rmse"],v["wape"],nominal[p],v["n"]/nominal[p])
                        for p,data in (("validation",load(ART/"validation_metrics.json")),("holdout",holdout["model_metrics"]))
                        for nominal in ({"validation":44160,"holdout":175200},)
                        for pop,values in data["scores"].items() for m,v in values.items())))
    diagnostics=load(DIAG/"diagnostics.json")
    files.append(table("model_error_tail",("partition","population","model_id","max_absolute_error_kwh",
                       "top_1pct_squared_error_share","leading_building_squared_error_share"),
                       ((phase,pop,model,row["max_absolute_error"],row["largest_1_percent_share"],row["top_building_share"])
                        for phase,part in diagnostics["partitions"].items()
                        for pop,models in part["diagnostics"].items() for model,row in models.items())))
    phase_summary={}
    for phase,s in cohort_summary.items():
        official=holdout["anomalies"]["total"] if phase=="holdout" else load(ART/"validation_anomalies.json")["total"]
        ex=math.fsum(s["excess"]); rate=sum(s["flagged"].values())/s["evaluated"]
        require(s["evaluated"]==official["evaluable"] and s["flagged"]["positive"]==official["positive_hours"] and
                s["flagged"]["negative"]==official["negative_hours"] and close(ex,official["excess_kwh"]),
                "Official anomaly receipt mismatch")
        group=by_phase[phase]
        require(sum(r["sign"]=="positive" for r in group)==official["positive_episodes"] and
                sum(r["sign"]=="negative" for r in group)==official["negative_episodes"] and
                close(math.fsum(float(r["potential_excess_kwh"]) for r in group),ex),"Episode receipt mismatch")
        building=defaultdict(float)
        for r in group:
            building[r["building_id"]]+=float(r["potential_excess_kwh"])
        shares=sorted(building.values(),reverse=True)
        phase_summary[phase]=dict(expected=math.fsum(s["expected"]),evaluable=s["evaluated"],flagged=sum(s["flagged"].values()),
                                  anomaly_rate=rate,excess=ex,episodes=len(group),leading_building_share=shares[0]/ex,
                                  leading_three_buildings_share=sum(shares[:3])/ex,
                                  hypothetical_usd={k:float(Decimal(str(ex))*v) for k,v in rates.items()})
    require(set(phase_summary)==set(FOLD_YEAR) and set(years)=={2016,2017},"Output periods incomplete")
    result=dict(years=years,periods=phase_summary,
                hashes={p.name.removesuffix(".part"):sha(p) for p in files})
    for p in files:
        p.replace(p.with_suffix(""))
    receipt=DEST/"validation.json.part"
    receipt.write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    receipt.replace(DEST/"validation.json")
    print(json.dumps(dict(years=years,periods=phase_summary)))
    print("PASS: published local star tables, unique grains, SQL annual KPIs, official predictions/episodes, tariff and rank checks")


if __name__=="__main__":
    main()
