"""One artificial UTC day, using four authenticated historical accounting modules.

No historical market bytes, checkpoint, prior account, live service or training
module is needed. The caller supplies the pinned Phase 3B review archive. All
temporary source copies, account outputs and tables are removed on exit.
"""
from pathlib import Path
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import zipfile


def test_bridge(archive_b_path):
    """Run separately from unittest discovery and from any existing engine imports."""
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    env = dict(os.environ, OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
               OPENBLAS_NUM_THREADS='1', NUMEXPR_NUM_THREADS='1', CUDA_VISIBLE_DEVICES='')
    with tempfile.TemporaryDirectory(prefix='phase3c_synthetic_') as work:
        result = subprocess.run(
            [sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--child',
             str(Path(archive_b_path).resolve())], cwd=work, env=env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        if result.returncode:
            raise RuntimeError(f"Synthetic bridge exited {result.returncode}\n{result.stderr[-3000:]}")
        return json.loads(result.stdout)


def _child(path, work):
    # Safe even if --child is invoked directly: all writes under a new tempdir.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import numpy as np
    from archives3c import PINS, DAY, check_zip, digest, require, sha
    require(__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode, "isolated process required")
    require(sha(path) == PINS['b'][1], 'wrong Phase 3B review archive')
    data = path.read_bytes()
    require(digest(data) == PINS['b'][1], 'changed Phase 3B review archive')
    names = ('engine', 'verify', 'simulator', 'phase3b_reader')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        members = check_zip(z)
        for name in names:
            (work / (name + '.py')).write_bytes(z.read('code/' + name + '.py'))
    sys.path.insert(0, str(work))
    import engine
    from phase3b_reader import read_phase3b
    import diagnostics3c as diag
    import episodes3c
    import replays3c
    from stats3c import policies
    for name in names:
        require(Path(sys.modules[name].__file__).resolve() == work / (name + '.py'), 'wrong module')
    require('torch' not in sys.modules and 'mixture' not in sys.modules, 'unexpected model dependency')

    # Artificial 100-ms integer-cent path with an overshoot at an exact upper
    # barrier, a censored gap, an entry cancellation and a final-tick hit.
    lo = 1672531200000
    hi = lo + DAY
    t = np.arange(lo, hi, 60000, dtype=np.int64)
    n = len(t)
    cents = np.full(DAY // 100, 10000, np.int32)
    cents[603:605] = [10050, 10062]
    cents[15*600+5:15*600+8] = 0
    cents[15*600+8] = 10010
    cents[30*600+1] = 0
    cents[45*600+6001:45*600+6003] = [9950, 9930]
    cents[60*600+6002] = 10013
    cents[75*600+5:75*600+7] = [10080, 10083]
    grid = np.where(cents > 0, cents / 100., np.nan)

    def exact(a, b):
        v = int(cents[(a-lo)//100])
        z = int(cents[(b-lo)//100])
        return 1 if 200*z >= 201*v else -1 if 200*z <= 199*v else 0

    b = np.full(n, .01)
    b[[0, 1, 15, 30, 45, 60, 75, 90, -1]] = [.12, .6, .6, .6, .6, .9, .45, .90, .99]
    q = np.full((n, 4), .60)
    q[0] = [.30, .70, .5, .5]
    q[[45, 90]] = .40
    q[60] = [.4, .6, .45, .55]
    banks = {'P': q, 'P_Aj': q[:, ::-1], 'P_Nj': .95*q + .025}
    weights = {k: np.tile(np.eye(4)[i], (n, 1)) for i, k in enumerate(diag.GATES)}
    ps = {arm: (banks[name] * weights.get(arm, .25)).sum(axis=1)
          for arm, name in diag.BANK.items()}
    ps['S'] = np.full(n, .50)  # includes a flat control
    group = (q > .5).sum(axis=1).astype(np.int8)
    config = dict(native=.10, t=t, B=b, ps=ps, end=hi, lo=lo, group=group)
    accounts = {}
    totals = dict(cancellations=0, gap_recoveries=0, decimal_checks=0, trades=0)
    for policy in policies():
        arm, cutoff = replays3c.terms(config, policy)
        opts = replays3c.kwargs(config, arm, cutoff, grid, exact, hi, False)
        start = time.monotonic()
        decisions = {int(slot): (float(v), float(p)) for slot, v, p in zip(t // 100, b, ps[arm])}
        record = engine.replay(grid, decisions, cutoff, start_slot=lo//100, decimal_direction=exact,
                               grid_origin_ms=0, guard_end_slot=hi//100)
        require(record['complete'], 'synthetic account unresolved')
        record, trace = engine.enrich(record, t, b, ps[arm], group, grid, cutoff, lo, hi, hi,
                                      1, 42, '10', policy, False, start)
        record.update(mode='phase3b', cell='phase3b', breakout_mode='calibrated', direction_mode='raw')
        dest = work / 'synthetic' / policy
        fingerprint = digest(('synthetic-v1-' + policy).encode())
        engine.save(dest, record, trace, fingerprint)
        key = (1, 42, policy)
        result, after, receipt = read_phase3b(dest, key, fingerprint, **opts)
        require(all(np.array_equal(trace[k], after[k]) for k in trace), "trace reload mismatch")
        require(receipt['status'] == 'pass' and receipt['days'] == 1, "synthetic path days")
        accounts[policy] = replays3c.compact(config, policy, result, after)
        for k in totals:
            totals[k] += int(receipt[k])
    require(len(accounts) == 44 and min(totals.values()) > 0, 'account or event coverage')
    base = accounts['N@native']['trades']
    fixed = accounts['N@p20']['trades']
    require(base['index'][0] == 0 and fixed['index'][0] == 1, 'missed replacement entry')
    require(base['reason'][0] == 'hit' and base['exit'][0] == lo+60400,
            'exact upper crossing or latency')
    require(np.array_equal(base['index'], [0, 15, 45, 60, 75, 90]), 'entry linkage')
    require(base['reason'][1] == 'gap' and base['gap_ms'][1] == 300, 'synthetic outage')
    require(base['reason'][2] == 'hit' and base['exit'][2] == lo+45*60000+600200, 'final tick hit')
    require(base['reason'][3] == 'timeout' and base['ret'][3] > 0, 'timeout P&L')

    # Form labels independently, only after all 44 account paths have closed.
    permitted = t + 600200 < hi
    labels = np.full(n, -1, np.int8)
    for i in np.flatnonzero(permitted):
        anchor = 600*i + 1
        segment = cents[anchor+1:anchor+6001]
        price = cents[anchor]
        if not price:
            continue
        exceptional = np.flatnonzero((segment * 200 >= price * 201) | (segment * 200 <= price * 199))
        if not exceptional.size:
            labels[i] = 0
        else:
            first = segment[exceptional[0]]
            if first:
                labels[i] = 1 if first > price else 2
    h = np.column_stack((np.zeros((n,3)), np.arange(n) % 2, np.arange(n) % 2))
    strata = {k: np.arange(n) % 3 for k in ['vol_tertile', 'h0_tertile', 'h1_tertile', 'h2_tertile']}
    availability, fills, returns, timeouts = {}, {}, {}, {}
    for key, account in accounts.items():
        availability[key] = account['available']
        trades = account['trades']
        ix = trades['index']
        fills[key] = np.zeros(n, bool)
        fills[key][ix] = True
        returns[key] = np.full(n, np.nan)
        returns[key][ix] = trades['ret']
        timeouts[key] = np.zeros(n, bool)
        timeouts[key][ix] = trades['reason'] == 'timeout'
    dest = work / 'diagnostics'
    diag.analyze(dest, t, b, h, banks, weights, ps, config['native'], permitted, labels, strata,
                 availability, fills, returns, timeouts)
    episodes3c.analyze(dest, t, b, config['native'], permitted, labels, accounts, lo, hi)
    verified = diag.verify_tables(dest)
    episodes = episodes3c.verify_tables(dest)
    require('torch' not in sys.modules, 'unexpected model import')
    return dict(status='pass', scope='synthetic only, one day with an artificial end guard',
                authenticated_members=members, policies=len(accounts), decisions_per_policy=n,
                events=totals, diagnostics=verified, episodes=episodes)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != '--child':
        raise SystemExit('Call test_bridge(archive_b_path) explicitly.')
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as task:
        print(json.dumps(_child(Path(sys.argv[2]), Path(task).resolve()), allow_nan=False))
