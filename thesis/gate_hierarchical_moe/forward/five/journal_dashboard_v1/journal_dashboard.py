"""Read one committed five-portfolio SQLite snapshot per terminal frame."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
import sys
import time
import zlib

POLICIES = ("VOL", "NET", "FIX", "GATE", "REG")
SIDE = {-1: "SHORT", 0: "FLAT", 1: "LONG"}
CALL = {-1: "SHORT", 0: "ABSTAIN", 1: "LONG"}


def unpack(blob):
    return json.loads(zlib.decompress(blob))


def read_frame(db, account_class, now_ms):
    """Call inside a short read transaction. No cache or live-market connection."""
    grid = db.execute("SELECT t, exchange_ms, receive_ms, bid, ask FROM ticks ORDER BY t DESC LIMIT 1").fetchone()
    checkpoint = db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()
    if not grid or not checkpoint:
        raise ValueError("No committed market checkpoint")
    state = unpack(checkpoint[0])
    t, exchange, receive, bid, ask = grid
    if state["timestamp_ms"] != t:
        raise ValueError("Tick and checkpoint differ")
    cohort = state["cohort_index"].get("five")
    keys = {policy: json.dumps(["five", policy], separators=(",", ":")) for policy in POLICIES}
    if not cohort or cohort["roster"] != list(POLICIES) or set(state["accounts"]) != set(keys.values()):
        raise ValueError("Expected the five enrolled accounts")
    mid = None
    if bid is not None and ask is not None:
        b, a = Decimal(bid), Decimal(ask)
        if not (b.is_finite() and a.is_finite() and 0 < b <= a):
            raise ValueError("Invalid committed bid or ask")
        mid = (a + b) / 2
    accounts = {policy: account_class.from_dict(state["accounts"][key]).snapshot(mid)
                for policy, key in keys.items()}
    row = db.execute("SELECT t, payload FROM decisions ORDER BY t DESC LIMIT 1").fetchone()
    decision = None
    if row:
        decision = unpack(row[1])
        if row[0] != decision["timestamp_ms"] or row[0] > t:
            raise ValueError("Incomplete or mismatched decision batch")
        if "error_type" in decision:
            if decision["predictions"] or decision["on_time"] or decision["risk_allowed"]:
                raise ValueError("Inconsistent inference error")
        elif decision["features"]["timestamp_ms"] != row[0] or set(decision["predictions"]) != set(POLICIES):
            raise ValueError("Incomplete or mismatched decision batch")
    session = db.execute("SELECT first_slot, ended_ms FROM sessions ORDER BY rowid DESC LIMIT 1").fetchone()
    if not session:
        raise ValueError("Missing journal session")
    return dict(observed_ms=now_ms(), slot_ms=t, exchange_ms=exchange, receive_ms=receive,
                bid=bid, ask=ask, t0_ms=cohort["t0"], missed=state["missed"],
                faulted=state["faulted"], first_slot=session[0], ended_ms=session[1],
                accounts=accounts, decision=decision)


def stamp(ms):
    if ms is None:
        return "—"
    seconds, fraction = divmod(ms, 1000)
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%d %H:%M:%S") + f".{fraction:03d}"


def number(value, digits):
    return "—" if value is None else f"{value:,.{digits}f}"


def age(observed, t):
    return "—" if t is None else f"{observed - t:,} ms"


def render(f):
    d = f["decision"]
    lines = ["Gate BTC/USDT  |  five simulated portfolios  |  UTC",
             f"Observed  {stamp(f['observed_ms'])}",
             f"Grid      {stamp(f['slot_ms'])}  age {age(f['observed_ms'], f['slot_ms'])}",
             f"Exchange  {stamp(f['exchange_ms'])}  age {age(f['observed_ms'], f['exchange_ms'])}",
             f"Received  {stamp(f['receive_ms'])}  age {age(f['observed_ms'], f['receive_ms'])}",
             f"Bid {f['bid'] or '—'}    Ask {f['ask'] or '—'}    Missed slots {f['missed']:,}",
             f"Enrolled  {stamp(f['t0_ms'])}    Faulted {f['faulted']}",
             f"Session first slot  {stamp(f['first_slot'])}    Ended  {stamp(f['ended_ms'])}", "",
             "Policy   Position        Cash USDT      Equity USDT    Unrealized    Trades    Pending"]
    for policy, a in f["accounts"].items():
        lines.append(f"{policy:<8} {SIDE[a['position']]:<8} {number(a['cash'], 2):>15} "
                     f"{number(a['equity'], 2):>16} {number(a['unrealized'], 2):>13} "
                     f"{a['trades']:>9}    {a['pending'] or '—'}")
    if d is None:
        return "\n".join(lines + ["", "No committed inference batch"])
    belongs = f["first_slot"] is not None and d["timestamp_ms"] >= f["first_slot"]
    lines += ["", f"Latest inference  {stamp(d['timestamp_ms'])}  age {age(f['observed_ms'], d['timestamp_ms'])}",
              f"{'Latest session' if belongs else 'Earlier session'}    "
              f"Finished +{d['finished_ms'] - d['timestamp_ms']} ms    "
              f"On time {d['on_time']}    Risk allowed {d['risk_allowed']}"]
    if "error_type" in d:
        return "\n".join(lines + ["Inference error  " + ascii(d["error_type"])])
    lines.append("Policy   P(breakout)    Threshold    Direction score    Raw call    Reason")
    for policy in POLICIES:
        p = d["predictions"][policy]
        lines.append(f"{policy:<8} {number(p['breakout'], 6):>11} {number(p['threshold'], 6):>12} "
                     f"{number(p['direction'], 6):>18}    {CALL[p['call']]:<9}   {p['reason']}")
    return "\n".join(lines)


def trace(frame, policy):
    d = frame["decision"]
    if d is None:
        raise ValueError("No committed inference batch")
    if "error_type" in d:
        return {key: d[key] for key in ("timestamp_ms", "finished_ms", "on_time", "risk_allowed", "error_type")}
    return dict(policy=policy, timestamp_ms=d["timestamp_ms"], finished_ms=d["finished_ms"],
                on_time=d["on_time"], risk_allowed=d["risk_allowed"], features=d["features"],
                state=d["state"], heads=d.get("heads"), economic_heads=d.get("economic_heads"),
                prediction=d["predictions"][policy])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, required=True, help="trusted local five-portfolio experiment")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--once", action="store_true")
    group.add_argument("--trace", choices=POLICIES, help="print the latest recorded features and policy prediction as JSON")
    args = parser.parse_args()
    root = args.experiment.resolve()
    sys.path.insert(0, str(root / "src"))
    from production_views import Account, open_database
    marker = json.loads((root / "production" / "generation.json").read_text())
    folder = root / "production" / marker["folder"]
    follow = sys.stdout.isatty() and not (args.once or args.trace)
    while True:
        with closing(open_database(folder)) as db:
            db.execute("BEGIN")
            frame = read_frame(db, Account, lambda: time.time_ns() // 1_000_000)
        if args.trace:
            print(json.dumps(trace(frame, args.trace), indent=2, allow_nan=False))
        else:
            print(("\x1b[2J\x1b[H" if follow else "") + render(frame), flush=True)
        if not follow:
            return
        time.sleep(2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, sqlite3.Error, ValueError, KeyError) as error:
        sys.exit(f"Dashboard unavailable: {error}")
