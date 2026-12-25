"""Read-only full-inventory test against the existing synthetic rehearsal."""
import json
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'phase5a_runner/src'))
sys.path.insert(0, str(ROOT.parent / 'gate_hierarchical_moe_phase4b_20261225T084552Z/phase4b_runner/src'))
import numpy as np
import build_sufficient5a as builder
import core5a
import fixture_parent5a
import offline_aggregate5a as offline
import publish5a
from keys5a import Key


def build():
    proof = json.loads((ROOT / 'receipts/rehearsal/REHEARSAL_VERIFIED.json').read_text())
    fixture = ROOT / proof['fixture_root']
    if not fixture.is_relative_to(ROOT / 'tmp') or (fixture / 'SYNTHETIC_ONLY').read_text() != 'phase5a-synthetic-fixture-v1\n':
        raise ValueError('not an isolated synthetic fixture')
    parent = fixture_parent5a.FixtureParent(fixture, lambda: True)
    core = core5a.Core(fixture, lambda: True, fixture_parent=parent)
    data = json.loads((fixture / 'review/diagnostics/AGGREGATE.json').read_text())
    room, matching = [], []
    for f in (1,2,3):
        for e in (42,43,44):
            if not (fixture / 'inputs' / f'fold{f}_e{e}.npz').is_file():
                raise ValueError('synthetic input missing; no regeneration permitted')
            E = parent.evaluation(core.prior_key(f,e,e,'X1','A'))
            for g in (42,43,44):
                vals = {}
                for condition in ('X1','X1H'):
                    for arm in ('A','N'):
                        k=Key(f,e,g,condition,arm)
                        fp=fixture/('synthetic_parent/forecasts' if k.inherited else 'forecasts')/k.name/'forecast.npz'
                        ap=fixture/('synthetic_parent/accounts' if k.inherited else 'accounts')/k.name/'account.npz'
                        with np.load(fp,allow_pickle=False) as x: w=x['weights'].copy()
                        with np.load(ap,allow_pickle=False) as x: a={n:x[n].copy() for n in x.files}
                        vals[condition,arm]=(w,a)
                for arm in ('A','N'):
                    w0,a0=vals['X1',arm]; wh,ah=vals['X1H',arm]
                    room.append({'key':[f,e,g,arm],'bins':builder.histogram_room(E.P,w0,wh,E.b)})
                    events,signals=builder.matching_histogram(a0,ah)
                    matching.append({'key':[f,e,g,'X1H_minus_X1_'+arm],'events':events,'signals':signals})
                for condition in ('X1','X1H'):
                    events,signals=builder.matching_histogram(vals[condition,'A'][1],vals[condition,'N'][1])
                    matching.append({'key':[f,e,g,condition+'_N_minus_A'],'events':events,'signals':signals})
    result={'schema':'phase5a-supplement-contingencies-v1','design_sha256':data['design_sha256'],
            'annual_lock_sha256':data['annual_lock_sha256'],
            'diagnostics_sha256':__import__('hashlib').sha256((fixture/'review/diagnostics/AGGREGATE.json').read_bytes()).hexdigest(),
            'room':room,'matching':matching}
    publish5a._assert_aggregate(result)
    answer=offline.verify(result,
                          data['routing_room'],data['trade_matching'])
    if answer['room_comparisons'] != 54 or answer['matching_comparisons'] != 108:
        raise ValueError('synthetic comparison inventory differs')
    return fixture,result,answer


def main():
    _,_,answer=build()
    print(json.dumps({**answer,'status':'pass_synthetic_fixture_only'},sort_keys=True))


if __name__ == '__main__': main()
