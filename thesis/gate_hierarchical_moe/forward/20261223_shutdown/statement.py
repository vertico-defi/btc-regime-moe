"""Read-only gross paper statements from monitor.py's committed SQLite checkpoint."""
import argparse
import csv
from datetime import datetime, timezone
from decimal import Decimal
import json
import math
from pathlib import Path
import sqlite3
import statistics
import sys

from account import Account

DAY = 86400000


def utc(t):
    return datetime.fromtimestamp(t/1000, timezone.utc).isoformat(timespec="milliseconds")


def midpoint(db, t):
    row = db.execute("SELECT bid, ask FROM grid WHERE t=?", (t,)).fetchone()
    if not row or None in row:
        return None
    bid, ask = map(Decimal, row)
    if not 0 < bid < ask:
        raise ValueError("invalid stored book")
    return float((bid+ask)/2)


def summarize(folder):
    """Use one consistent read transaction. No 100 ms tape scan."""
    path = (Path(folder)/"paper.sqlite3").resolve()
    db = sqlite3.connect(path.as_uri()+"?mode=ro", uri=True, timeout=5)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        meta = dict(db.execute("SELECT k,v FROM meta"))
        sig = json.loads(meta["signature"])
        if sig["schema"] != 1 or sig["mode"] != "PAPER" or sig["fees"] != 0:
            raise ValueError("requires a schema 1 gross PAPER journal")
        if "checkpoint" not in meta:
            raise ValueError("no committed paper checkpoint yet")
        cp = json.loads(meta["checkpoint"])
        start, end = [db.execute("SELECT "+fn+"(t) FROM grid").fetchone()[0]
                      for fn in ("min","max")]
        if end is None or end != cp["t"]:
            raise ValueError("grid/checkpoint mismatch")
        keys = [f"{arm}.{seed}" for arm in sig["arms"] for seed in sig["seeds"]]
        if not keys or len(set(keys)) != len(keys) or set(cp["accounts"]) != set(keys):
            raise ValueError("account matrix mismatch")
        accounts = {k:Account.from_dict(cp["accounts"][k]) for k in keys}
        first = meta.get("first_decision_utc")
        origin = max(start, round(datetime.fromisoformat(first).timestamp()*1000)) if first else end
        # The events table is much smaller than the quote grid. Use one ordered stream.
        events = iter(db.execute("SELECT t, account, data FROM events WHERE t BETWEEN ? AND ? "
                                 "ORDER BY t,rowid", (start,end)))
        pending = next(events, None)
        cash = dict.fromkeys(keys, float(sig["start"]))
        held = {}
        closed = dict.fromkeys(keys, 0)
        def through(t):
            nonlocal pending
            while pending and pending[0] <= t:
                clock, key, payload = pending
                ev = json.loads(payload)
                if key not in cash or ev["key"] != key or ev["t"] != clock:
                    raise ValueError("event identity mismatch")
                if ev["event"] == "entry":
                    if key in held:
                        raise ValueError("duplicate entry")
                    held[key] = (ev["price"],ev["qty"])
                elif ev["event"] == "exit":
                    price,qty = held.pop(key)
                    cash[key] += qty*(ev["price"]-price)
                    closed[key] += 1
                    if not math.isclose(cash[key],ev["equity"],rel_tol=1e-10):
                        raise ValueError("exit equity mismatch")
                pending = next(events,None)

        returns = {key:[] for key in keys}
        previous = None
        missing = 0
        boundaries = range(((origin+DAY-1)//DAY)*DAY, end+1, DAY)
        for t in boundaries:
            through(t)
            mid = midpoint(db,t)
            if mid is None:
                missing += 1
                previous = None  # never bridge an unmarked midnight
                continue
            marks = cash.copy()
            for k,(price,qty) in held.items():
                marks[k] += qty*(mid-price)
            if previous is not None and not any(a.halted for a in accounts.values()):
                for key in keys:
                    returns[key].append(marks[key]/previous[key]-1)
            previous = marks
        through(end)
        current = midpoint(db,end)
        rows = []
        for key,a in accounts.items():
            if (a.start != sig["start"] or (not a.halted and a.last_ms != end)
                    or closed[key] != a.trades or (key in held) != bool(a.position)
                    or (key in held and held[key] != (a.entry,a.qty)) or cash[key] != a.cash):
                raise ValueError("checkpoint/event mismatch for "+key)
            snap = a.snapshot(current)
            ret = returns[key]
            sd = statistics.stdev(ret) if len(ret)>1 else 0
            sr = math.sqrt(365)*statistics.mean(ret)/sd if sd else None
            flags = []
            if not first: flags.append("NO DECISION")
            if len(ret)<30: flags.append("SMALL N")
            if len(ret)>1 and not sd: flags.append("ZERO SD")
            if missing: flags.append("MISSING MIDNIGHTS")
            if current is None: flags.append("NO QUOTE")
            if cp["missed"]: flags.append("GRID GAPS")
            if any(ac.halted for ac in accounts.values()): flags.append("HALTED PANEL")
            if a.halted:
                snap["equity"] = snap["gross_return"] = None
                flags.append("HALTED")
            rows.append(dict(asof_utc=utc(end),first_decision_utc=first,account=key,
                side={1:"LONG",0:"FLAT",-1:"SHORT"}[a.position],cash=a.cash,
                equity=snap["equity"],gross_return=snap["gross_return"],
                max_drawdown=a.max_drawdown,turnover=a.turnover,trades=a.trades,
                daily_n=len(ret),annualized_sharpe=sr,missing_midnights=missing,
                skipped_days=max(len(boundaries)-1,0)-len(ret),missed_slots=cp["missed"],
                flags=" / ".join(flags)))
        return rows
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, default=Path(__file__).resolve().parent/"paper_state")
    parser.add_argument("--csv",type=Path,help="new output file, never overwrites")
    opts = parser.parse_args()
    rows = summarize(opts.dir)
    first = rows[0]
    print("GROSS PAPER / BTC_USDT / as of",first["asof_utc"])
    print("First on-time decision",first["first_decision_utc"] or "pending",
          "| missed slots", first["missed_slots"],"| excluded complete days", first["skipped_days"])
    print("Account   State      Cash USDT       Equity     Return    Max DD   Turn  Trades   Days  Sharpe  Flags")
    def fmt(x,spec):
        return "n/a" if x is None else format(x,spec)
    for r in rows:
        print(f"{r['account']:<9} {r['side']:<6} {r['cash']:13,.2f} {fmt(r['equity'],',.2f'):>12}"
              f" {fmt(r['gross_return'],'+.2%'):>10} {r['max_drawdown']:9.2%} {r['turnover']:6}"
              f" {r['trades']:7} {r['daily_n']:6} {fmt(r['annualized_sharpe'],'.3f'):>7}  {r['flags']}")
    print("Return, fine-grid drawdown and turnover cover the entire run including partial days.")
    print("Sharpe uses adjacent marked UTC midnights after warm-up, sample SD and sqrt(365).")
    print("SMALL N means fewer than 30 daily returns. Shared dates across seeds. No costs.")
    if opts.csv:
        with opts.csv.open("x",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=list(first))
            writer.writeheader()
            writer.writerows(rows)


if __name__=="__main__":
    try:
        main()
    except (OSError, sqlite3.Error, ValueError, KeyError, ArithmeticError) as exc:
        sys.exit(f"Statement unavailable / {exc}")
