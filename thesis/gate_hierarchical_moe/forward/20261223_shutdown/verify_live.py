#!/usr/bin/env python3
"""Read-only acceptance check for the first simultaneous live paper decision.

Exit 0 means verified; exit 2 means no live T0 yet, exit 1 means verification
failed. Only aggregate status and timing are printed. No orders or data writes.
"""
import argparse
from contextlib import closing
from decimal import Decimal
import json
import math
from pathlib import Path
import sqlite3
import time

import numpy as np

from frozen import Frozen, P3A, P3B
from monitor import fingerprint
from statement import summarize, utc

ARMS = ("F", "A", "N", "S", "Nj", "Aj")
SEEDS = (42, 43, 44)
KEYS = {f"{arm}.{seed}" for arm in ARMS for seed in SEEDS}
START = 10000.0


class AuditFailure(ValueError):
    """Errors containing only fixed diagnostic messages."""


def need(ok, what):
    if not ok:
        raise AuditFailure(what)


def near(a, b, tol=1e-12):
    return math.isfinite(a) and math.isfinite(b) and abs(a - b) <= tol


def connection(folder):
    db = sqlite3.connect((folder / "paper.sqlite3").resolve().as_uri() + "?mode=ro", uri=True)
    db.execute("PRAGMA query_only=ON")
    db.execute("BEGIN")
    return closing(db)


def heartbeat(folder):
    path = folder / "panel.json"
    if not path.is_file():
        return {"status": "pending", "stage": "startup"}
    panel = json.loads(path.read_text())
    need(panel["mode"] == "PAPER" and set(panel["accounts"]) == KEYS, "wrong account panel")
    need(panel["running"] is True, "worker not running")
    age = time.time_ns() // 1_000_000 - panel["t"]
    need(0 <= age < 3000, "stale or future heartbeat")
    info = dict(status="pending", stage="warmup", valid_slots=panel["streak"],
                worker_pid=panel["writer_pid"], slot_ms=panel["t"])
    if panel["first_decision_utc"]:
        with connection(folder) as db:
            last = db.execute("SELECT max(t) FROM grid").fetchone()[0]
            for t, payload in db.execute("SELECT t,data FROM minutes ORDER BY t"):
                if json.loads(payload)["on_time"]:
                    info["stage"] = "ready" if last >= t + 100 else "waiting_for_next_tick"
                    break
            else:
                raise AuditFailure("panel reports T0 without committed decision")
    return info


def midpoint(row, expected):
    t, ex, received, uid, bid, ask = row
    need(t == expected and type(ex) is int and type(received) is int and
         0 < ex <= received <= t and t - ex <= 2000, "missing, stale or future book")
    need(int(uid) >= 0, "invalid book id")
    p, q = Decimal(bid), Decimal(ask)
    need(0 < p < q < Decimal("1e15"), "invalid bid/ask")
    return float((p + q) / 2)


def rebuild(db, t0):
    start = t0 - 1_800_000
    need(db.execute("SELECT 1 FROM sessions WHERE t>? AND t<=? LIMIT 1", (start, t0)).fetchone()
         is None, "lookback crosses a service restart")
    ticks = db.execute("SELECT t,exchange_ms,receive_ms,book_id,bid,ask FROM grid "
                       "WHERE t BETWEEN ? AND ? ORDER BY t", (start, t0))
    prices, count = [], 0
    for row in ticks:
        mid = midpoint(row, start + count * 100)
        if count % 600 == 0:
            prices.append(mid)
        count += 1
    need(count == 18001 and len(prices) == 31, "incomplete T0 lookback")
    # Independent of the live feature function, retaining float64 and ddof=0.
    log = np.log(np.array(prices, dtype=np.float64))
    v = max(1e-8, float(np.std(log[1:] - log[:-1])))
    hist = log[:30]
    dev = (log[29:] - np.mean(hist)) / max(1e-8, np.std(hist))
    prev, z = dev
    trend = (log[30] - log[25]) / (np.sqrt(5.) * v)
    active = int(abs(prev) >= 1 and prev * z > 0 and abs(z) < abs(prev))
    return dict(log_v=np.log(v), T=trend, Z=z, J=(log[30] - log[29]) / v,
                R=-z if active else 0., I=active, D=int(trend * z > 0))


def network(layers, values):
    """Use scalar arithmetic, with no call to either production predictor."""
    for i, (w, bias) in enumerate(layers):
        values = [float(b) + math.fsum(float(a) * float(x) for a, x in zip(row, values, strict=True))
                  for row, b in zip(w, bias, strict=True)]
        if i + 1 < len(layers):
            values = list(map(math.tanh, values))
    return values


def breakout(models, seed, raw):
    # Preserve the frozen float32 rounding of the selected linear layer.
    torch = models.torch
    mean, scale, cal, weight, bias, cutoff = models.head[seed]
    x = torch.tensor((raw - mean) / scale, dtype=torch.float32, device="cpu").reshape(1, 3)
    with torch.no_grad():
        prob = torch.addmm(bias, x, weight.T).sigmoid().item()
    # The frozen model calibrates a float32 NumPy array; retain the same
    # intermediate precision rather than promoting the scalar to float64.
    from scipy.special import expit, logit
    raw = np.array([prob], dtype=np.float32)
    calibrated = expit(cal["slope"] * logit(np.clip(raw, 1e-12, 1-1e-12)) + cal["intercept"])
    return float(calibrated[0]), cutoff


def recompute(models, f):
    raw = np.array([f["log_v"], abs(f["T"]), abs(f["Z"])])
    mu, sigma = models.head[42][:2]
    h = [*((raw - mu) / np.maximum(sigma, 1e-8)), f["I"], f["D"]]
    em = models.models
    x = (np.array([f["T"], f["Z"], f["J"], f["R"], *h]) - em._mean) / em._scale
    x[em._constant] = 0

    def single(net):
        return .5 + .5 * math.tanh(.5 * network(net, x)[0])

    for seed in SEEDS:
        b, cutoff = breakout(models, seed, raw)
        bank, one, routers, joint = em._models[seed]
        for arm in ARMS:
            probs = weights = None
            if arm == "S":
                p = single(one)
            else:
                local, gate = joint[arm] if arm in ("Nj", "Aj") else (bank, routers[arm])
                logits = network(gate, h) if gate is not None else [0.] * 4
                normal = [math.exp(v - max(logits)) for v in logits]
                weights = [v / math.fsum(normal) for v in normal]
                probs = [single(net) for net in local]
                p = math.fsum(v * w for v, w in zip(probs, weights, strict=True))
            signal = 0 if b < cutoff else 1 if p >= .55 else -1 if p <= .45 else 0
            reason = "BREAKOUT" if b < cutoff else {1:"LONG", -1:"SHORT", 0:"DIRECTION"}[signal]
            yield f"{arm}.{seed}", dict(h=h, b=b, cut=cutoff, experts=probs, weights=weights,
                                      p=p, up=b*p, down=b*(1-p), neither=1-b, call=signal, reason=reason)


def verify_forecasts(models, f, saved):
    need(set(saved) == KEYS, "incomplete forecasts")
    sides = {}
    for key, expected in recompute(models, f):
        record = saved[key]
        for name in ("b", "cut", "p", "up", "down", "neither"):
            v = record[name]
            need(0 <= v <= 1 and near(v, expected[name]), "forecast mismatch")
        need(near(record["up"] + record["down"] + record["neither"], 1), "joint mass")
        for name in ("h", "experts", "weights"):
            x, y = record[name], expected[name]
            if y is None:
                need(x is None, "single-network outputs")
            else:
                need(len(x) == len(y) and all(near(i, j) for i, j in zip(x, y)), "component mismatch")
                if name != "h":
                    need(all(0 <= i <= 1 for i in x), "invalid mixture")
        if record["weights"] is not None:
            need(near(sum(record["weights"]), 1), "invalid gate mass")
        need((record["call"], record["reason"]) == (expected["call"], expected["reason"]), "signal mismatch")
        sides[key] = expected["call"]
    return sides


def verify_events(db, t, sides):
    due = t + 100
    row = db.execute("SELECT t,exchange_ms,receive_ms,book_id,bid,ask FROM grid WHERE t=?", (due,)).fetchone()
    price = midpoint(row, due) if row and row[1] is not None else None
    got = {key: [] for key in KEYS}
    for ts, key, payload in db.execute("SELECT t,account,data FROM events WHERE t<=? ORDER BY t,rowid", (due,)):
        ev = json.loads(payload)
        need(key in got and ev["t"] == ts and ev["key"] == key and ts in (t, due), "unexpected early event")
        got[key].append(ev)
    for key, side in sides.items():
        events = got[key]
        if not side:
            need(not events, "event on abstention")
            continue
        need(len(events) == 2, "missing signal or settlement")
        sig, fill = events
        need(sig["event"] == "signal" and sig["side"] == side and sig["t"] == t and
             sig["due_ms"] == due and fill["side"] == side and fill["t"] == due, "signal timing")
        if price is None:
            need(fill["event"] == "cancel_entry", "entry across missed tick")
        else:
            need(fill["event"] == "entry" and fill["price"] == price and fill["equity"] == START and
                 fill["qty"] == side * START / price and fill["expiry_ms"] == due + 600000 and
                 fill["action"] == ("BUY OPEN" if side == 1 else "SELL SHORT"), "entry accounting")


def audit(folder, models):
    parity = json.loads((folder / "parity.json").read_text())
    pairs = {(run, seed) for run in (P3A, P3B) for seed in SEEDS}
    need(len(parity) == 6 and {(p["run"], p["seed"]) for p in parity} == pairs, "missing parity receipt")
    for p in parity:
        arms = ARMS[:4] if p["run"] == P3A else ARMS[4:]
        need(set(p["arms"]) == set(arms) and p["rows"] >= 96 and 0 <= p["max_abs_b"] <= 1e-6
             and 0 <= p["max_abs_p"] <= 1e-12, "invalid parity receipt")
    with connection(folder) as db:
        meta = dict(db.execute("SELECT k,v FROM meta"))
        need(json.loads(meta["signature"]) == json.loads(json.dumps(fingerprint(models, "PAPER", START))),
             "model or code fingerprint mismatch")
        for t, payload in db.execute("SELECT t,data FROM minutes ORDER BY t"):
            act = json.loads(payload)
            need(t % 60000 == 0 and act["t"] == t and
                 act["on_time"] is (t <= act["finished_ms"] < t + 100), "invalid decision timestamp")
            if act["on_time"]:
                break
        else:
            raise AuditFailure("no committed on-time decision")
        need(meta.get("first_decision_utc") == utc(t), "first decision marker")
        need(db.execute("SELECT max(t) FROM grid").fetchone()[0] >= t + 100, "next slot pending")
        f = rebuild(db, t)
        need(set(f) == set(act["features"]) and all(near(f[k], act["features"][k]) for k in f),
             "T0 features mismatch")
        sides = verify_forecasts(models, f, act["forecasts"])
        verify_events(db, t, sides)
    rows = summarize(folder)
    need(len(rows) == 18 and {r["account"] for r in rows} == KEYS and
         all(r["first_decision_utc"] == utc(t) and "HALTED" not in r["flags"] for r in rows),
         "account reconciliation failed")
    return dict(status="verified", first_decision_utc=utc(t), accounts=18, valid_slots=18001,
                elapsed_ms=act["finished_ms"] - t, forecast_parity=True, accounting=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "TradingUni")
    parser.add_argument("--dir", type=Path, default=Path(__file__).resolve().parent / "paper_state")
    parser.add_argument("--wait", type=int, default=0, help="maximum seconds for T0")
    args = parser.parse_args()
    if args.wait < 0:
        parser.error("--wait must be nonnegative")
    end = time.monotonic() + args.wait
    while True:
        status = heartbeat(args.dir)
        if status["stage"] == "ready":
            break
        if time.monotonic() >= end:
            print(json.dumps(status))
            return 2
        time.sleep(min(2, max(0, end - time.monotonic())))
    result = audit(args.dir, Frozen(args.root))
    time.sleep(1)
    final = heartbeat(args.dir)
    need(final["stage"] == "ready" and final["worker_pid"] == status["worker_pid"] and
         final["slot_ms"] > status["slot_ms"], "worker changed or stalled during acceptance")
    print(json.dumps(dict(**result, worker_pid=final["worker_pid"])))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        # Keep account, quote and model data out of error receipts.
        reason = str(exc) if isinstance(exc, AuditFailure) else type(exc).__name__
        print(json.dumps({"status": "failed", "reason": reason}))
        raise SystemExit(1)
