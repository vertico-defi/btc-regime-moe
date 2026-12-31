"""Aggregate only verified origins from a closed public generation or qualification fixture."""
from collections import Counter, defaultdict
from contextlib import closing
import json
import math
from pathlib import Path
import sys
import zlib

PLAN = Path(__file__).resolve().parent.parent / "eligibility24_20261231"
sys.path.insert(0, str(PLAN))
from analysis import db_path, ro, rows
from common import ROSTER

def distribution(values):
    if not values:
        return {"n": 0}
    ordered = sorted(values)
    return {"n": len(values), "mean": math.fsum(values)/len(values), "min": ordered[0],
            "p50": ordered[(len(values)-1)//2], "p99": ordered[math.ceil(.99*len(values))-1],
            "max": ordered[-1]}

def add_interval(intervals, index, why):
    if intervals and intervals[-1]["cause"] == why and intervals[-1]["first_minute_index"] + intervals[-1]["minutes"] == index:
        intervals[-1]["minutes"] += 1
    else:
        intervals.append({"first_minute_index": index, "minutes": 1, "cause": why})

def summarize(folder, audit, complete):
    meta = json.loads((folder/"run.json").read_bytes())
    start, count = meta["start"], meta["count"]
    proved = count if complete else audit["fully_proved_common_slots"]
    if not 0 <= proved <= count or (meta["mode"]=="public" and start % 60000):
        raise ValueError("invalid origin grid")
    until = start + proved*100
    e_rows = {r["origin"]: r for r in rows(folder, "forecasts", not complete) if r["origin"] < until}
    routes = {r[2]: r for r in rows(folder, "routes", not complete) if r[2] < until}
    if not complete and len(e_rows) != audit["E_rows"]:
        raise ValueError("unverified forecast evidence")
    paired, post = Counter(), Counter()
    missed = {"S": [], "E": []}
    individual = {b: Counter() for b in missed}
    probability, latency = defaultdict(list), defaultdict(list)
    states, disagreements = [], Counter()
    common = 0
    common_differences = defaultdict(list)
    with closing(ro(db_path(folder))) as db:
        strict = {t:json.loads(zlib.decompress(blob)) for t,blob in db.execute("select t,payload from decisions where t<?", (until,))}
        invalid = iter(db.execute("select t from ticks where t<? and book_id is null order by t", (until,)))
        upcoming = next(invalid, None)
        last_invalid = None
        for index,t in enumerate(range(((start+59999)//60000)*60000, start+count*100, 60000)):
            while upcoming and upcoming[0] <= t:
                last_invalid = upcoming[0]
                upcoming = next(invalid, None)
            s = strict.get(t)
            e = e_rows.get(t)
            if e and meta["mode"] in ("public","fixture"):
                route = routes.get(t)
                if route is None and not complete:
                    # An optional diagnostic chunk may not have reached disk at interruption.
                    e = None
                elif not (route and route[-1] and route[0]==meta["generation"] and route[1]==e["session"]
                          and route[3]==e["cap"] and route[6]==e["enqueued"]
                          and t*10**6<=e["cap"]<(t+100)*10**6
                          and e["cap"]<=e["enqueued"]<=e["began"]<=e["finish"]):
                    raise ValueError("unverified endpoint dispatch or computation timing")
            if t >= until:
                reason_s = reason_e = "outside independently proved prefix"
            else:
                if s:
                    reason_s = "timely" if 0 <= s["finished_ms"]-t < 100 else "late forecast"
                    latency["S"].append(s["finished_ms"]-t)
                elif index < 30:
                    reason_s = "initial warm-up"
                elif last_invalid is not None and last_invalid >= t-1800000:
                    reason_s = "invalid observation in strict lookback"
                else:
                    reason_s = "strict lookback unavailable, initiating cause unresolved"
                if e is None:
                    reason_e = "endpoint queue drop" if t in routes and not routes[t][-1] else "endpoint evidence unverified"
                elif not e["price_window"]:
                    reason_e = "initial warm-up" if index < 30 else "missing or unrouted endpoint in price lookback"
                elif set(e["predictions"]) != set(ROSTER):
                    reason_e = "incomplete L1 for REG"
                else:
                    elapsed = (e["finish"] - t*1000000)/1000000
                    latency["E"].append(elapsed)
                    reason_e = "timely" if 0 <= elapsed < 100 else "outside forecast deadline"
            for branch, reason in (("S", reason_s), ("E", reason_e)):
                individual[branch][reason] += 1
                if reason != "timely":
                    add_interval(missed[branch], index, reason)
            if t >= until or reason_e == "endpoint evidence unverified":
                bucket = "unverified"
            else:
                st, et = reason_s == "timely", reason_e == "timely"
                bucket = "both" if st and et else "S_only" if st else "E_only" if et else "neither"
            paired[bucket] += 1
            if index >= 30:
                post[bucket] += 1
            for branch,record in (("S",s),("E",e)):
                if not record: continue
                for model, p in record["predictions"].items():
                    for feature in ("breakout","direction","experts","joint","weights"):
                        vals = p.get(feature, [])
                        for j,num in enumerate(vals if isinstance(vals,list) else [vals]):
                            probability[f"{branch}/{model}/{feature}/{j}"].append(float(num))
            if s and e and set(e["predictions"]) == set(ROSTER):
                common += 1
                if len(s["state"]) != len(e["state"]):
                    raise ValueError("incompatible HMM dimensions")
                states.append(sum(abs(x-y) for x,y in zip(s["state"],e["state"]))/2)
                for k in ROSTER:
                    for name in ("direction","breakout","joint","experts"):
                        svalue, evalue = (p["predictions"][k].get(name,[]) for p in (s,e))
                        left = svalue if isinstance(svalue,list) else [svalue]
                        right = evalue if isinstance(evalue,list) else [evalue]
                        if len(left)!=len(right): raise ValueError("model output shape differs")
                        for j,(x,y) in enumerate(zip(left,right)):
                            common_differences[f"{k}/{name}/{j}"].append(float(y)-float(x))
                    disagreements[k] += int(s["predictions"][k]["call"] != e["predictions"][k]["call"])
    def counts(c):
        return {key:c[key] for key in ("both","S_only","E_only","neither","unverified")}
    if complete and (dict(paired) != audit["paired_timely"] or dict(post) != audit["post_timely"]):
        raise ValueError("paired independent count differs from sealed ledger")
    def gain(c):
        n = sum(c.values())-c["unverified"]
        return (c["E_only"]-c["S_only"])*100/n if n else None
    return {"scheduled":sum(paired.values()),"post_warmup":sum(post.values()),"all":counts(paired),
            "post":counts(post),"S_timely":individual["S"]["timely"],"E_timely":individual["E"]["timely"],
            "gain_pp_verified_origins":gain(paired),"post_gain_pp_verified_origins":gain(post),
            "gain_pp_full_interval":gain(paired) if complete else None,
            "missed_and_unverified_intervals":missed,"minutes_by_cause":individual,
            "probability_and_weight_distributions":{k:distribution(v) for k,v in probability.items()},
            "forecast_latency_ms":{k:distribution(v) for k,v in latency.items()},
            "common_forecast_minutes":common,"HMM_posterior_total_variation":distribution(states),
            "common_E_minus_S_probability":{k:distribution(v) for k,v in common_differences.items()},
            "call_disagreements_common":{k:disagreements[k] for k in ROSTER}}
