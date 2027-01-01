"""Calendar-day availability from all elapsed UTC deadlines, including downtime."""
from contextlib import closing
import json
from pathlib import Path
import time
import zlib

MINUTE = 60_000
DAY = 86_400_000
ROSTER = {"VOL","NET","FIX","GATE","REG"}

def denominators(first_slot, now):
    first = (first_slot+MINUTE-1)//MINUTE*MINUTE
    last = (now-100)//MINUTE*MINUTE
    result = {}
    if last < first:
        return result
    for start in range(first//DAY*DAY, last//DAY*DAY+DAY, DAY):
        a,b = max(start,first),min(start+DAY-MINUTE,last)
        result[start] = {"scheduled":(b-a)//MINUTE+1,"timely":0,"admitted":0,
                         "full":first_slot<=start and now>=start+DAY}
    return result

def measure():
    from status import PROJECT,view
    p=PROJECT/"experiments/gate_moe_forward_five/production"
    folder=p/json.loads((p/"generation.json").read_bytes())["folder"]
    if folder.resolve()!=folder or folder.parent!=p:raise ValueError("invalid generation")
    with closing(view(folder/"paper.sqlite3")) as db:
        # Force the WAL read snapshot before establishing its wall-clock cutoff.
        first=db.execute("select min(first_slot) from sessions join continuity_sessions on sessions.id=continuity_sessions.session").fetchone()[0]
        if first is None:raise ValueError("no committed amended session")
        now=time.time_ns()//1_000_000
        days=denominators(first,now)
        for t,raw in db.execute("select t,payload from decisions where t between ? and ? order by t",(first,now-100)):
            event=json.loads(zlib.decompress(raw))
            if t%MINUTE or event["timestamp_ms"]!=t or set(event["predictions"])!=ROSTER:
                raise ValueError("invalid five-policy decision")
            if 0<=event["finished_ms"]-t<100:
                days[t//DAY*DAY]["timely"]+=1
                days[t//DAY*DAY]["admitted"]+=bool(event["risk_allowed"] and event["on_time"])
    return days

def display():
    from status import utc
    days=measure()
    print("UTC date      Elapsed deadlines   Timely five-policy   Entry permitted   Period")
    for start,counts in days.items():
        n,k=counts["scheduled"],counts["timely"]
        print(f"{utc(start)[:10]}    {n:>5}            {k:>5} ({100*k/n:7.3f}%)       {counts['admitted']:>5}       "+("full" if counts["full"] else "partial"))
    full=[v for v in days.values() if v["full"]]
    streak=0
    for v in reversed(full):
        if 100*v["timely"]<=99*v["scheduled"]:break
        streak+=1
    print(f"Completed consecutive full UTC days above 99% timely inference: {streak}")
    print("Ownership, accounting and causality checks are reported separately.")

if __name__=="__main__":
    display()
