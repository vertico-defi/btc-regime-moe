"""Phase 3D post-replay diagnostics.

Interval-union attribution and ledger invariants adapted from authenticated
Phase 3C episodes3c.py. Only analyze already sealed, complete annual paths.
Value bins use isolated submissions, including zero-payoff cancellation.
Policy and episode gains use actual fills only. Never feed an outcome to a
decision. All time arithmetic is UTC milliseconds. NA denotes zero support.
"""
import argparse
from datetime import datetime, timezone
import csv
import gzip
import io
import math
import os
from pathlib import Path
import tempfile

import numpy as np


DAY = 86400000
STOP = 1767225600000
ATOL = 2e-10
ARMS = ("F", "A", "N")
RULES = ("native", "p20", "value", "matched")
KEYS = tuple(a+"@"+r for a in ARMS for r in RULES)
PAIRS = tuple(("N@value", k) for k in ("N@matched","N@native","N@p20","A@value"))
GATE_PAIRS = tuple(("N@"+r, "A@"+r) for r in RULES)
EDGES = np.array([-5., -2., -1., 0., 1., 2., 5.])
REASONS = ("hit", "timeout", "gap")
OUTCOMES = ("favorable", "adverse", "neither", "censored")
SIDES = (("all", 0), ("long", 1), ("short", -1))


def _check(condition, detail):
    if not condition:
        raise ValueError(detail)


def _ratio(x, n):
    return float(x) / n if n else math.nan


def _sum(x):
    return float(np.sum(x, dtype=np.float64))


def _count(mask):
    return int(np.count_nonzero(mask))


def _close(x, y, detail):
    _check(math.isclose(float(x), float(y), abs_tol=ATOL, rel_tol=0), detail)


def _write(path, fields, rows):
    """Atomically replace a private output, with deterministic gzip headers."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as stream:
            binary = gzip.GzipFile(filename="", mode="wb", fileobj=stream,
                                   compresslevel=4, mtime=0) if path.suffix == ".gz" else stream
            text = io.TextIOWrapper(binary, encoding="utf-8", newline="")
            try:
                writer = csv.writer(text, lineterminator="\n")
                writer.writerow(fields)
                writer.writerows(rows)
                text.flush()
            finally:
                text.detach()
                if binary is not stream:
                    binary.close()
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _threshold(key, native, cutoff):
    rule = key.split("@")[1]
    if rule == "p20":
        return .20
    if rule == "matched":
        return max(native, cutoff) if cutoff is not None else math.nan
    return native


def _side(p):
    return (p >= .55).astype(np.int8) - (p <= .45).astype(np.int8)


def _validate(key, a, t, B, expected, calendar, labels, end):
    """Validate identities, closure and independent fill-to-wealth accounting."""
    c = np.asarray(a["calls"])
    avail = np.asarray(a["available"])
    tr = np.asarray(a["trades"])
    _check(c.shape == avail.shape == t.shape and avail.dtype == bool
           and c.dtype.kind == "i" and np.all((c >= -1) & (c <= 1)),
           key + " action or availability vector")
    _check(np.array_equal(c, expected) and not np.any((c != 0) & ~calendar),
           key + " decision mask")
    _check(np.array_equal(a["orders"], avail & (c != 0)), key + " submitted mask")
    _check(tr.ndim == 1 and tr.dtype.names is not None, key + " structured ledger required")
    for field in ("index", "entry", "exit", "side", "gap_ms", "ret", "reason"):
        _check(field in tr.dtype.names, key + " missing ledger field " + field)
        kind = {"ret": "f", "reason": "SU"}.get(field, "iu")
        _check(tr[field].dtype.kind in kind and tr[field].ndim == 1, key + " invalid " + field)
    x = tr["index"].astype(np.int64, copy=False)
    _check(np.all((x >= 0) & (x < len(t))) and np.all(np.diff(x) > 0),
           key + " unsorted, duplicate or invalid origin")
    side = tr["side"]
    reason = tr["reason"].astype(str)
    ret = tr["ret"].astype(np.float64, copy=False)
    entry, exit_ = (tr[f].astype(np.int64, copy=False) for f in ("entry", "exit"))
    gap = tr["gap_ms"].astype(np.int64, copy=False)
    dur = exit_ - entry
    _check(np.all((side == 1) | (side == -1)) and np.all(side == c[x])
           and np.all(avail[x]), key + " mismatch between fill and entry instruction")
    _check(np.all(entry == t[x] + 100) and np.all(exit_ < end) and np.all(dur > 0)
           and np.all(exit_ % 100 == 0) and np.all(exit_[:-1] < t[x[1:]]),
           key + " invalid fill, exit, overlap or same-tick entry")
    _check(np.all(np.isin(reason, REASONS)) and np.all((gap >= 0) & (gap <= dur))
           and np.all(gap[reason != "gap"] == 0), key + " exit class or gap")
    _check(np.all(dur[reason == "timeout"] == 600100)
           and np.all((dur[reason == "hit"] >= 200) & (dur[reason == "hit"] <= 600100)),
           key + " timeout or barrier timing")
    lbl = labels[x]
    _check(np.all(lbl[reason == "hit"] > 0) and np.all(lbl[reason == "timeout"] == 0),
           key + " label contradicts observed exit")
    _check(np.all(np.isfinite(ret) & (ret > -1)), key + " nonpositive wealth factor")
    lg = np.log1p(ret)
    terminal = float(a["terminal"])
    _check(math.isfinite(terminal) and terminal > 0, key + " terminal equity")
    _close(_sum(lg), math.log(terminal), key + " log growth reconciliation")
    daily = np.asarray(a["daily"])
    _check(np.all(np.isfinite(daily)) and np.all(daily > -1), key + " daily returns")
    _close(_sum(np.log1p(daily)), math.log(terminal), key + " daily growth")
    _close(a["extrema"][4], 2*len(x), key + " turnover")
    _close(np.prod(1 + ret), terminal, key + " wealth reconciliation")
    # Occupied from the first decision after each entry through the exit
    # tick, including a minute exactly on the exit. A canceled order resolves
    # in 100 ms and blocks no subsequent minute.
    delta = np.zeros(len(t) + 1, dtype=np.int32)
    np.add.at(delta, x + 1, 1)
    np.add.at(delta, np.searchsorted(t, exit_, side="right"), -1)
    _check(np.array_equal(avail, np.cumsum(delta[:-1]) == 0), key + " availability mismatch")
    outcome = np.full(len(x), "censored", dtype="U9")
    outcome[lbl == 0] = "neither"
    correct = ((lbl == 1) & (side == 1)) | ((lbl == 2) & (side == -1))
    outcome[correct] = "favorable"
    outcome[(lbl > 0) & ~correct] = "adverse"
    return dict(c=c, avail=avail, ix=x, side=side, lg=lg, ret=ret, entry=entry,
                exit=exit_, gap=gap, dur=dur, reason=reason, outcome=outcome,
                terminal=terminal, orders=np.flatnonzero(avail & (c != 0)))


def _policy(key, a, B, native, cutoff, calendar, direction, length, tables):
    ix, lg, duration = a["ix"], a["lg"], a["dur"]
    n, known = len(ix), a["outcome"] != "censored"
    total, n_known = int(duration.sum()), _count(known)
    longs = int(duration[a["side"] == 1].sum())
    counts = {v: _count(a["reason"] == v) for v in REASONS}
    outcomes = {v: _count(a["outcome"] == v) for v in OUTCOMES}
    _check(sum(counts.values()) == sum(outcomes.values()) == n, key + " fill partition")
    _check(0 <= longs <= total <= length, key + " occupancy")
    timeout_ms = int(duration[a["reason"] == "timeout"].sum())
    tables["policy_exposure"].append(dict(
        policy=key, threshold=_threshold(key, native, cutoff),
        delta_native=_threshold(key, native, cutoff)-native,
        eligible=len(B), calendar=_count(calendar), days=length//DAY,
        candidates=_count(calendar & (direction != 0)),
        breakout=_count(calendar & (direction != 0) & (B >= _threshold(key, native, cutoff))),
        approved=_count(a["c"]), closed=n, gap_share=int(a["gap"].sum())/length,
        calls=_count(a["c"]), blocked=_count((a["c"] != 0) & ~a["avail"]),
        orders=len(a["orders"]), cancellations=len(a["orders"])-n, fills=n,
        **counts, **outcomes, exposure=total/length, long_share=longs/length,
        short_share=(total-longs)/length, flat_share=(length-total)/length,
        trades_per_day=n*DAY/length, holding_ms=total, mean_ms=_ratio(total, n),
        median_ms=float(np.median(duration)) if n else math.nan,
        gap_ms=int(a["gap"].sum()), timeout_ms=timeout_ms,
        timeout_exposure_share=_ratio(timeout_ms, total), known=n_known,
        sum_b_known=_sum(B[ix[known]]), mean_b_known=_ratio(_sum(B[ix[known]]), n_known),
        hit_rate=_ratio(outcomes["favorable"]+outcomes["adverse"], n_known),
        log_growth=_sum(lg), terminal=a["terminal"]))
    for col, categories, table in (("reason", REASONS, "exit_classes"),
                                    ("outcome", OUTCOMES, "outcome_classes")):
        for side, s in SIDES:
            mask = a["side"] == s if s else np.ones(n, dtype=bool)
            m = _count(mask)
            subtotal = 0.0
            for value in categories:
                chosen = mask & (a[col] == value)
                count = _count(chosen)
                logs = _sum(lg[chosen])
                subtotal += logs
                ret = a["ret"][chosen]
                durations = duration[chosen]
                wins, ms = _count(ret > 0), int(durations.sum())
                tables[table].append(dict(
                    policy=key, side=side, category=value, count=count, side_fills=m,
                    share=_ratio(count, m), holding_ms=ms, mean_ms=_ratio(ms, count),
                    median_ms=float(np.median(durations)) if count else math.nan,
                    wins=wins, win_rate=_ratio(wins, count), sum_return=_sum(ret),
                    mean_return=_ratio(_sum(ret), count), mean_bp=_ratio(10000*_sum(ret),count),
                    mean_log_bps=_ratio(logs*10000, count), log_growth=logs))
            _close(subtotal, _sum(lg[mask]), key + " attribution by " + col)


def _call_matrix(pair, a, b, common, tables):
    both = a["avail"] & b["avail"]
    for name, mask in (("common_screen", common), ("both_available", both & common)):
        code = 3*(a["c"][mask]+1) + (b["c"][mask]+1)
        counts = np.bincount(code, minlength=9).reshape(3, 3)
        n = len(code)
        changed = n - int(np.trace(counts))
        for i, j in np.ndindex(3, 3):
            tables["pair_calls"].append(dict(
                **pair, population=name, left_call=i-1, right_call=j-1,
                count=int(counts[i, j]), population_size=n,
                different=changed, different_share=_ratio(changed, n),
                opposite=int(counts[0,2]+counts[2,0]),
                trade_vs_skip=changed-int(counts[0,2]+counts[2,0])))


def _matching(pair, a, b, tables):
    """Match by exact origin (equivalent to exact entry ms) and side."""
    common_ix, ia, ib = np.intersect1d(a["ix"], b["ix"], assume_unique=True,
                                       return_indices=True)
    same = a["side"][ia] == b["side"][ib]
    matched, opposite = _count(same), _count(~same)
    for name in ("entry", "exit", "gap", "reason"):
        _check(np.array_equal(a[name][ia], b[name][ib]), "shared fill path mismatch " + name)
    _check(np.allclose(a["ret"][ia], np.where(same, 1, -1) * b["ret"][ib],
                       rtol=0, atol=ATOL), "shared fill payoff mismatch")
    both_orders = np.intersect1d(a["orders"], b["orders"], assume_unique=True)
    # A missing entry price cancels both accounts if both submitted.
    for obj in (a, b):
        present = np.intersect1d(obj["ix"], both_orders, assume_unique=True)
        _check(np.array_equal(present, common_ix), "asymmetric cancellation")
    summary = dict(**pair, matched=matched, opposite=opposite,
                   both_ordered=len(both_orders),
                   both_cancelled=len(both_orders)-len(common_ix))
    union = len(a["ix"])+len(b["ix"])-matched
    n_one, n_block, delta = 0, 0, 0.0
    for name, obj, other, shared, sign in (("left", a, b, ia, 1), ("right", b, a, ib, -1)):
        ix = obj["ix"]
        groups = np.full(len(ix), 2, dtype=np.int8)
        groups[~other["avail"][ix]] = 3
        groups[shared] = np.where(same, 0, 1)
        n_only = _count(groups >= 2)
        n_unmatched = n_only + opposite
        state = _count(groups == 3)
        n_one += n_only
        n_block += state
        summary.update({name+"_fills":len(ix), name+"_only":n_unmatched,
                        name+"_slot_only":n_only,
                        name+"_blocked_other":state, name+"_direct_only":n_only-state})
        for group, category in enumerate(("matched", "opposite", "direct_only", "other_occupied")):
            chosen = groups == group
            growth = _sum(obj["lg"][chosen])
            delta += sign * growth
            counter = other["c"][ix[chosen]]
            row = dict(**pair, account=name, category=category, count=_count(chosen),
                       same_screen=_count(counter == obj["side"][chosen]),
                       skip_screen=_count(counter == 0),
                       opposite_screen=_count(counter == -obj["side"][chosen]),
                       log_growth=growth, signed_contribution=sign*growth)
            for col, kinds in (("reason", REASONS), ("outcome", OUTCOMES)):
                for value in kinds:
                    sub = chosen & (obj[col] == value)
                    row[value] = _count(sub)
                    row[value+"_log"] = _sum(obj["lg"][sub])
            tables["entry_contributions"].append(row)
        _check(n_unmatched + matched == len(ix), "unclassified fill")
    _close(delta, math.log(a["terminal"])-math.log(b["terminal"]), "entry attribution")
    summary.update(union=union, empty_union=int(not union), jaccard=_ratio(matched, union),
                   one_sided=n_one, state_blocked=n_block, state_share=_ratio(n_block, n_one),
                   log_growth_delta=delta)
    tables["entry_matching"].append(summary)


def _episodes(pair, a, b, t, B, native, cutoff, end, folder, tables):
    """Independent interval-union sweep, checked against both-flat trigger times.

    For a missing fill, the account remains pending until exactly t+100.
    A trade occupies [t, exit] for entry eligibility. The union of occupied
    intervals in either account determines when divergence ends. The same
    call entered simultaneously is inert and excluded from that union.
    """
    starts = np.flatnonzero(a["avail"] & b["avail"] & (a["c"] != b["c"]))
    n = len(starts)
    sides = (("left", a, b, 1), ("right", b, a, -1))
    orders = {}
    events = []
    for side, obj, other, _ in sides:
        x = obj["orders"]
        relevant = ~other["avail"][x] | (obj["c"][x] != other["c"][x])
        # Every order either resolves after one tick as a cancellation or
        # terminates when the ledger position is closed on the grid.
        exits = t[x] + 100
        positions = np.searchsorted(x, obj["ix"])
        exits[positions] = obj["exit"]
        orders[side] = (x[relevant], relevant[positions])
        events.append((x[relevant], exits[relevant]))
    times = np.concatenate([ev[0] for ev in events])
    releases = np.concatenate([ev[1] for ev in events])
    order = np.argsort(times, kind="stable")
    times = times[order]
    releases = np.maximum.accumulate(releases[order])
    splits = np.flatnonzero(t[times[1:]] > releases[:-1]) + 1
    sweep_starts = times[np.r_[0, splits]] if len(times) else times
    stops = releases[np.r_[splits-1, len(times)-1]] if len(times) else releases
    _check(np.array_equal(starts, sweep_starts), "episode start or resynchronization mismatch")
    _check(np.all(stops < end), "unclosed episode")
    elapsed = stops - t[starts]
    delta = np.zeros(n)
    details = dict(start_ms=t[starts], stop_ms=stops, duration_ms=elapsed, b=B[starts],
                   left_tau=np.full(n, _threshold(pair["left"], native, cutoff)),
                   right_tau=np.full(n, _threshold(pair["right"], native, cutoff)),
                   left_call=a["c"][starts], right_call=b["c"][starts])
    components = {kind: np.zeros(n) for kind in REASONS + OUTCOMES}
    totals = {}
    for side, obj, other, sign in sides:
        submitted, trade_mask = orders[side]
        oid = np.searchsorted(starts, submitted, side="right")-1
        tid = np.searchsorted(starts, obj["ix"][trade_mask], side="right")-1
        trade_log = obj["lg"][trade_mask]
        ns = np.bincount(oid, minlength=n)
        nf = np.bincount(tid, minlength=n)
        lg = np.bincount(tid, weights=trade_log, minlength=n)
        delta += sign * lg
        # Include all suppressed instructions, even if neither could enter.
        blocked = np.flatnonzero((~obj["avail"]) & (obj["c"] != 0))
        nb = np.searchsorted(t[blocked], stops, side="right") - np.searchsorted(blocked, starts)
        extra = np.bincount(tid[obj["ix"][trade_mask] != starts[tid]], minlength=n)
        for tag, values in (("orders", ns), ("fills", nf), ("canceled", ns-nf),
                            ("later_fills", extra), ("blocked", nb), ("log_growth", lg)):
            details[side+"_"+tag] = values
            totals[side+"_"+tag] = values.sum().item()
        for col, classes in (("reason", REASONS), ("outcome", OUTCOMES)):
            category = obj[col][trade_mask]
            for kind in classes:
                mask = category == kind
                components[kind] += sign * np.bincount(tid[mask], weights=trade_log[mask],
                                                        minlength=n)
    for classes in (REASONS, OUTCOMES):
        _check(np.allclose(sum(components[c] for c in classes), delta, rtol=0, atol=ATOL),
               "episode components do not partition growth")
    _close(_sum(delta), math.log(a["terminal"])-math.log(b["terminal"]),
           "episodes do not explain differential growth")
    details["log_growth_delta"] = delta
    for name, vector in components.items():
        details[name+"_delta"] = vector
        totals[name+"_delta"] = _sum(vector)
    abs_growth = np.abs(delta)
    max_change = float(np.max(abs_growth, initial=0))
    tables["episode_summary"].append(dict(
        **pair, episodes=n, unclosed=0, duration_ms=int(elapsed.sum()),
        mean_ms=_ratio(int(elapsed.sum()), n),
        median_ms=float(np.median(elapsed)) if n else math.nan,
        positive=_count(delta > 0), negative=_count(delta < 0), zero=_count(delta == 0),
        log_growth_delta=_sum(delta), absolute_change=_sum(abs_growth),
        largest_abs_change=max_change, largest_share=_ratio(max_change, _sum(abs_growth)),
        **totals))
    for i, j in np.ndindex(3, 3):
        if i == j:
            continue
        mask = (a["c"][starts] == i-1) & (b["c"][starts] == j-1)
        row = dict(**pair, left_call=i-1, right_call=j-1, episodes=_count(mask),
                   duration_ms=int(elapsed[mask].sum()), log_growth_delta=_sum(delta[mask]))
        for name, vector in components.items():
            row[name+"_delta"] = _sum(vector[mask])
        tables["episode_direction"].append(row)
    path = folder / (pair["left"]+"__"+pair["right"]+".csv.gz")
    _write(path, details.keys(), zip(*details.values(), strict=True))


def verify(outdir: Path):
    """Check compact CSV evidence without access to any private ledger.

    This does not rebuild market decisions, individual episodes or quantiles.
    Returns the verified row counts, with an exception on any failed identity.
    """
    folder = Path(outdir)
    counts = {}

    def table(name, *key):
        with (folder / (name+".csv")).open(encoding="utf-8", newline="") as src:
            rows = {}
            for row in csv.DictReader(src):
                pk = tuple(row[k] for k in key)
                _check(pk not in rows and None not in row and None not in row.values(),
                       name + " duplicate key or malformed row")
                rows[pk] = {k:(float(v) if v != "NA" else math.nan) for k, v in row.items() if k not in key}
        counts[name] = len(rows)
        return rows

    def ratio(value, x, n):
        if n:
            _close(value, x/n, "ratio mismatch")
        else:
            _check(math.isnan(value) and x == 0, "unsupported ratio")

    def total(rows, field):
        return math.fsum(r[field] for r in rows)

    arm_keys = KEYS
    policies = table("policy_exposure", "policy")
    _check(set(policies) == {(k,) for k in arm_keys}, "exposure registry")
    exits = table("exit_classes", "policy", "side", "category")
    labels = table("outcome_classes", "policy", "side", "category")
    for policy in arm_keys:
        row = policies[policy,]
        _check(row["eligible"] >= row["calendar"] >= row["candidates"] >= row["breakout"]
               >= row["approved"] >= row["orders"] >= row["fills"] == row["closed"] >= 0,
               "funnel")
        _close(row["approved"], row["calls"], "approved tally")
        _close(row["trades_per_day"]*row["days"], row["fills"], "daily count")
        _close(row["gap_share"], row["gap_ms"]/(row["days"]*DAY), "gap time")
        _close(row["orders"], row["fills"]+row["cancellations"], "orders")
        _close(row["calls"], row["orders"]+row["blocked"], "blocked calls")
        _close(row["exposure"], row["long_share"]+row["short_share"], "exposure")
        _close(row["flat_share"] + row["exposure"], 1, "flat")
        _close(row["known"]+row["censored"], row["fills"], "known outcomes")
        _close(math.log(row["terminal"]), row["log_growth"], "policy log growth")
        ratio(row["mean_b_known"], row["sum_b_known"], row["known"])
        ratio(row["hit_rate"], row["favorable"]+row["adverse"], row["known"])
        ratio(row["timeout_exposure_share"], row["timeout_ms"], row["holding_ms"])
        ratio(row["mean_ms"], row["holding_ms"], row["fills"])
        _close(row["timeout_ms"], exits[policy,"all","timeout"]["holding_ms"], "timeout exposure")
        for parts, classes in ((exits, REASONS), (labels, OUTCOMES)):
            _check(len(parts) == len(policies)*3*len(classes), "class registry")
            all_rows = [parts[policy,"all",k] for k in classes]
            for field in ("count", "holding_ms", "log_growth"):
                _close(total(all_rows, field), row["fills" if field=="count" else field], field)
            for k in classes:
                both = parts[policy,"all",k]
                _close(both["count"], row[k], "class count")
                children = [parts[policy,side,k] for side in ("long", "short")]
                for field in ("count", "wins", "holding_ms", "sum_return", "log_growth"):
                    _close(total(children, field), both[field], "direction "+field)
            for side, _ in SIDES:
                group = [parts[policy,side,k] for k in classes]
                for r in group:
                    n = r["count"]
                    _check(0 <= r["wins"] <= n and n.is_integer(), "invalid class support")
                    _close(r["side_fills"], total(group, "count"), "side support")
                    ratio(r["share"], n, r["side_fills"])
                    ratio(r["mean_ms"], r["holding_ms"], n)
                    ratio(r["win_rate"], r["wins"], n)
                    ratio(r["mean_return"], r["sum_return"], n)
                    ratio(r["mean_bp"], r["sum_return"]*10000, n)
                    ratio(r["mean_log_bps"], r["log_growth"]*10000, n)

    matches = table("entry_matching", "left", "right")
    entries = table("entry_contributions", "left", "right", "account", "category")
    calls = table("pair_calls", "left", "right", "population", "left_call", "right_call")
    episodes = table("episode_summary", "left", "right")
    dirs = table("episode_direction", "left", "right", "left_call", "right_call")
    expected = ep_pairs = set(PAIRS)
    _check(set(matches) == expected and len(entries) == len(expected)*8, "pair registry")
    _check(len(calls) == len(GATE_PAIRS)*18, "call table size")
    _check(set(episodes) == ep_pairs and len(dirs) == len(ep_pairs)*6, "episode registry")
    actions = ("-1","0","1")
    for pair in expected:
        left, right = pair
        l, r = policies[left,], policies[right,]
        m = matches[pair]
        delta = l["log_growth"]-r["log_growth"]
        _close(m["log_growth_delta"], delta, "matched growth")
        _close(m["union"], l["fills"]+r["fills"]-m["matched"], "union")
        ratio(m["jaccard"], m["matched"], m["union"])
        ratio(m["state_share"], m["state_blocked"], m["one_sided"])
        for side, account, sign in (("left", l, 1), ("right", r, -1)):
            values = [entries[pair+(side,k)] for k in
                      ("matched", "opposite", "direct_only", "other_occupied")]
            _close(total(values, "count"), account["fills"], "entry count")
            _close(total(values, "signed_contribution"), sign*account["log_growth"], "signed growth")
            _close(m[side+"_only"]+m["matched"], account["fills"], "unmatched entries")
            _close(m["matched"], values[0]["count"], "matched count")
            _close(m["opposite"], values[1]["count"], "opposite count")
            _close(m[side+"_blocked_other"], values[3]["count"], "state count")
            for value in values:
                for classes in (REASONS, OUTCOMES):
                    _close(sum(value[k] for k in classes), value["count"], "entry class count")
                    _close(sum(value[k+"_log"] for k in classes), value["log_growth"], "entry class log")
        if pair in ep_pairs:
            e = episodes[pair]
            group = [dirs[pair+(i,j)] for i in actions for j in actions if i != j]
            _close(e["unclosed"], 0, "unclosed episodes")
            _close(e["log_growth_delta"], delta, "episode delta")
            _close(e["positive"]+e["negative"]+e["zero"], e["episodes"], "episode direction")
            _close(e["left_log_growth"]-e["right_log_growth"], delta, "episode growth")
            for field in ("episodes","duration_ms","log_growth_delta"):
                _close(total(group, field), e[field], "episode "+field)
            for classes in (REASONS, OUTCOMES):
                _close(sum(e[k+"_delta"] for k in classes), delta, "episode class log")
                for k in classes:
                    _close(total(group, k+"_delta"), e[k+"_delta"], "episode class contribution")
    for pair in GATE_PAIRS:
        for pop in ("common_screen","both_available"):
            group = [calls[pair+(pop,i,j)] for i in actions for j in actions]
            n = total(group, "count")
            changed = n - sum(calls[pair+(pop,i,i)]["count"] for i in actions)
            for rec in group:
                _close(rec["population_size"], n, "call support")
                _close(rec["different"], changed, "call changes")
                ratio(rec["different_share"], changed, n)
                opposite = sum(calls[pair+(pop,i,j)]["count"] for i,j in [("-1","1"),("1","-1")])
                _close(rec["opposite"], opposite, "opposite")
                _close(rec["trade_vs_skip"], changed-opposite, "trade versus skip")

    bins = table("value_bins", "arm", "bin")
    groups = table("value_groups", "arm", "side", "group")
    profiles = table("support", "arm", "side")
    _check((len(bins),len(groups),len(profiles)) == (24,27,9), "support rows")
    additive = ("total","n","unknown","accepted","zero","canceled","fills","timeout",
                "gap","hit","known","censored","favorable","adverse","neither",
                "sum_pred","sum_actual","sum_abs","sum_sq","sum_sq_constant","gap_sum_bp")
    for row in list(bins.values()) + list(groups.values()):
        n = row["n"]
        for field in additive[:14]:
            _check(row[field] >= 0 and row[field].is_integer(),"invalid candidate count")
        _check(row["total"] == n + row["unknown"] and n >= row["accepted"] + row["zero"],
               "candidate denominator")
        _check(n == row["fills"] + row["canceled"] and row["known"]+row["censored"] == row["fills"],
               "submitted targets")
        _check(row["hit"] == row["favorable"]+row["adverse"] and
               row["hit"]+row["neither"] == row["known"], "hit partition")
        _check(row["timeout"] + row["gap"] <= row["fills"], "exit support")
        for a,b in (("pred_bp","sum_pred"),("actual_bp","sum_actual"),
                    ("mae_bp","sum_abs"),("mse_constant","sum_sq_constant")):
            ratio(row[a],row[b],n)
        ratio(row["bias_bp"],row["sum_bias"],n)
        _check(math.isclose(row["sum_bias"],row["sum_pred"]-row["sum_actual"],
                            abs_tol=1e-7,rel_tol=1e-11),"bias sum")
        ratio(row["rmse_bp"]**2,row["sum_sq"],n)
        ratio(row["hit_rate"],row["hit"],row["known"])
        ratio(row["favorable_share"],row["favorable"],row["hit"])
        ratio(row["timeout_share"],row["timeout"],row["fills"])
        ratio(row["gap_mean_bp"],row["gap_sum_bp"],row["gap"])
    for arm in ARMS:
        b = [bins[arm, "b"+str(i)] for i in range(8)]
        all_group = groups[arm,"all","all"]
        for i,row in enumerate(b):
            if i!=4:
                _check(row["zero"]==0,"zero wrong bin")
            _check(row["accepted"]==(0 if i<4 else row["n"]-row["zero"]),"strict veto")
        _check(all_group["total"] == policies[arm+"@native",]["approved"], "candidate pool")
        _check(all_group["accepted_total"] == policies[arm+"@value",]["approved"],"accepted pool")
        for side,_ in SIDES:
            profile = profiles[arm, side]
            base = groups[arm,side,"all"]
            passed, skipped = [groups[arm,side,k] for k in ("accepted","vetoed")]
            _check(base["total"] == profile["total"] and base["n"] == profile["settled"],
                   "profile support")
            _check(passed["n"] == base["accepted"] and passed["total"] == base["accepted_total"],
                   "strict acceptance")
            _check(skipped["accepted_total"] == 0 and skipped["zero"] == base["zero"],"veto group")
            for f in additive:
                _check(math.isclose(passed[f]+skipped[f],base[f],abs_tol=1e-7,rel_tol=1e-11),
                       "value partition "+f)
        for f in additive:
            for parts in (b, [groups[arm,s,"all"] for s in ("long","short")]):
                _check(math.isclose(total(parts,f),all_group[f],abs_tol=1e-7,rel_tol=1e-11),
                       "value group sum "+f)
    return counts


def _corr(a, b):
    if len(a) < 2 or np.ptp(a) == 0 or np.ptp(b) == 0:
        return None
    return float(np.corrcoef(a,b)[0,1])


def support(c, hypo, p, mask, score=None):
    """JSON safe summaries for each side over the requested scanned origins.

    The caller supplies the ex-ante directional mask. Settled excludes
    unresolved fills and includes cancelled submissions at zero payoff.
    """
    s = _side(p)
    mask = np.asarray(mask,dtype=bool) & (s != 0)
    out = []
    for side, sign in SIDES:
        j = np.flatnonzero(mask if sign == 0 else mask & (s == sign))
        r = hypo["reason"][j]
        _check(np.isin(r,["unsettled","cancel","gap","timeout","hit"]).all(),"missing candidate scan")
        hit = hypo["first_hit"][j]
        closed = np.isin(r, REASONS)
        done = closed | (r=="cancel")
        _check(np.array_equal(done,hypo["settled_ms"][j]>=0),"candidate settlement mismatch")
        b = c["B"][j].astype(float)
        m = 2*np.where(s[j]>0,p[j],1-p[j])-1
        features = (b,m,b*m)
        cols = ("b","m","bm")
        w = dict(side=side,total=len(j),settled=_count(done),canceled=_count(r=="cancel"),
                 unresolved=_count(~done),known=_count(closed & (hit!=-2)),
                 censored=_count(closed & (hit==-2)),fills=_count(closed),
                 below_native=_count(b<c["native"]),native=float(c["native"]),
                 timeout=_count(r=="timeout"),gap=_count(r=="gap"))
        for k,x in zip(cols,features):
            w[k+"_min"] = float(x.min()) if len(j) else None
            w[k+"_max"] = float(x.max()) if len(j) else None
        for a,d in ((0,1),(0,2),(1,2)):
            w["corr_"+cols[a]+"_"+cols[d]] = _corr(features[a],features[d])
        if score is not None:
            v = np.asarray(score)[j]
            _check(np.isfinite(v).all(),"nonfinite screening score")
            quantiles = np.quantile(v,[0,.1,.5,.9,1]).tolist() if len(v) else [None]*5
            w.update(zip(("v_min","v_p10","v_p50","v_p90","v_max"),quantiles))
        out.append(w)
    return out


def _summary(s,score,hypo,selection,base_mean):
    idx = np.flatnonzero(selection)
    ready = hypo["settled_ms"][idx] >= 0
    j = idx[ready]
    v = score[j]
    y = (10000*s[j].astype(float))*hypo["ret_long"][j]
    r = hypo["reason"][j]
    h = hypo["first_hit"][j]
    filled = np.isin(r,REASONS)
    _check(np.isfinite(y).all() and (y[r=="cancel"]==0).all(), "invalid submission return")
    known = filled & (h != -2)
    favorable = _count(known & (h == s[j]))
    adverse = _count(known & (h == -s[j]))
    hits = favorable + adverse
    n = len(j)
    err = v-y
    return dict(total=len(idx),n=n,unknown=len(idx)-n,accepted_total=_count(score[idx]>0),
                accepted=_count(v>0),zero=_count(v==0),canceled=_count(r=="cancel"),
                fills=_count(filled),gap=_count(r=="gap"),timeout=_count(r=="timeout"),
                hit=hits,known=_count(known),censored=_count(filled & ~known),
                favorable=favorable,adverse=adverse,neither=_count(known & (h==0)),
                sum_pred=_sum(v),sum_actual=_sum(y),sum_abs=_sum(abs(err)),
                sum_sq=_sum(err*err),sum_bias=_sum(err),sum_sq_constant=_sum((base_mean-y)**2),
                gap_sum_bp=_sum(y[r=="gap"]),gap_mean_bp=_ratio(_sum(y[r=="gap"]),_count(r=="gap")),
                pred_bp=_ratio(_sum(v),n),actual_bp=_ratio(_sum(y),n),
                bias_bp=_ratio(_sum(err),n),mae_bp=_ratio(_sum(abs(err)),n),
                rmse_bp=math.sqrt(_ratio(_sum(err*err),n)),
                mse_constant=_ratio(_sum((base_mean-y)**2),n),
                hit_rate=_ratio(hits,_count(known)),favorable_share=_ratio(favorable,hits),
                timeout_share=_ratio(_count(r=="timeout"),_count(filled)))


def _values(c, hypo, p, score, model, arm, calendar, tables):
    s = _side(p)
    mask = calendar & (s!=0) & (c["B"] >= c["native"])
    bins = np.searchsorted(EDGES, score, side="right")
    baseline = float(model["y_mean"])
    for i in range(8):
        tables["value_bins"].append(dict(arm=arm,bin="b"+str(i),
             **_summary(s,score,hypo,mask & (bins==i),baseline)))
    m = 2*np.where(s>0,p,1-p)-1
    for row in support(c,hypo,p,mask,score):
        side = row["side"]
        sign = dict(SIDES)[side]
        side_mask = mask if not sign else mask & (s==sign)
        row["all_directional"] = _count(calendar & ((s!=0) if not sign else (s==sign)))
        row["below_screen_directional"] = row["all_directional"] - row["total"]
        for i,(name,feat) in enumerate(zip(("b","m","bm"),(c["B"],m,c["B"]*m))):
            row[name+"_outside_fit"] = _count(side_mask &
                ((feat < model["xmin"][i]) | (feat > model["xmax"][i])))
        tables["support"].append(dict(arm=arm,**row))
        for group,sel in (("all",side_mask),("accepted",side_mask & (score>0)),
                          ("vetoed",side_mask & (score<=0))):
            tables["value_groups"].append(dict(arm=arm,side=side,group=group,
                **_summary(s,score,hypo,sel,baseline)))


def _save_npz(dest, data):
    fd,name=tempfile.mkstemp(dir=dest.parent,prefix=".trace-")
    try:
        with os.fdopen(fd,"wb") as stream:
            np.savez_compressed(stream,**data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name,dest)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def analyze(dest, c, accounts, hypo, model, scores):
    """Materialize aggregate diagnostic evidence and a strictly private inspection trace."""
    dest = Path(dest)
    dest.mkdir(parents=True,exist_ok=True)
    t, b, native = c["t"], c["B"], float(c["native"])
    lo, end, cutoff = c["lo"], c["end"], model["cutoff"]
    _check(0 <= lo < end <= STOP and t.shape==b.shape and len(t) and t[0]>=lo and t[-1]<end
           and (t%60000==0).all() and (np.diff(t)>0).all(), "clock")
    _check((end-lo)%DAY==0 and set(accounts)==set(KEYS),"period or policy registry")
    _check(0 < native < .20 and ((0<=b)&(b<=1)).all(), "breakout")
    _check(cutoff is None or 0<=cutoff<=1, "frequency cutoff")
    calendar = t+600200 < end
    raw = hypo["first_hit"]
    labels = np.select([raw==1,raw==-1,raw==0],[1,2,0],default=-1).astype(np.int8)
    tables = {name: [] for name in (
        "policy_exposure", "exit_classes", "outcome_classes", "pair_calls",
        "entry_matching", "entry_contributions", "episode_summary", "episode_direction",
        "value_bins", "value_groups", "support")}
    traces = dict(t=t,b=b,native=native,year=int(model["year"]),seed=int(model["seed"]),
                  cutoff=np.nan if cutoff is None else float(cutoff))
    objects = {}
    for arm in ARMS:
        p = c["ps"][arm]
        v = scores[arm]
        _check(t.shape==p.shape==v.shape and ((p>=0)&(p<=1)).all() and np.isfinite(v).all(),
               "probabilities or scores")
        _values(c,hypo,p,v,model,arm,calendar,tables)
        direction = _side(p)
        traces["p_"+arm],traces["v_"+arm] = p,v
        for rule in RULES:
            k = arm+"@"+rule
            acct = accounts[k]
            threshold = _threshold(k,native,cutoff)
            expected = np.where(calendar & (b>=threshold) & ((v>0) if rule=="value" else True),
                                direction,0)
            a = _validate(k,acct,t,b,expected,calendar,labels,end)
            _check(len(acct["daily"])==(end-lo)//DAY, "daily date count")
            x = a["ix"]
            if "labels" in c:
                _check(np.array_equal(labels[x],c["labels"][x]), "archived first-hit mismatch")
            _check(np.array_equal(hypo["entry_ms"][x],a["entry"])
                   and np.array_equal(hypo["exit_ms"][x],a["exit"])
                   and np.array_equal(hypo["reason"][x],a["reason"])
                   and np.allclose(hypo["ret_long"][x]*a["side"],a["ret"],rtol=0,atol=ATOL),
                   "isolated trade disagrees with ledger")
            _check(np.array_equal(x, a["orders"][hypo["entry_ms"][a["orders"]]>=0]),
                   "submission/fill mismatch")
            objects[k] = a
            _policy(k,a,b,native,cutoff,calendar,direction,end-lo,tables)
            traces["trades_"+k] = acct["trades"]
            traces["calls_"+k] = a["c"]
            traces["avail_"+k] = a["avail"]
            traces["outcome_"+k] = a["outcome"]
    for left,right in PAIRS:
        pair = dict(left=left,right=right)
        a,d = objects[left],objects[right]
        _matching(pair,a,d,tables)
        _episodes(pair,a,d,t,b,native,cutoff,end,dest.parent/"private_episodes",tables)
    for left,right in GATE_PAIRS:
        common = calendar & (b >= _threshold(left,native,cutoff))
        _call_matrix(dict(left=left,right=right),objects[left],objects[right],common,tables)
    def printable(value):
        return "NA" if value is None or (isinstance(value,float) and math.isnan(value)) else value
    for name,records in tables.items():
        fields = tuple(records[0])
        _check(all(tuple(row) == fields for row in records), name+" schema")
        _write(dest/(name+".csv"),fields,([printable(v) for v in x.values()] for x in records))
    _save_npz(dest.parent/"private_trace.npz",traces)
    return verify(dest)


def _utc(ms):
    return datetime.fromtimestamp(int(ms)/1000, tz=timezone.utc).isoformat(
        timespec="milliseconds").replace("+00:00","Z")


def inspect(root, argv):
    """Read the selected private annual trace. No account is run from here."""
    parser = argparse.ArgumentParser(description="Review a completed Phase 3D historical decision")
    parser.add_argument("--year",type=int,choices=(2024,2025),required=True)
    parser.add_argument("--seed",type=int,choices=(42,43,44),required=True)
    parser.add_argument("--arm",choices=ARMS,required=True)
    parser.add_argument("--screen",choices=RULES,required=True)
    parser.add_argument("--last",type=int,default=10)
    parser.add_argument("--at","--utc",help="exact UTC timestamp, e.g. 2024-01-02T03:04:00Z")
    parser.add_argument("--event",choices=("entry","veto","blocked","skip","exit","cancel"))
    opts = parser.parse_args(argv)
    if opts.last<1 or opts.last>10000 or (opts.at and opts.event):
        parser.error("Use --last 1..10000. Use either --at or --event.")
    path = (Path(root)/"cells"/f"fold{opts.year-2022}_seed{opts.seed}"/"private_trace.npz")
    key = opts.arm+"@"+opts.screen
    other = opts.arm+("@matched" if opts.screen=="value" else "@value")
    with np.load(path,allow_pickle=False) as z:
        _check(int(z["year"])==opts.year and int(z["seed"])==opts.seed,"inspection key")
        t,b,native,p,v = z["t"],z["b"],float(z["native"]),z["p_"+opts.arm],z["v_"+opts.arm]
        cutoff = None if np.isnan(z["cutoff"]) else float(z["cutoff"])
        calls, avail = z["calls_"+key],z["avail_"+key]
        tr, outcomes = z["trades_"+key],z["outcome_"+key]
        alt, alt_free = z["calls_"+other],z["avail_"+other]
    end = int(datetime(opts.year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
    _check(t[-1]<end<=STOP,"inspection boundary")
    side = _side(p)
    filled = np.zeros(len(t),bool)
    filled[tr["index"]] = True
    is_order = avail & (calls!=0)
    ids = np.arange(len(t))
    if opts.at:
        dt = datetime.fromisoformat(opts.at.replace("Z","+00:00"))
        if dt.tzinfo is None or dt.utcoffset().total_seconds() or dt.microsecond%1000:
            parser.error("Specify UTC to millisecond precision with Z or +00:00")
        ms = round(dt.timestamp()*1000)
        if dt.year != opts.year:
            parser.error("Requested instant must fall in the selected year")
        ix = np.searchsorted(t,ms)
        if ix == len(t) or t[ix] != ms:
            print("No eligible decision at this time. Adjacent available UTC decisions:")
            print(" ".join(_utc(ts) for ts in t[max(0,ix-1):ix+1]))
            exits = np.flatnonzero(tr["exit"]==ms)
            if not len(exits):
                return
            print("This instant is an actual exit. Showing the linked decision.")
            ids = tr["index"][exits]
        else:
            ids = np.array([ix])
    elif opts.event:
        veto = (side!=0) & (b>=native) & (t+600200<end) & (v<=0)
        mask = {"entry":filled,"exit":filled, "blocked":(~avail)&(calls!=0),
                "cancel":is_order&~filled, "skip":calls==0,
                "veto":veto if opts.screen=="value" else (side!=0)&(calls==0)&(t+600200<end)
                }[opts.event]
        ids = ids[mask]
    print(f"LOCAL HISTORY | {key} | {opts.year} | seed {opts.seed} | gross midpoint")
    print(f"Native floor {native:.12g} | matched c {cutoff if cutoff is not None else 'OFF'}")
    if not len(ids):
        print("No matching events.")
    names = {1:"LONG",0:"SKIP",-1:"SHORT"}
    tau = _threshold(key,native,cutoff)
    for i in ids[-opts.last:]:
        s = int(side[i])
        q = float(p[i] if s>0 else 1-p[i])
        m = 2*q-1
        decision = "ENTER"
        if t[i]+600200>=end: decision="YEAR-END GUARD"
        elif not s: decision="DIRECTION BAND"
        elif b[i]<(.2 if opts.screen=="p20" else native): decision="BREAKOUT FLOOR"
        elif opts.screen=="value" and v[i]<=0: decision="NONPOSITIVE VALUE"
        elif opts.screen=="matched" and not (b[i]>=tau): decision="MATCHED CUTOFF"
        elif not avail[i]: decision="STATE BLOCK"
        pos = np.searchsorted(tr["entry"],t[i],side="right")-1
        state = "FLAT"
        if not avail[i]:
            _check(pos>=0 and tr["exit"][pos]>=t[i],"invalid inspection position")
            state = ("EXIT-SLOT LOCK" if tr["exit"][pos]==t[i]
                     else names[int(tr["side"][pos])])
        products = f"q={q:.8f} m={m:.8f} b*m={b[i]*m:.8f} v={v[i]:+.6f}bp" if s else "q,m,b*m,v=N/A (no side)"
        print(_utc(t[i]),state,f"b={b[i]:.8f} p={p[i]:.8f}",names[s],products)
        print(f"  Rule {opts.screen} floor {tau if np.isfinite(tau) else 'OFF'}"
              f" | {decision} | {other} {names[int(alt[i])]} {'FREE' if alt_free[i] else 'BLOCKED'}")
        print("  Later actual outcome:")
        if filled[i]:
            j = np.searchsorted(tr["index"],i)
            print("   ",_utc(tr["entry"][j]),"to",_utc(tr["exit"][j]),outcomes[j],
                  tr["reason"][j],f"return={tr['ret'][j]:+.6%}")
        elif is_order[i]:
            print("    Entry canceled",_utc(t[i]+100))
        else:
            print("    No order from this decision.")
        if pos>=0 and tr["exit"][pos]==t[i]:
            print("    Same-slot exit from decision",_utc(t[tr["index"][pos]]),
                  tr["reason"][pos],f"return={tr['ret'][pos]:+.6%}")
