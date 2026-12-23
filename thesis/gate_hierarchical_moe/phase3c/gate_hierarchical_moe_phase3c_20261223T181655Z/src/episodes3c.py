"""Historical ledger analysis for Phase 3C A3 and B2.

Passed arrays are complete, closed year replays, never an input to a trading
decision. All time arithmetic uses integer UTC milliseconds. A policy's side
is signed +1/-1. Label -1 is unknown and is kept out of observed hit rates.
Account keys use 'arm@threshold'. A native A3 comparison takes the left arm
minus the right. Every B2 comparison takes fixed minus native. Log growth is
natural log, never a Sharpe contribution. Shares are fractions, mean return
is a signed simple return and durations are in milliseconds. Empty ratios
are NaN. No individual row is exported alongside public tables.
"""
from __future__ import annotations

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
ARMS = ("F", "A", "N", "S", "Aj", "Nj")
FIXED = ("p10", "p15", "p20", "p30", "p40", "p50")
NATIVE_PAIRS = (("N", "A"), ("N", "F"), ("A", "F"), ("N", "S"),
                ("Nj", "Aj"), ("Nj", "Nj_eq"), ("Aj", "Aj_eq"))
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


def _threshold(key, native):
    tail = key.split("@")[1]
    return native if tail == "native" else int(tail[1:]) / 100


def _validate(key, a, t, B, native, calendar, labels, end):
    """Validate identities, closure and independent fill-to-wealth accounting."""
    c = np.asarray(a["calls"])
    avail = np.asarray(a["available"])
    tr = np.asarray(a["trades"])
    _check(c.shape == avail.shape == t.shape and avail.dtype == bool
           and c.dtype.kind == "i" and np.all((c >= -1) & (c <= 1)),
           key + " action or availability vector")
    _check(not np.any((c != 0) & (~calendar | (B < _threshold(key, native)))),
           key + " action outside calendar or threshold")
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


def _policy(key, a, B, native, length, tables):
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
        policy=key, threshold=_threshold(key, native),
        delta_native=_threshold(key, native)-native,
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
                    mean_return=_ratio(_sum(ret), count),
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
                different=changed, different_share=_ratio(changed, n)))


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


def _episodes(pair, a, b, t, B, native, end, folder, tables):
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
                   left_tau=np.full(n, _threshold(pair["left"], native)),
                   right_tau=np.full(n, _threshold(pair["right"], native)),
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


def analyze(outdir: Path, t, B, native, calendar, labels, accounts, year_start, year_end):
    """Compute one complete cell. Returns the row counts of the aggregate CSVs.

    'left_only' and 'right_only' count unmatched (entry ms, side) keys, so
    opposite fills contribute once to each. 'one_sided' is the count of
    timestamps with a single fill, the denominator of 'state_share'. That
    share reports occupancy at the counterpart, not a causal counterfactual.
    The 'same_screen' subset identifies those with an unchanged proposed
    direction. In entry_contributions, *_log is an unsigned-by-account
    contribution, preserving the original sign of log returns. Only
    signed_contribution changes the sign for the right account.
    """
    outdir = Path(outdir)
    t, B, calendar, labels = map(np.asarray, (t, B, calendar, labels))
    year_start, year_end = int(year_start), int(year_end)
    _check(0 <= year_start < year_end <= STOP, "historical boundary")
    _check(t.ndim == 1 and len(t) and t.dtype.kind == "i" and t.dtype.itemsize == 8
           and t[0] >= year_start and t[-1] < year_end and np.all(t % 60000 == 0)
           and np.all(np.diff(t) > 0), "invalid eligible clock")
    _check(B.shape == labels.shape == calendar.shape == t.shape, "input clocks differ")
    _check(calendar.dtype == bool and np.all(~calendar | (t + 600200 < STOP)),
           "calendar or reserved boundary")
    _check(np.all((B >= 0) & (B <= 1)) and 0 <= native <= 1, "breakout scores")
    _check(np.all(np.isin(labels, (-1, 0, 1, 2))), "invalid label")
    keys = [a+"@"+z for a in ARMS for z in ("native",)+FIXED]
    keys.extend(("Aj_eq@native", "Nj_eq@native"))
    _check(set(accounts) == set(keys), "incomplete or unexpected policy registry")
    tables = {name: [] for name in (
        "policy_exposure", "exit_classes", "outcome_classes", "pair_calls",
        "entry_matching", "entry_contributions", "episode_summary", "episode_direction")}
    objects = {}
    for key in keys:
        a = _validate(key, accounts[key], t, B, native, calendar, labels, year_end)
        objects[key] = a
        _policy(key, a, B, native, year_end-year_start, tables)
    for arm in ARMS:
        ranked = sorted((arm+"@"+z for z in ("native",)+FIXED),
                        key=lambda key: _threshold(key, native))
        low = objects[ranked[0]]["c"]
        for key in ranked[1:]:
            high = objects[key]["c"]
            keep = B >= _threshold(key, native)
            _check(np.array_equal(high[keep], low[keep]), key + " direction changed with cutoff")
    pairs = [(x+"@native", y+"@native") for x, y in NATIVE_PAIRS]
    pairs.extend((a+"@"+z, a+"@native") for a in ARMS for z in FIXED)
    for left, right in pairs:
        pair = dict(left=left, right=right)
        a, b = objects[left], objects[right]
        _matching(pair, a, b, tables)
        native_pair = left.endswith("@native")
        if native_pair:
            _call_matrix(pair, a, b, calendar & (B >= native), tables)
        if (native_pair and (left, right) not in (("A@native", "F@native"),
                                                  ("N@native", "S@native"))) or left == "N@p20":
            _episodes(pair, a, b, t, B, native, year_end,
                      outdir.parent / "private_episodes", tables)
    for name, records in tables.items():
        fields = tuple(records[0])
        _check(all(tuple(row) == fields for row in records), name + " schema")
        _write(outdir / (name+".csv"), fields, (row.values() for row in records))
    return {name: len(records) for name, records in tables.items()}


def verify_tables(outdir: Path):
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
                rows[pk] = {k:float(v) for k, v in row.items() if k not in key}
        counts[name] = len(rows)
        return rows

    def ratio(value, x, n):
        if n:
            _close(value, x/n, "ratio mismatch")
        else:
            _check(math.isnan(value) and x == 0, "unsupported ratio")

    def total(rows, field):
        return math.fsum(r[field] for r in rows)

    arm_keys = [a+"@"+z for a in ARMS for z in ("native",)+FIXED]
    arm_keys.extend(("Aj_eq@native", "Nj_eq@native"))
    policies = table("policy_exposure", "policy")
    _check(set(policies) == {(k,) for k in arm_keys}, "exposure registry")
    exits = table("exit_classes", "policy", "side", "category")
    labels = table("outcome_classes", "policy", "side", "category")
    for policy in arm_keys:
        row = policies[policy,]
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
                    ratio(r["mean_log_bps"], r["log_growth"]*10000, n)

    matches = table("entry_matching", "left", "right")
    entries = table("entry_contributions", "left", "right", "account", "category")
    calls = table("pair_calls", "left", "right", "population", "left_call", "right_call")
    episodes = table("episode_summary", "left", "right")
    dirs = table("episode_direction", "left", "right", "left_call", "right_call")
    pairs = {(x+"@native", y+"@native") for x,y in NATIVE_PAIRS}
    expected = pairs | {(a+"@"+z, a+"@native") for a in ARMS for z in FIXED}
    _check(set(matches) == expected and len(entries) == len(expected)*8, "pair registry")
    _check(len(calls) == len(pairs)*18, "call table size")
    ep_pairs = (pairs - {("A@native","F@native"), ("N@native","S@native")}) | {
        ("N@p20","N@native")}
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
        if pair in pairs:
            for pop in ("common_screen","both_available"):
                group = [calls[pair+(pop,i,j)] for i in actions for j in actions]
                n = total(group, "count")
                changed = n - sum(calls[pair+(pop,i,i)]["count"] for i in actions)
                for rec in group:
                    _close(rec["population_size"], n, "call support")
                    _close(rec["different"], changed, "call changes")
                    ratio(rec["different_share"], changed, n)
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
    return counts
