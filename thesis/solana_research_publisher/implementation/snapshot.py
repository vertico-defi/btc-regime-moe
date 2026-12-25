#!/usr/bin/env python3
"""Read a bounded, consistent checkpoint from the Gate paper journal; never writes it."""
import argparse
import datetime as dt
from decimal import Decimal
import json
import math
from pathlib import Path
import sqlite3
import time

DEFAULT_DB = Path.home() / 'TradingUni/experiments/gate_moe_forward/paper_state/paper.sqlite3'
ARMS = {'F': 'uniform mixture', 'A': 'affine gate', 'N': 'neural gate',
        'S': 'single network', 'Nj': 'joint neural gate', 'Aj': 'joint affine gate'}


def finite(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('invalid numerical checkpoint value')
    return value


def read_snapshot(path=DEFAULT_DB, now_ms=None, stale_ms=180000, include_source=False):
    path = Path(path).resolve(strict=True)
    db = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=0.25)
    try:
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        meta = dict(db.execute("SELECT k,v FROM meta WHERE k IN ('signature','started_utc','first_decision_utc','checkpoint')"))
        sig = json.loads(meta['signature'])
        cp = json.loads(meta['checkpoint'])
        if sig['schema'] != 1 or sig['mode'] != 'PAPER' or sig['fees'] != 0:
            raise ValueError('unsupported source journal')
        t = cp['t']
        row = db.execute('SELECT t,bid,ask FROM grid ORDER BY t DESC LIMIT 1').fetchone()
        if not row or row[0] != t:
            raise ValueError('checkpoint/grid mismatch')
        minute = db.execute('SELECT t,data FROM minutes ORDER BY t DESC LIMIT 1').fetchone()
        db.rollback()
    finally:
        db.close()
    keys = [f'{arm}.{seed}' for arm in sig['arms'] for seed in sig['seeds']]
    if len(keys) != len(set(keys)) or set(keys) != set(cp['accounts']) or set(sig['arms']) - ARMS.keys():
        raise ValueError('account matrix mismatch')
    bid, ask = row[1:]
    mid = None
    if bid is not None and ask is not None:
        b, a = Decimal(bid), Decimal(ask)
        if not (b.is_finite() and a.is_finite() and 0 < b < a):
            raise ValueError('invalid quote')
        mid = float((b + a) / 2)
    inference = json.loads(minute[1]).get('finished_ms') if minute else None
    if inference is not None and (not isinstance(inference, int) or inference < minute[0] or inference > t + 60000):
        raise ValueError('invalid inference time')
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    if t > now_ms + 30000:
        raise ValueError('source timestamp is in the future')
    rows = []
    for key in keys:
        arm, seed = key.rsplit('.', 1)
        a = cp['accounts'][key]
        start, cash = finite(a['start']), finite(a['cash'])
        position = a['position']
        if start <= 0 or start != sig['start'] or position not in (-1, 0, 1):
            raise ValueError('invalid account state: ' + key)
        halted = a['halted']
        if not halted and a['last_ms'] != t:
            raise ValueError('account/checkpoint mismatch: ' + key)
        pnl = 0.0 if position == 0 else (finite(a['qty']) * (mid - finite(a['entry'])) if mid is not None else None)
        equity = cash + pnl if pnl is not None and not halted else None
        rows.append(dict(model_id=key, architecture=ARMS[arm], seed=int(seed), initial_equity=start,
            equity=equity, cumulative_return=equity/start-1 if equity is not None else None,
            realized_pnl=cash-start, unrealized_pnl=pnl if not halted else None,
            max_drawdown=finite(a['max_drawdown']), position=position, trades=a['trades'],
            turnover=a['turnover'], last_inference_ms=inference,
            status='unavailable' if halted or equity is None or inference is None else ('stale' if now_ms-t > stale_ms or now_ms-inference > stale_ms else 'available')))
    result = dict(schema_version=1, experiment_id='gate-moe-forward', market='BTC/USDT', exchange='Gate',
        started_utc=meta['started_utc'], first_decision_utc=meta.get('first_decision_utc'),
        source_timestamp_ms=t, snapshot_timestamp_ms=now_ms, last_inference_ms=inference,
        portfolio_count=len(rows), accounting='Paper; midpoint marks; no fees, slippage, borrow or funding',
        missed_grid_slots=cp['missed'], portfolios=rows)
    if include_source:
        return result, {'checkpoint': cp, 'signature': sig, 'grid': {'t': row[0], 'bid': bid, 'ask': ask}, 'inference_ms': inference}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db', type=Path, default=DEFAULT_DB)
    p.add_argument('--stale-seconds', type=int, default=180)
    args=p.parse_args()
    print(json.dumps(read_snapshot(args.db, stale_ms=args.stale_seconds*1000), sort_keys=True, separators=(',', ':'), allow_nan=False))

if __name__ == '__main__':
    main()
