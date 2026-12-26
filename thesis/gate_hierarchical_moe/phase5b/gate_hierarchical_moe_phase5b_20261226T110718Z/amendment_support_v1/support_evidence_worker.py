"""Build aggregate-only sufficient statistics for independent support checks."""
import json,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase5b_runner/src'))
import numpy as np
import context5b,core_stage5b,fit_stage5b,store5b

def main():
    ctx=context5b.Context();core=core_stage5b.CoreStages(ROOT,ctx.guard);core.fits._verify_design();design=core.fits.design_sha
    totals=np.zeros((9,3,7,6,4),dtype=np.float64)
    daily_mass=np.zeros((9,3,7,6,366),dtype=np.float64)
    observed_days=np.zeros((9,3,366),dtype=np.bool_)
    rows=np.zeros((9,3),dtype=np.int64)
    for fold in (1,2,3):
        qt,q,_=core.rankings.posterior(fold); _,byseed,labels,pos,_,_=core.scores._fold(fold)
        t=byseed[42][0];o=np.asarray(labels['outcome']); observed=np.asarray(labels['observed']); qi=np.searchsorted(qt,t[pos])
        if np.any(qi>=len(qt)) or not np.array_equal(qt[qi],t[pos]):raise ValueError('posterior alignment')
        common=np.ones(len(t),bool)
        for _,b in byseed.values():common &= b>=.2
        lo=int(datetime(2022+fold,1,1,tzinfo=timezone.utc).timestamp()*1000)
        for seed in (42,43,44):
            if not ctx.guard():raise RuntimeError('lost resource guard')
            c=(fold-1)*3+seed-42;folder=ROOT/'forecasts'/f'fold{fold}_e{seed}';binding=json.loads((folder/'binding.json').read_text()); f=store5b.verify_arrays(folder,'evaluation_forecast',f'fold{fold}_e{seed}',binding)
            if f is None or binding['design_sha256']!=design or not np.array_equal(f['timestamp'],t):raise ValueError('forecast commitment')
            hit=observed&np.isin(o,(1,2)); subsets=(hit,hit&(byseed[seed][1][pos]>=.2),hit&common[pos])
            for sub,mask in enumerate(subsets):
                tt=t[pos][mask]; y=(o[mask]==1); signals=f['signals'][pos][mask]; weights=q[qi][mask]; day=((tt-lo)//86400000).astype(int)
                if np.any(day<0) or np.any(day>=366):raise ValueError('invalid year day')
                rows[c,sub]=len(tt);observed_days[c,sub,np.unique(day)]=True
                for act in range(7):
                    active=np.ones(len(tt),bool) if act==0 else signals[:,act-1]!=0
                    for k in range(6):
                        w=weights[:,k]*active
                        totals[c,sub,act,k]=[w.sum(),np.square(w).sum(),w[y].sum(),w[~y].sum()]
                        daily_mass[c,sub,act,k]=np.bincount(day,weights=w,minlength=366)
            print(json.dumps({'fold':fold,'seed':seed,'state':'support_sufficient_statistics'}),flush=True)
    binding={'design_sha256':design,'annual_lock_sha256':fit_stage5b.bytes_sha(ROOT/'receipts/annual/ALL_VERIFIED.json'),'addendum_sha256':fit_stage5b.bytes_sha(HERE/'state_and_pair_addendum.json'),'schema':'aggregate posterior sums and date-indexed masses, no individual rows'}
    folder=HERE/'support_sufficient'; value={'totals':totals,'daily_mass':daily_mass,'observed_days':observed_days,'rows':rows}
    previous=store5b.verify_arrays(folder,'support_sufficient','phase5b_addendum_v1',binding)
    if previous is None:store5b.commit_arrays(folder,'support_sufficient','phase5b_addendum_v1',binding,value,compress=True);previous=store5b.verify_arrays(folder,'support_sufficient','phase5b_addendum_v1',binding)
    if any(not np.array_equal(previous[k],value[k]) for k in value):raise ValueError('support evidence mismatch')
    print(json.dumps({'status':'support_sufficient_committed','commit_sha256':fit_stage5b.bytes_sha(folder/'COMMIT.json'),'bytes':(folder/'arrays.npz').stat().st_size}),flush=True)
if __name__=='__main__':main()
