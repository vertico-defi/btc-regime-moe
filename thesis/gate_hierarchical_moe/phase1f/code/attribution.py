"""Post-replay Phase 1F diagnostics. No labels enter simulation or matching."""
from collections import defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path
import math
import numpy as np
import pandas as pd

ARMS = ("P2", "Q", "QD")
CELLS = ("00", "10", "01", "11")
EDGES = (("00", "10"), ("01", "11"), ("00", "01"), ("10", "11"))
REASONS = ("hit", "timeout", "gap")
CATEGORIES = ("left_only_D", "left_only_outside", "right_only_D", "right_only_outside")


def require(ok, message):
    if not ok:
        raise ValueError(f"Phase 1F attribution: {message}")


def close(x, y, what):
    require(math.isclose(x, y, abs_tol=1e-9, rel_tol=1e-10), f"{what}: {x} != {y}")


def fingerprint(a):
    a = np.ascontiguousarray(a)
    return sha256(a.view(np.uint8)).digest()


def groups(g):
    yield -1, np.ones(len(g), dtype=bool)
    for k in range(5):
        yield k, g == k


def score(base, bp, b, p, labels, obs):
    upper, lower = labels == 1, labels == 2
    # Match the 1E probability floor, including the joint target.
    def nll(probs):
        return float(-np.log(np.clip(probs, 1e-12, 1.)).sum())
    for name, mask in (("all", np.ones(len(p), dtype=bool)), ("B_pass", bp)):
        use = obs & mask
        hit = use & (upper | lower)
        calls = hit & (p != .5)
        hd = np.where(upper[hit], p[hit], 1 - p[hit])
        bd = b[use]
        pd = p[use]
        joint = np.where(upper[use], bd * pd, np.where(lower[use], bd * (1 - pd), 1 - bd))
        yield dict(**base, subset=name, eligible=int(mask.sum()), observed=int(use.sum()),
                   censored=int((~obs & mask).sum()), hits=int(hit.sum()), non_tie=int(calls.sum()),
                   correct=int((calls & ((p > .5) == upper)).sum()), direction_nll=nll(hd),
                   joint_nll=nll(joint), direction_squared_error=float(np.square(1 - hd).sum()))


def rates(frame):
    for name, num, den in (
        ("coverage", "non_tie", "hits"), ("accuracy", "correct", "non_tie"),
        ("direction_log_loss", "direction_nll", "hits"), ("joint_log_loss", "joint_nll", "observed"),
        ("direction_brier", "direction_squared_error", "hits")
    ):
        frame[name] = frame[num] / frame[den].replace(0, np.nan)
    return frame


def ledger(account, trace, side):
    """Key each trade by actual fill and side. Preserve the earlier decision index."""
    t = trace["timestamp"]
    trades = account["trades"]
    et = np.asarray([r["entry_slot"] for r in trades], dtype=np.int64)
    xt = np.asarray([r["exit_slot"] for r in trades], dtype=np.int64)
    require(account["complete"] and (et < xt).all() and (xt[:-1] < et[1:]).all(),
            "incomplete, duplicate or overlapping trades")
    slots = t // 100
    idx = np.searchsorted(slots, et - 1)
    require((idx < len(t)).all() and np.array_equal(slots[idx], et - 1), "entry lacks decision")
    cancels = np.asarray([ev[0] for ev in account["events"] if ev[1] == "cancel_entry"], dtype=np.int64)
    order = trace["order"].astype(bool)
    require(np.array_equal(np.sort(np.r_[et, cancels]), slots[order] + 1), "fills plus cancellations != orders")
    positions = np.zeros(len(slots), dtype=np.int8)
    signs = np.asarray([r["side"] for r in trades], dtype=np.int8)
    require(np.array_equal(signs, side[idx]) and np.isin(signs, [-1, 1]).all(), "wrong fill side")
    if len(et):
        ids = np.searchsorted(et, slots, side="right") - 1
        opened = (ids >= 0) & (slots < xt[ids])
        positions[opened] = signs[ids[opened]]
    closing = np.isin(slots, xt)
    flat = (positions == 0) & ~closing
    require(np.array_equal(positions, trace["position"]) and
            np.array_equal(flat, trace["flat_opportunity"]), "portfolio state mismatch")
    pending_exit = np.isin(slots + 1, xt[[r["reason"] != "gap" for r in trades]])
    pending = np.where(order, 1, np.where(pending_exit, 2, 0))
    require(np.array_equal(pending, trace["pending"]), "pending instruction mismatch")
    require(np.array_equal(order, trace["scheduled"] & flat & (side != 0)), "order mismatch")
    data = {}
    for j, r in zip(idx, trades):
        require(r["reason"] in REASONS and r["return"] > -1, "invalid trade")
        close(r["side"] * (r["exit_price"] / r["entry_price"] - 1), r["return"], "unit return")
        data[(r["entry_slot"], r["side"])] = (int(j), r)
    require(len(data) == len(trades), "duplicate actual entry")
    close(math.fsum(math.log1p(r["return"]) for r in trades), math.log(account["equity"]), "terminal log wealth")
    return data, np.isin(slots + 1, cancels), closing


def entry_groups(base, trace, acc, records, cancelled, bp, dp):
    scheduled = trace["scheduled"]
    g = trace["group"]
    source = {r["group"]: r for r in acc.get("group_stats", [])}
    require(not source or set(source) == set(range(5)), "incomplete 1E group comparison")
    by_group = defaultdict(list)
    for j, trade in records.values():
        by_group[int(g[j])].append(trade)
        by_group[-1].append(trade)
    for k, mask in groups(g):
        selected = by_group[k]
        post = mask & scheduled
        row = dict(**base, group=k, eligible=int(mask.sum()), scheduled_allowed=int(post.sum()),
                   actual_flat_opportunities=int((post & trace["flat_opportunity"]).sum()),
                   orders=int((mask & trace["order"]).sum()), fills=len(selected),
                   cancels=int((mask & cancelled).sum()),
                   exposure_decision_minutes=int((mask & (trace["position"] != 0)).sum()),
                   elapsed_held_seconds=sum(r["exit_slot"] - r["entry_slot"] for r in selected) / 10.)
        if k == -1:
            # Offline minutes without an eligible input cannot have a sign/volatility group.
            span = int(acc["end"] - acc["start"])
            guard_span = int(acc.get("guard_end", acc["end"]) - acc["start"])
            require(span % 60000 == 0, "nonintegral calendar minute count")
            row["all_scheduled_minutes"] = span // 60000
            row["calendar_allowed_minutes"] = min(span // 60000, max(0, (guard_span - 600200 + 59999) // 60000))
        for key, screen in (("B_pass", bp), ("direction_pass", dp), ("both_pass", bp & dp)):
            row[key] = int((mask & screen).sum())
            row[key + "_post"] = int((post & screen).sum())
        require(row["orders"] == row["fills"] + row["cancels"], "entry group counts")
        for reason in REASONS:
            exits = [r for r in selected if r["reason"] == reason]
            log_sum = math.fsum(math.log1p(r["return"]) for r in exits)
            row[reason + "_count"] = len(exits)
            row[reason + "_account_pnl_sum"] = math.fsum(r["pnl"] for r in exits)
            row[reason + "_additive_trade_log_return"] = log_sum
        if k in source:
            for field, value in source[k].items():
                if field != "exits":
                    require(row[field] == value, f"source group {k}/{field} mismatch")
                else:
                    for reason, metrics in value.items():
                        for m, ref in metrics.items():
                            close(row[reason + "_" + m], ref, f"source group {k}/{reason}/{m}")
        yield row


def match(base, left, right, traces, ledgers, sides, closing):
    """Account differences have the sign left minus right in the contrast name."""
    a, b = ledgers[left], ledgers[right]
    stats = defaultdict(lambda: [0, 0, 0.])
    counts = dict.fromkeys(("common",) + CATEGORIES, 0)
    logs = dict.fromkeys(CATEGORIES, 0.)
    example = None
    for key in sorted(a.keys() | b.keys()):
        owner, other = (left, right) if key in a else (right, left)
        j, r = ledgers[owner][key]
        d = traces[owner]["group"][j] in (1, 2)
        logret = math.log1p(r["return"])
        if key in a and key in b:
            k, u = b[key]
            require(j == k and d, "shared trade must be on D at identical decision time")
            for field in ("entry_price", "exit_slot", "exit_price", "reason", "return"):
                require(r[field] == u[field], f"matched trades disagree on {field} at {key}")
            category = state = screen = "common"
        else:
            category = ("left_only" if owner == left else "right_only") + ("_D" if d else "_outside")
            require(d or owner == "Q", "P2/QD outside D")
            logs[category] += logret
            q = traces[other]
            # Both accounts have identical arrival clock, calendar and fill quote.
            # A simultaneous cancellation in the counterpart would be an error.
            require(q["scheduled"][j], "calendar guard differs between accounts")
            require(not q["order"][j] and q["pending"][j] != 1, "unmatched simultaneous order/cancellation")
            if closing[other][j]:
                state = "closing_tick"
            elif q["pending"][j] == 2:
                state = "pending_exit"
            elif q["position"][j] != 0:
                state = "occupied"
            else:
                state = "flat"
            signal = int(sides[other][j])
            require(signal in (0, r["side"]), "opposite projected side")
            screen = "pass" if signal else "direction_block"
            require(state != "flat" or not signal, "unexplained unmatched eligible flat entry")
            if right == "Q":
                require(bool(signal) == d, "unexpected disagreement signal in QD vs Q")
            if example is None:
                example = dict(**base, category=category, arm=owner, decision_utc_ms=int(q["timestamp"][j]),
                    entry_slot=key[0], side=key[1], exit_slot=r["exit_slot"], reason=r["reason"],
                    trade_return=r["return"], B=float(q["B"][j]), p=float(traces[owner]["direction"][j]),
                    counterpart_p=float(q["direction"][j]), counterpart_screen=screen,
                    counterpart_state=state, counterpart_position=int(q["position"][j]),
                    counterpart_pending=int(q["pending"][j]), counterpart_order=bool(q["order"][j]))
        counts[category] += 1
        v = stats[(category, screen, state, r["reason"], int(traces[owner]["group"][j]))]
        v[0] += 1
        v[1] += r["exit_slot"] - r["entry_slot"]
        v[2] += logret
    common = counts["common"]
    for key, data in (("left", a), ("right", b)):
        require(common + counts[key + "_only_D"] + counts[key + "_only_outside"] == len(data), "trade coverage")
    summary = dict(**base, **counts, net_fills=len(a)-len(b),
                   net_D_fills=counts["left_only_D"]-counts["right_only_D"],
                   **{"log_" + k: v for k, v in logs.items()},
                   net_D_log=logs["left_only_D"]-logs["right_only_D"],
                   net_outside_log=logs["left_only_outside"]-logs["right_only_outside"])
    summary["total_log_difference"] = summary["net_D_log"] + summary["net_outside_log"]
    rows = [dict(**base, category=c, counterpart_screen=h, counterpart_state=s, reason=e, group=group, trades=n,
                 duration_seconds=dur/10., log_growth=logsum)
            for (c,h,s,e,group),(n,dur,logsum) in stats.items()]
    return summary, rows, example


def by_keys(df, keys):
    drop = [x for x in ("fold", "year") if x in df.columns]
    return df.drop(columns=drop).groupby(keys, as_index=False, sort=True).sum(numeric_only=True, min_count=1)


def exits(frame):
    for reason in REASONS:
        frame[reason + "_log_bp_per_trade"] = (
            1e4 * frame[reason + "_additive_trade_log_return"] / frame[reason + "_count"].replace(0, np.nan))
    return frame


def trade_rates(frame):
    frame["log_bp_per_trade"] = 1e4 * frame.log_growth / frame.trades
    frame["mean_duration_seconds"] = frame.duration_seconds / frame.trades
    return frame


class Attribution:
    def __init__(self, outdir):
        self.outdir = Path(outdir)
        self.outdir.mkdir(parents=True, exist_ok=True)
        self.clock, self.prob, self.pass_masks, self.wealth = {}, {}, {}, {}
        self.entries, self.scores, self.trades, self.summaries, self.examples = [], [], [], [], []

    def add(self, fold, seed, cell, accounts, traces, cutoff, labels, observed):
        key = (fold, seed)
        base = dict(fold=fold, year=2022 + fold, seed=seed, cell=cell)
        require(cell in CELLS and (*key, cell, "Q") not in self.pass_masks, "bad or duplicate cell")
        ref = traces["Q"]
        t, g, allowed = ref["timestamp"], ref["group"], ref["scheduled"]
        labels = np.asarray(labels)
        observed = np.asarray(observed, dtype=bool)
        require(t.ndim == 1 and np.all(t % 60000 == 0) and np.all(np.diff(t) > 0), "decision clock")
        require(g.shape == allowed.shape == labels.shape == observed.shape == t.shape, "unaligned labels/trace")
        require(np.isin(g, np.arange(5)).all(), "unknown entry group")
        require(np.isin(labels[observed], (0, 1, 2)).all(), "observed label encoding")
        signature = (fingerprint(t), fingerprint(labels[observed].astype(float)), fingerprint(observed), cutoff)
        if key in self.clock:
            prior, old_g, old_allowed = self.clock[key]
            require(signature == prior and np.array_equal(g, old_g) and np.array_equal(allowed, old_allowed),
                    "clock, label, cutoff, group or guard changes across cells")
        else:
            self.clock[key] = (signature, g.astype(np.int8), allowed.copy())
        d = np.isin(g, (1, 2))
        require(np.array_equal(traces["QD"]["direction"], np.where(d, ref["direction"], .5)), "QD rule")
        require(np.all(traces["P2"]["direction"][~d] == .5), "P2 outside D")
        ledgers, closing, sides = {}, {}, {}
        bp = (ref["B"] >= cutoff) & (ref["B"] > 0)
        for arm in ARMS:
            tr, acc = traces[arm], accounts[arm]
            require(all(np.array_equal(tr[f], ref[f]) for f in ("timestamp", "group", "scheduled", "B")),
                    "unequal traces")
            require(np.array_equal(allowed, (t + 600200 < acc.get("guard_end", acc["end"]))), "wrong calendar guard")
            p = tr["direction"]
            for name, bit in (("B", cell[0]), ("direction", cell[1])):
                values = tr[name]
                require(values.shape == t.shape and ((values >= 0) & (values <= 1)).all(), "probability bounds")
                sig = fingerprint(values)
                idx = (*key, arm, name, bit)
                require(sig == self.prob.setdefault(idx, sig), f"inconsistent {name} probability between cells")
            dir_side = np.where(p >= .55, 1, np.where(p <= .45, -1, 0)).astype(np.int8)
            sides[arm] = dir_side * bp
            self.pass_masks[(*key, cell, arm)] = np.packbits(sides[arm] != 0)
            records, cancels, just_closed = ledger(acc, tr, sides[arm])
            ledgers[arm], closing[arm] = records, just_closed
            self.wealth[(*key, cell, arm)] = float(acc["equity"])
            row = dict(**base, arm=arm)
            self.entries.extend(entry_groups(row, tr, acc, records, cancels, bp, dir_side != 0))
            self.scores.extend(score(row, bp, tr["B"], p, labels, observed))
        require((sides["P2"] * sides["Q"] >= 0).all(), "P2 and Q disagree on side")
        for left, right in (("QD", "Q"), ("P2", "QD")):
            summary, details, example = match(dict(**base, contrast=left + "-" + right), left, right,
                                              traces, ledgers, sides, closing)
            close(summary["total_log_difference"],
                  math.log(accounts[left]["equity"]) - math.log(accounts[right]["equity"]),
                  f"annual unmatched returns {base}")
            self.summaries.append(summary)
            self.trades.extend(details)
            if example is not None:
                self.examples.append(example)

    def transitions(self):
        for (f, s), (_, g, allowed) in self.clock.items():
            for arm, (lo, hi) in product(ARMS, EDGES):
                a, b = [np.unpackbits(self.pass_masks[(f, s, cell, arm)], count=len(g)).astype(bool)
                        for cell in (lo, hi)]
                for k, mask in groups(g):
                    for tag, use in (("pre", mask), ("post", mask & allowed)):
                        yield dict(fold=f, year=2022+f, seed=s, arm=arm, from_cell=lo, to_cell=hi,
                                   group=k, guard=tag, neither=int((use & ~a & ~b).sum()),
                                   gained=int((use & ~a & b).sum()), lost=int((use & a & ~b).sum()),
                                   both=int((use & a & b).sum()))

    def finish(self, check_reference=True):
        expected = set(product((1,2,3), (42,43,44), CELLS, ARMS))
        require(set(self.pass_masks) == expected, "expected all 108 independent accounts")
        entries, scores = pd.DataFrame(self.entries), pd.DataFrame(self.scores)
        summary, trades = pd.DataFrame(self.summaries), pd.DataFrame(self.trades)
        trans = pd.DataFrame(self.transitions())
        linked = by_keys(summary, ["cell", "seed", "contrast"])
        for row in linked.itertuples():
            def logwealth(arm):
                return math.log(math.prod(self.wealth[f,row.seed,row.cell,arm] for f in (1,2,3)))
            left, right = row.contrast.split("-")
            close(row.total_log_difference, logwealth(left) - logwealth(right), "linked unmatched returns")
        means = by_keys(linked.drop(columns="seed"), ["cell", "contrast"])
        for field in means:
            if "log" in field:
                means[field] /= 3
        if check_reference:
            z = entries[(entries.cell == "11") & entries.group.isin((1,2))].groupby("arm")
            for arm, fills in (("Q", 72563), ("QD", 76298)):
                require(z.both_pass.sum()[arm] == 350007 and z.fills.sum()[arm] == fills, "1E D reference")
            row = means[(means.cell == "11") & (means.contrast == "QD-Q")].iloc[0]
            require(row.right_only_outside == 6282 and abs(row.log_right_only_outside - .009690) <= 5e-7
                    and abs(row.net_D_log - .266041) <= 5e-7, "1E abstention reference")
        def save(file, obj):
            obj.to_csv(self.outdir / (file + ".csv"), index=False, float_format="%.16g")
        save("match_summary", summary)
        save("match_linked", linked)
        save("match_means", means)
        save("entry_groups_linked", exits(by_keys(entries, ["cell","seed","arm","group"])))
        save("entry_groups", exits(entries))
        save("forecast_scores_linked", rates(by_keys(scores, ["cell","seed","arm","subset"])))
        save("forecast_scores", rates(scores))
        save("transitions", trans)
        save("transitions_linked", by_keys(trans, ["seed","arm","from_cell","to_cell","group","guard"]))
        save("trade_matching_linked", trade_rates(by_keys(trades, ["cell","seed","contrast","category",
                                                "counterpart_screen","counterpart_state","reason","group"])))
        save("trade_matching", trade_rates(trades))
        save("first_divergence", pd.DataFrame(self.examples))
        (self.outdir / "attribution_notes.md").write_text(
            "# Attribution tables\n\n"
            "Each contrast is left minus right. Common trades are counted once. "
            "Unmatched log columns retain the owner's sign. Net columns subtract the right contributions. "
            "The means table pools counts across seeds and averages log contributions over three seeds. "
            "Other linked tables combine the three years within each seed. Category counts omitted from "
            "the long trade table are zero. Screen and state are separate, potentially overlapping blocks. "
            "A common clock and price stream rule out calendar differences or one-sided cancellations "
            "on a matched order. Pending exit takes precedence over occupied. The 1E pending flag "
            "only records instructions one tick ahead of non-gap exits. Inventory carried into an "
            "outage is counted as occupied, including any interrupted exit. The first divergence is "
            "the earliest unmatched fill in that fold, seed, cell and contrast.\n\n"
            "Group -1 contains all decisions. Group 0 is zero product, 1 and 2 are low and high "
            "disagreement, and 3 and 4 low and high agreement. Unclassifiable ineligible minutes "
            "only contribute to calendar totals in group -1. Screens without a post suffix are "
            "pre-guard. Elapsed holding seconds include outages and are assigned to the entry group. "
            "Decision exposure uses each currently eligible minute's own group. Transitions change "
            "one raw input to calibrated. Gained and lost refer to joint passes assuming a flat account. "
            "Forecast rows use all eligible inputs or all breakout passes, independently of positions. "
            "Censored rows have no score. Coverage is non-neutral calls divided by observed hits. "
            "Accuracy excludes ties. The NLL columns are sums and log losses are means.\n")
        return means
