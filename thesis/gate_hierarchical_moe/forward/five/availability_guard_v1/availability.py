"""Count UTC decision boundaries in a fixed historical interval of an append-only journal."""
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from itertools import groupby
import json
from pathlib import Path
import sqlite3
import statistics
import sys
import time

MIN = 60000
WARM = 1800000


def census(project, integration, end, ledger, check):
    sys.path.insert(0, str(integration / "dashboard"))
    import vqr_five as observer
    root = project / "experiments/gate_moe_forward_five/production"
    path, identity = observer._locate_journal(root)
    start = end - 1440 * MIN
    if end % MIN:
        raise ValueError("use a UTC minute cutoff")
    minutes = []
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=.2, isolation_level=None)) as db:
        db.execute("pragma query_only=ON")
        db.execute("pragma trusted_schema=OFF")
        db.execute("begin")
        observer._verify_generation(db.execute("select v from meta where k='signature'").fetchone()[0], identity[0])
        last = db.execute("select max(t) from ticks").fetchone()[0]
        if last < end:
            raise ValueError("window extends beyond committed history")
        sessions = db.execute("select first_slot, coalesce(final_checkpoint,?) from sessions where first_slot is not null and first_slot < ? and coalesce(final_checkpoint,?) >= ? order by first_slot", (last, end, last, start - WARM)).fetchall()
        db.rollback()
        # One short indexed read per five historical minutes. Carry only the latest two gap causes.
        last_absent = last_invalid = start - WARM - MIN
        for low in range(start - WARM, end, 5 * MIN):
            check()
            high = min(end, low + 5 * MIN)
            ticks = dict(db.execute("select t,book_id is not null from ticks where t>=? and t<?", (low, high)))
            actions = dict(db.execute("select t,payload from decisions where t>=? and t<?", (low, high)))
            for t in range(low, high, 100):
                if t not in ticks:
                    last_absent = t
                elif not ticks[t]:
                    last_invalid = t
                if t < start or t % MIN:
                    continue
                spans = [(a,b) for a,b in sessions if a <= t <= b]
                if len(spans) > 1:
                    raise ValueError("overlapping journal sessions")
                row = dict(t=t, session_start=spans[0][0] if spans else None,
                           omitted_in_window=t-last_absent<=WARM, invalid_in_window=t-last_invalid<=WARM)
                if t in actions:
                    batch = observer._action(t, actions[t], last)
                    row["complete"] = set(batch["predictions"]) == set(observer.ROSTER)
                    lag = batch.get("finished_ms")
                    row["delay_ms"] = lag-t if lag is not None else None
                    row["timely"] = row["complete"] and 0 <= row["delay_ms"] < 100
                    row["entry_clock"] = batch["on_time"]
                    row["risk_allowed"] = batch["risk_allowed"]
                    row["category"] = ("timely" if row["timely"] else "late_or_incomplete")
                elif not spans:
                    row["category"] = "between_sessions"
                elif t-spans[0][0] < WARM:
                    row["category"] = "initial_session_warmup"
                elif row["omitted_in_window"] or row["invalid_in_window"]:
                    row["category"] = "broken_observation_window"
                else:
                    row["category"] = "unexplained"
                minutes.append(row)
        if observer._locate_journal(root)[1] != identity:
            raise ValueError("generation changed")
    if len(minutes) != 1440:
        raise ValueError("incomplete census")
    with ledger.open("x") as stream:
        for row in minutes:
            print(json.dumps(row), file=stream)
    return summarize(start,end,minutes)


def summarize(start,end,minutes):
    counts = dict(Counter(r["category"] for r in minutes))
    gaps = [sum(1 for _ in group) for timely,group in groupby(minutes,key=lambda r:r.get("timely",False)) if not timely]
    return dict(start_utc=datetime.fromtimestamp(start/1000,timezone.utc).isoformat(),
                end_exclusive_utc=datetime.fromtimestamp(end/1000,timezone.utc).isoformat(), scheduled=len(minutes),
                categories=counts, timely_pct=100*counts.get("timely",0)/len(minutes),
                timely_but_risk_vetoed=sum(r.get("timely",False) and not r["risk_allowed"] for r in minutes),
                median_interruption_minutes=statistics.median(gaps) if gaps else 0,
                max_interruption_minutes=max(gaps,default=0), interruption_runs=len(gaps))
