"""Guarded additive calculations on committed results; no model fits or replays."""
import json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SRC=ROOT/'phase5b_runner/src'
sys.path[:0]=[str(HERE),str(SRC)]
import numpy as np
import diagnostic_addendum, core_stage5b, context5b, fit_stage5b, store5b, support5b

def main():
    ctx=context5b.Context(); core=core_stage5b.CoreStages(ROOT,ctx.guard)
    core.fits._verify_design(); design=core.fits.design_sha
    result=[]
    for fold in (1,2,3):
        qt,q,_=core.rankings.posterior(fold)
        selections={}
        for w in ('short','broad'):
            folder=ROOT/'rankings'/f'fold{fold}_{w}'
            binding=json.loads((folder/'binding.json').read_text())
            v=store5b.verify(folder,'ranking',f'fold{fold}_{w}',binding)
            if v is None or binding['design_sha256'] != design: raise ValueError('invalid frozen selection')
            selections[w]=v['new_bank']['rows']
        _,byseed,labels,pos,_,_=core.scores._fold(fold)
        t=byseed[42][0]; outcome=np.asarray(labels['outcome']); observed=np.asarray(labels['observed'])
        qi=np.searchsorted(qt,t[pos])
        if np.any(qi>=len(qt)) or not np.array_equal(qt[qi],t[pos]): raise ValueError('posterior alignment')
        qp=q[qi]; hit=observed & np.isin(outcome,(1,2)); common=np.ones(len(t),bool)
        for _, b0 in byseed.values(): common &= b0 >= .2
        for seed in (42,43,44):
            if not ctx.guard(): raise RuntimeError('lost physical resource guard')
            folder=ROOT/'forecasts'/f'fold{fold}_e{seed}'
            binding=json.loads((folder/'binding.json').read_text())
            data=store5b.verify_arrays(folder,'evaluation_forecast',f'fold{fold}_e{seed}',binding)
            if data is None or binding['design_sha256'] != design or not np.array_equal(data['timestamp'],t): raise ValueError('invalid forecast commitment')
            b=byseed[seed][1]
            if not np.array_equal(data['breakout'],b): raise ValueError('breakout mismatch')
            subsets={'all_observed_hits':hit,'own_p20_hits':hit&(b[pos]>=.2),'common_p20_hits':hit&common[pos]}
            cell={'fold':fold,'seed':seed,'forecast_commit_sha256':fit_stage5b.bytes_sha(folder/'COMMIT.json'),'subsets':{}}
            for name,m in subsets.items():
                tt=t[pos][m]; y=(outcome[m]==1).astype(np.int8); s=data['signals'][pos][m]; p=data['experts'][pos][m]
                cell['subsets'][name]={'rows':int(m.sum()),'state_evaluation':diagnostic_addendum.state_addendum(tt,s,p,y,qp[m],selections,support5b.support), 'pair_performance':diagnostic_addendum.pair_addendum(s,p,y)}
            result.append(cell)
            print(json.dumps({'fold':fold,'seed':seed,'state':'calculated'}),flush=True)
    target=HERE/'state_and_pair_addendum.json'
    payload={'status':'partial_diagnostic_addendum','design_sha256':design,'annual_lock_sha256':fit_stage5b.bytes_sha(ROOT/'receipts/annual/ALL_VERIFIED.json'),'cells':result,'limitations':'Additional protocol requirements and independent addendum verification remain outstanding.'}
    store5b.put_once(target,(json.dumps(payload,allow_nan=False,sort_keys=True,indent=2)+'\n').encode())
    print(json.dumps({'result':str(target),'sha256':fit_stage5b.bytes_sha(target),'cells':len(result)}),flush=True)

if __name__=='__main__': main()
