"""Cross-check every terminal field and trace against a pinned production transaction."""
import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import sys
import time
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journal_dashboard as dashboard


def require(condition, label):
    if not condition:
        raise ValueError(f"Display mismatch: {label}")


def utc(ms):
    if ms is None:
        return "—"
    instant = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=ms)
    return instant.isoformat(" ", timespec="milliseconds").split("+")[0]


def verify(db, account_class, now):
    frame = dashboard.read_frame(db, account_class, lambda: now)
    normalized = [" ".join(line.split()) for line in dashboard.render(frame).splitlines() if line.strip()]
    require(normalized.pop(0) == "Gate BTC/USDT | five simulated portfolios | UTC", "title")
    require(normalized.pop(0) == "Observed " + utc(now), "observation clock")
    tick = db.execute("SELECT * FROM ticks WHERE t=(SELECT MAX(t) FROM ticks)").fetchone()
    t, exch, recv, _, bid, _, ask, _ = tick
    raw = db.execute("SELECT v FROM meta WHERE k=?", ("checkpoint",)).fetchone()[0]
    state = json.loads(zlib.decompress(raw))
    plan = state["cohort_index"]["five"]
    require(state["timestamp_ms"] == t and len(state["accounts"]) == 5, "journal checkpoint")
    for label, stamp in (("Grid", t), ("Exchange", exch), ("Received", recv)):
        age = "—" if stamp is None else format(now - stamp, ",d") + " ms"
        require(normalized.pop(0) == f"{label} {utc(stamp)} age {age}", label)
    require(normalized.pop(0) == f"Bid {bid or '—'} Ask {ask or '—'} Missed slots {state['missed']:,}", "quote and missed")
    require(normalized.pop(0) == f"Enrolled {utc(plan['t0'])} Faulted {state['faulted']}", "enrollment and fault")
    first, end = db.execute("SELECT first_slot,ended_ms FROM sessions WHERE rowid=(SELECT MAX(rowid) FROM sessions)").fetchone()
    require(normalized.pop(0) == f"Session first slot {utc(first)} Ended {utc(end)}", "session boundaries")
    require(normalized.pop(0) == "Policy Position Cash USDT Equity USDT Unrealized Trades Pending", "account labels")
    by_policy = {json.loads(key)[1]: a for key, a in state["accounts"].items()}
    mid = None if bid is None or ask is None else float((Decimal(bid) + Decimal(ask)) / 2)
    for policy in plan["roster"]:
        a = by_policy[policy]
        side = a["position"]
        pnl = 0 if not side else (None if mid is None else a["qty"] * (mid - a["entry"]))
        equity = None if pnl is None else a["cash"] + pnl
        pending = "—"
        if a["halted"]:
            pending = "HALTED"
        elif a["gap_ms"] is not None:
            pending = "RECOVERY EXIT"
        elif a["pending_reason"]:
            pending = "EXIT " + a["pending_reason"].upper()
        elif a["pending_side"]:
            pending = "OPEN LONG" if a["pending_side"] == 1 else "OPEN SHORT"
        def money(x):
            return "—" if x is None else format(x, ",.2f")
        expected = [policy, ["SHORT", "FLAT", "LONG"][side + 1], money(a["cash"]), money(equity),
                    money(pnl), str(a["trades"]), pending]
        require(normalized.pop(0) == " ".join(expected), f"{policy} accounting")
    row = db.execute("SELECT t,payload FROM decisions WHERE t=(SELECT MAX(t) FROM decisions)").fetchone()
    if row is None:
        require(normalized == ["No committed inference batch"], "no decisions")
        return
    minute, payload = row
    d = json.loads(zlib.decompress(payload))
    require(normalized.pop(0) == f"Latest inference {utc(minute)} age {now-minute:,} ms", "decision clock")
    which = "Latest" if first is not None and first <= minute else "Earlier"
    require(normalized.pop(0) == f"{which} session Finished +{d['finished_ms']-minute} ms On time {d['on_time']} Risk allowed {d['risk_allowed']}", "decision status")
    if "error_type" in d:
        require(normalized == ["Inference error " + ascii(d["error_type"])], "inference error")
        for policy in plan["roster"]:
            require(dashboard.trace(frame, policy) == {k: d[k] for k in (
                "timestamp_ms", "finished_ms", "on_time", "risk_allowed", "error_type")}, "error trace")
        return
    require(normalized.pop(0) == "Policy P(breakout) Threshold Direction score Raw call Reason", "prediction labels")
    for policy in plan["roster"]:
        p = d["predictions"][policy]
        call = ["SHORT", "ABSTAIN", "LONG"][p["call"] + 1]
        expect = [policy, *(format(p[k], ",.6f") for k in ("breakout", "threshold", "direction")), call, p["reason"]]
        require(normalized.pop(0) == " ".join(expect), f"{policy} prediction")
        detail = dashboard.trace(frame, policy)
        fields = ("timestamp_ms", "finished_ms", "on_time", "risk_allowed", "features", "state", "heads", "economic_heads")
        require(detail == {**{k: d.get(k) for k in fields}, "policy": policy, "prediction": p}, f"{policy} full trace")
    require(not normalized, "unexpected terminal fields")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, required=True)
    root = parser.parse_args().experiment.resolve()
    sys.path.insert(0, str(root / "src"))
    from production_views import Account, open_database
    base = root / "production"
    folder = base / json.loads((base / "generation.json").read_text())["folder"]
    with closing(open_database(folder)) as db:
        db.execute("BEGIN")
        verify(db, Account, time.time_ns() // 1_000_000)
    print("All displayed fields and available traces matched the committed transaction.")
