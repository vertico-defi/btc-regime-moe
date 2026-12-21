"""Independent, bounded-memory checks on a complete Phase 1E or 1F account.

Derive inventory and cash from trades, check actual fill slots from the signals,
and check the economic path against the 100 ms grid one trade at a time.
None of the functions here calls the replay engine. The caller separately
binds timestamps, group identities, B and p to their frozen source arrays.
"""
import math
import numpy as np

DAY = 864_000
HORIZON = 6_000
EPS = np.finfo(np.float64).eps
TOL = 2e-10


def _check(ok, message):
    if not ok:
        raise ValueError(f"account verification failed: {message}")


def _near(got, expected, message, tol=TOL):
    _check(math.isclose(float(got), float(expected), abs_tol=tol, rel_tol=tol),
           f"{message} ({got} vs {expected})")


def _exact(got, expected, message):
    _check(np.array_equal(got, expected), message)


def _valid(prices):
    return np.isfinite(prices) & (prices > 0)


def _first_hit(test, price, entry, decimal_direction):
    """First crossing among valid monitoring slots, relative to entry."""
    high, low = price * 1.005, price * .995
    tol = 8 * EPS * np.maximum(price, test)
    ambiguous = (np.abs(test - high) <= tol) | (np.abs(test - low) <= tol)
    candidates = np.flatnonzero((test >= high) | (test <= low) | ambiguous)
    calls = 0
    for j in candidates:
        delay = int(j) + 1
        if not ambiguous[j]:
            return delay, calls
        _check(decimal_direction is not None, f"exact quote needed at {entry + delay}")
        exact = decimal_direction(entry * 100, (entry + delay) * 100)
        _check(exact in (-1, 0, 1), f"decimal direction at {entry + delay}")
        calls += 1
        if exact:
            return delay, calls
    return None, calls


def _economic_path(r, grid, start, entries, exits, sides, decimal_direction):
    """Use fixed entry quantities and compounded wealth instead of tick deltas."""
    wealth = peak = minimum = 1.
    dd = 0.
    n_exact = n_valid = 0
    cash = [1.]
    for k, trade in enumerate(r['trades']):
        entry, exit_, side = int(entries[k]), int(exits[k]), int(sides[k])
        duration = exit_ - entry
        # A longer outage than this necessarily crosses an unpriced midnight.
        _check(2 <= duration <= DAY + HORIZON + 1, f"holding interval at {entry}")
        segment = grid[entry - start:exit_ - start + 1]
        price, close = float(segment[0]), float(segment[-1])
        _check(_valid(price) and _valid(close), f"unpriced fill at {entry}")
        _check(price == trade['entry_price'] and close == trade['exit_price'],
               f"fill mark at {entry}")
        observed = _valid(segment)
        missing = np.flatnonzero(~observed)
        if missing.size:
            first = int(missing[0])
            _check(first <= HORIZON + 1 and len(missing) == duration - first,
                   f"first recovery exit at {entry}")
            reason = 'gap'
            monitor = segment[1:first]
        else:
            _check(duration <= HORIZON + 1, f"late exit at {entry}")
            monitor = segment[1:-1]
            reason = 'timeout'
        hit, calls = _first_hit(monitor, price, entry, decimal_direction)
        n_exact += calls
        if missing.size:
            # A pending regular exit converts to recovery if that slot is absent.
            _check(hit is None or hit == len(monitor), f"ignored pre-gap hit at {entry}")
        else:
            if hit is not None:
                reason = 'hit'
            trigger = hit if hit is not None else HORIZON
            _check(duration == trigger + 1, f"first-hit or expiry latency at {entry}")
        _check(trade['reason'] == reason and trade['unmarked_slots'] == len(missing),
               f"exit reason or gap length at {entry}")

        _near(trade['entry_equity'], wealth, f"opening wealth at {entry}")
        unit = side * (close - price) / price
        _near(trade['return'], unit, f"trade return at {entry}", 2e-14)
        _near(trade['pnl'], wealth * unit, f"trade P&L at {entry}")
        marks = wealth * (1. + side * ((segment[observed] - price) / price))
        _check(np.isfinite(marks).all() and marks.min() > 0, f"invalid mark at {entry}")
        n_valid += marks.size
        peaks = np.maximum.accumulate(marks)
        np.maximum(peaks, peak, out=peaks)
        dd = max(dd, float(np.max(1. - marks / peaks)))
        minimum, peak = min(minimum, float(marks.min())), float(peaks[-1])
        wealth *= 1. + unit
        cash.append(wealth)

    _near(r['minimum_equity'], minimum, 'fine minimum')
    _near(r['maximum_equity'], peak, 'fine peak')
    _near(r['maximum_drawdown'], dd, 'fine drawdown')
    _near(r['equity'], wealth, 'terminal wealth')
    _near(r['gross_compounded'], wealth - 1., 'gross compounded')
    _near(r['ledger_equity'], 1. + math.fsum(t['pnl'] for t in r['trades']), 'P&L sum')
    _near(r['ledger_equity'], wealth, 'ledger versus compounded wealth')
    _near(math.fsum(math.log1p(t['return']) for t in r['trades']),
          math.log(wealth), 'compounded log return')
    return np.array(cash), n_exact, n_valid, dd


def _check_days(r, grid, start, end, entries, exits, sides, prices, cash):
    # UTC boundary marks use only the current quote or flat cash. Never read end.
    days = list(range(start // DAY, end // DAY + 1))
    records = {int(k): v for k, v in r['utc_boundary_equity'].items()}
    flags = {int(k): v for k, v in r['utc_boundary_valid'].items()}
    legacy = {int(k): v for k, v in r['daily_equity'].items()}
    _exact(sorted(records), days, 'boundary dates')
    _exact(sorted(flags), days, 'quote validity dates')
    _exact(sorted(legacy), days[:-1], 'daily snapshot dates')
    marks = []
    missing = []
    for day in days:
        slot = day * DAY
        i = int(np.searchsorted(exits, slot, side='left'))
        held = i < len(entries) and entries[i] < slot
        valid = slot < end and bool(_valid(grid[slot - start]))
        _check(flags[day] == valid, f"quote flag at day {day}")
        _check(valid or not held, f"unpriced open position at midnight {day}")
        if not valid:
            missing.append(day)
        value = cash[i]
        if held:
            value *= 1. + sides[i] * (grid[slot - start] / prices[i] - 1.)
        _near(records[day], value, f"boundary equity at day {day}")
        marks.append(value)
        # 1E also records the last mark of each UTC day. It does not enter the
        # daily return ratio. Audit that separate field against the last tick.
        if day > days[0]:
            prev = cash[i]
            if held:
                seen = grid[entries[i] - start:slot - start]
                prev *= 1. + sides[i] * (seen[np.flatnonzero(_valid(seen))[-1]] / prices[i] - 1.)
            _near(legacy[day - 1], prev, f"prior-day last mark at day {day}")
    _exact(sorted(r['cash_recovered_days']), missing, 'flat cash boundaries')
    _exact(sorted(r['missing_day_boundary_marks']), missing, 'unquoted boundaries')
    _check(len(r['daily_returns']) == len(days) - 1, 'daily row count')
    factors = []
    for j, row in enumerate(r['daily_returns']):
        day = days[j]
        _check(row['day'] == day and row['quote_start_valid'] == flags[day]
               and row['quote_end_valid'] == flags[day + 1], f"daily flags at day {day}")
        _near(row['return'], marks[j+1] / marks[j] - 1., f"return at day {day}")
        factors.append(1. + row['return'])
    _near(math.prod(factors), cash[-1], 'daily versus terminal wealth')
    return len(missing)


def _check_groups(r, groups, scheduled, bp, dp, flat, order, position, order_rows, filled):
    _check(len(r['group_stats']) == 5, 'group count')
    group_rows = {row['group']: row for row in r['group_stats']}
    _check(set(group_rows) == set(range(5)), 'group identifiers')
    masks = dict(scheduled_allowed=scheduled, B_pass=bp, direction_pass=dp,
                 both_pass=bp & dp, actual_flat_opportunities=scheduled & flat,
                 orders=order, exposure_decision_minutes=position != 0)
    entry_groups = groups[order_rows[filled]]
    cancel_groups = groups[order_rows[~filled]]
    for g, row in group_rows.items():
        cell = groups == g
        counts = {key: int(np.count_nonzero(cell & mask)) for key, mask in masks.items()}
        counts.update(eligible=int(cell.sum()), fills=int((entry_groups == g).sum()),
                      cancels=int((cancel_groups == g).sum()))
        for key, val in counts.items():
            _check(row[key] == val, f"group {g} {key}")
        subset = [r['trades'][k] for k in np.flatnonzero(entry_groups == g)]
        _check(set(row['exits']) == {'hit', 'gap', 'timeout'}, f"group {g} exit types")
        for reason, record in row['exits'].items():
            part = [t for t in subset if t['reason'] == reason]
            _check(record['count'] == len(part), f"group {g} {reason} count")
            _near(record['account_pnl_sum'], math.fsum(t['pnl'] for t in part),
                  f"group {g} {reason} sum")
            _near(record['additive_trade_log_return'],
                  math.fsum(math.log1p(t['return']) for t in part),
                  f"group {g} {reason} log sum")


def verify_account(r, tr, grid, cutoff, decimal_direction):
    """Raise on any discrepancy. Return only aggregate, JSON-safe evidence."""
    _check(r['complete'] and r['reason'] is None, "unfinished path")
    _check(0. < cutoff <= 1., 'training hit threshold')
    start_ms, end_ms = r['start'], r['end']
    _check(start_ms % (DAY * 100) == end_ms % (DAY * 100) == 0, 'UTC bounds')
    start, end = int(start_ms // 100), int(end_ms // 100)
    guard_end_ms = r.get('guard_end', end_ms)
    _check(guard_end_ms >= end_ms and (r.get('pilot', False) or guard_end_ms == end_ms),
           'prospective guard boundary')
    _check(end > start and grid.shape == (end - start,) and grid.dtype == np.float64,
           '100 ms grid slice')
    t = tr['timestamp']
    n = len(t)
    keys = ('timestamp', 'B', 'direction', 'position', 'pending', 'equity',
            'scheduled', 'flat_opportunity', 'order', 'group')
    _check(all(tr[k].shape == (n,) for k in keys) and n == r['decision_count'],
           'decision column lengths')
    _check(t.dtype.kind == 'i' and np.all(t % 60_000 == 0)
           and np.all(np.diff(t) > 0) and np.all((start_ms <= t) & (t < end_ms)),
           'decision timestamps')
    slots = t // 100
    _check(_valid(grid[slots - start]).all(), 'unquoted decision')
    groups = tr['group']
    _check(np.isin(groups, range(5)).all(), 'entry group identity')
    b, p = tr['B'].astype(float, copy=False), tr['direction'].astype(float, copy=False)
    _check(np.all((b >= 0) & (b <= 1) & (p >= 0) & (p <= 1)), 'probability range')
    bp, dp = b >= cutoff, (p >= .55) | (p <= .45)
    scheduled = t + 600_200 < guard_end_ms
    _exact(tr['scheduled'], scheduled, 'calendar guard')

    trades = r['trades']
    for trade in trades:
        _check(trade['side'] in (-1, 1)
               and isinstance(trade['entry_slot'], (int, np.integer))
               and isinstance(trade['exit_slot'], (int, np.integer)), 'trade keys')
    entries = np.array([a['entry_slot'] for a in trades], dtype=np.int64)
    exits = np.array([a['exit_slot'] for a in trades], dtype=np.int64)
    sides = np.array([a['side'] for a in trades], dtype=np.int8)
    prices = np.array([a['entry_price'] for a in trades], dtype=float)
    _check(np.all((entries > start) & (exits < end) & (entries < exits))
           and np.all(entries[1:] > exits[:-1] + 1), 'trade overlap or reversal')
    _check(r['turnover'] == 2 * len(trades), 'round-trip turnover')
    occupancy = {int(k): v for k, v in r['occupancy_slots'].items()}
    _check(set(occupancy) == {-1, 0, 1}, 'inventory states')
    for s in (-1, 1):
        _check(occupancy[s] == int((exits - entries)[sides == s].sum()), 'time in position')
    _check(sum(occupancy.values()) == len(grid), 'total time')

    # Difference between cumulative openings and closings gives inventory at
    # each decision time. A closing slot is flat but disallows a new order.
    ends = np.searchsorted(exits, slots, side='right')
    active = np.searchsorted(entries, slots, side='right') > ends
    pos = np.zeros(n, dtype=np.int8)
    pos[active] = sides[ends[active]]
    flat = ~(active | np.isin(slots, exits))
    order = scheduled & flat & bp & dp
    _exact(tr['position'], pos, 'inventory at decision')
    _exact(tr['flat_opportunity'], flat, 'flat including no closing-tick order')
    _exact(tr['order'], order, 'order mask')
    order_rows = np.flatnonzero(order)
    due = slots[order_rows] + 1
    _check(np.all(due < end), 'truncated pending order')
    filled = _valid(grid[due - start])
    _exact(entries, due[filled], 'one-slot entry or cancellation')
    _exact(sides, np.where(p[order_rows[filled]] >= .55, 1, -1), 'order side')
    # Preserve the stored 1E trace convention, which tags successful ordinary
    # exits only. Its pending code is never used to determine a causal action.
    regular = np.array([a['reason'] != 'gap' for a in trades], dtype=bool)
    pending = np.where(order, 1, np.where(np.isin(slots, exits[regular] - 1), 2, 0))
    _exact(tr['pending'], pending, 'pending instruction trace')

    events = []
    k = 0
    for at, is_fill in zip(due, filled):
        if not is_fill:
            events.append((int(at), 'cancel_entry'))
            continue
        a = trades[k]
        events.append((int(at), 'entry', a['side'], a['entry_price']))
        if a['reason'] == 'gap':
            events.append((a['exit_slot'], 'gap_close'))
        else:
            events.append((a['exit_slot'], 'exit', a['side'], a['exit_price'], a['reason']))
        k += 1
    _check(events == [tuple(e) for e in r['events']], 'event order or fields')
    cash, calls, checked_marks, drawdown = _economic_path(
        r, grid, start, entries, exits, sides, decimal_direction)
    equity = cash[ends]
    ids = ends[active]
    equity[active] *= 1. + sides[ids] * (grid[slots[active] - start] / prices[ids] - 1.)
    _check(np.allclose(tr['equity'], equity, rtol=TOL, atol=TOL), 'decision mark')
    recovered = _check_days(r, grid, start, end, entries, exits, sides, prices, cash)
    _check_groups(r, groups, scheduled, bp, dp, flat, order, pos, order_rows, filled)
    return dict(status="pass", decisions=n, orders=int(len(due)), trades=len(trades),
                cancellations=int((~filled).sum()), days=len(r['daily_returns']),
                marked_trade_slots=int(checked_marks), decimal_checks=int(calls),
                cash_valuations=recovered, gap_recoveries=int((~regular).sum()),
                max_abs_decision_equity_error=float(np.max(np.abs(tr['equity'] - equity),
                                                           initial=0.)),
                terminal_abs_error=abs(float(r['equity']) - float(cash[-1])),
                fine_drawdown_abs_error=abs(float(r['maximum_drawdown']) - drawdown))
