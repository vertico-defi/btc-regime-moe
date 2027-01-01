"""Reproduce the last three live feature rows using durable public books and provenance."""
import hashlib
import json
import sqlite3
import sys
import zlib
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.path.insert(0, str(HERE))
from status import utc, view


def require(test, message):
    if not test:
        raise ValueError(message)


def verify_origins(paper, capture, transforms):
    sys.path.insert(0, str(PROJECT / "experiments/gate_moe_forward_expanded/src"))
    from features import Clock

    with closing(view(paper)) as db:
        db.execute("ATTACH DATABASE ? AS capture", (capture.resolve().as_uri() + "?mode=ro",))
        session, first = db.execute("SELECT id, first_slot FROM sessions ORDER BY rowid DESC LIMIT 1").fetchone()
        actions = {t: json.loads(zlib.decompress(b)) for t, b in db.execute(
            "SELECT t,payload FROM decisions WHERE t>=? ORDER BY t DESC LIMIT 3", (first,))}
        require(len(actions) == 3 and max(actions) - min(actions) == 120_000, "three consecutive decisions required")
        start = min(actions) - 1_800_000
        require(start >= first, "history crosses the writer session")
        end = max(actions)
        transform = transforms.read_bytes()
        require(hashlib.sha256(transform).hexdigest() == "26301197e63d40bee25025f2ff5f834ac23a988b935d976ff522b81de38505a2",
                "frozen fold 3 seed 42 transformation changed")
        params = json.loads(transform)
        clock = Clock(params["mean"], params["std"])
        fields = ("exchange_ms", "receive_ms", "id", "bid", "bid_size", "ask", "ask_size")
        counts = {"sampled": 0, "observed_feature_only": 0, "carried_feature_only": 0}
        # Only the closed decision window is read. No historical fitting or new account steps.
        for minute in range(start, end + 100, 60_000):
            last = min(minute + 59_900, end)
            books = {}
            for t, ns, stream, epoch, raw in db.execute(
                    "SELECT t,capture_ns,stream,epoch,quote FROM capture.frame WHERE t BETWEEN ? AND ? ORDER BY t",
                    (minute - 2000, last)):
                require(0 <= ns - t * 1_000_000 < 100_000_000, "capture beyond slot deadline")
                books[t] = (stream, epoch, json.loads(raw) if raw else None)
            ticks = {r[0]: r[1:] for r in db.execute(
                "SELECT t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks WHERE t BETWEEN ? AND ?",
                (minute, last))}
            marks = {r[0]: r[1:] for r in db.execute(
                "SELECT t,kind,source_t,exchange_ms,receive_ms,book_id FROM continuity_slots WHERE session=? AND t BETWEEN ? AND ?",
                (session, minute, last))}
            for t in range(minute, last + 100, 100):
                row = ticks.get(t)
                if row and row[0] is not None:
                    require(t not in marks, "dual origin classification")
                    q = books[t][2]
                    require(q is not None and tuple(str(q[k]) for k in fields) == tuple(map(str, row)),
                            "observed tick differs from public recorder")
                    counts["sampled"] += 1
                else:
                    require(t in marks, "missing causal feature slot in an accepted origin")
                    kind, source, x, recv, key = marks[t]
                    stream, epoch, q = books[source]
                    require(q is not None and x == q["exchange_ms"] and recv == q["receive_ms"] and key == str(q["id"]),
                            "feature source differs from public recorder")
                    require(x <= recv <= source <= t <= x + 2000, "noncausal or stale carried quote")
                    if kind == "carried":
                        require(source < t, "carry is not older than its destination")
                        for stamp in range(source + 100, t, 100):
                            if stamp in books:
                                ident, connection, seen = books[stamp]
                                require((ident, connection) == (stream, epoch) and seen is not None,
                                        "carry across known disconnect")
                        counts["carried_feature_only"] += 1
                    else:
                        require(kind == "observed" and source == t, "unrecognized feature provenance")
                        counts["observed_feature_only"] += 1
                actual = clock.tick(t, q)
                if t in actions:
                    require(actual is not None, "frozen clock found an ineligible origin")
                    required = {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in actual.items()}
                    a = actions[t]
                    require(required == a["features"], "frozen feature parity")
                    require(a["on_time"] and set(a["predictions"]) == {"VOL", "NET", "FIX", "GATE", "REG"}
                            and 0 <= a["finished_ms"] - t < 100, "five-policy deadline")
        return {"decisions_utc": list(map(utc, sorted(actions))), "feature_slots": sum(counts.values()),
                "provenance": counts, "exact_frozen_feature_parity": True}


if __name__ == "__main__":
    prod = PROJECT / "experiments/gate_moe_forward_five/production"
    folder = json.loads((prod / "generation.json").read_bytes())["folder"]
    print(json.dumps(verify_origins(prod / folder / "paper.sqlite3", HERE / "state/capture.sqlite3",
                                    PROJECT / "experiments/gate_hierarchical_moe/runs/phase1/fold3_seed42/transforms.json")))
