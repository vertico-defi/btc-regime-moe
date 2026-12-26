"""Independent second calculation of the provisional diagnostic addendum."""
import itertools,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase5b_runner/src'))
import numpy as np
import context5b, core_stage5b, fit_stage5b, store5b

def close(a,b):
    if (a is None)!=(b is None) or (a is not None and not np.isclose(a,b,rtol=0,atol=2e-12)): raise ValueError(f'independent diagnostic discrepancy: {a!r} vs {b!r}; difference={abs(a-b) if a is not None and b is not None else None!r}')
def close_sum(a,b):
    # Independent zero-masked versus filtered positive sums have different reduction trees.
    bound=max(2e-12,8*abs(float(np.spacing(max(abs(a),abs(b))))))
    if abs(a-b)>bound:raise ValueError(f'independent mass discrepancy: {a!r} vs {b!r}; rounding bound={bound!r}')
def main():
    ctx=context5b.Context(); core=core_stage5b.CoreStages(ROOT,ctx.guard);core.fits._verify_design(); design=core.fits.design_sha
    target=HERE/'state_and_pair_addendum.json'; doc=json.loads(target.read_text())
    if doc['design_sha256']!=design or len(doc['cells'])!=9 or doc['annual_lock_sha256']!=fit_stage5b.bytes_sha(ROOT/'receipts/annual/ALL_VERIFIED.json'): raise ValueError('addendum provenance')
    cells={(c['fold'],c['seed']):c for c in doc['cells']}
    for fold in (1,2,3):
        selected={}
        for window in ('short','broad'):
            folder=ROOT/'rankings'/f'fold{fold}_{window}'; binding=json.loads((folder/'binding.json').read_text())
            ranking=store5b.verify(folder,'ranking',f'fold{fold}_{window}',binding)
            if ranking is None or binding.get('design_sha256')!=design or binding.get('scope')!='pre_E_only':raise ValueError('unverified pre-evaluation ranking')
            selected[window]=ranking['new_bank']['rows']
        qt,q,_=core.rankings.posterior(fold)
        _,byseed,labels,pos,_,_=core.scores._fold(fold); t=byseed[42][0]; outcome=np.asarray(labels['outcome']); observed=np.asarray(labels['observed']); qi=np.searchsorted(qt,t[pos])
        if np.any(qi>=len(qt)) or not np.array_equal(qt[qi],t[pos]): raise ValueError('posterior alignment')
        common=np.ones(len(t),bool)
        for _,b in byseed.values(): common &= b>=.2
        for seed in (42,43,44):
            if not ctx.guard(): raise RuntimeError('lost resource guard')
            cell=cells[(fold,seed)]; folder=ROOT/'forecasts'/f'fold{fold}_e{seed}'; binding=json.loads((folder/'binding.json').read_text()); f=store5b.verify_arrays(folder,'evaluation_forecast',f'fold{fold}_e{seed}',binding)
            if f is None or cell['forecast_commit_sha256']!=fit_stage5b.bytes_sha(folder/'COMMIT.json'): raise ValueError('forecast identity')
            hit=observed&np.isin(outcome,(1,2)); subsets={'all_observed_hits':hit,'own_p20_hits':hit&(byseed[seed][1][pos]>=.2),'common_p20_hits':hit&common[pos]}
            for name,mask in subsets.items():
                z=cell['subsets'][name]; p=f['experts'][pos][mask]; s=f['signals'][pos][mask]; y=(outcome[mask]==1).astype(int); weights=q[qi][mask]; times=t[pos][mask]
                if z['rows']!=len(y) or len(z['state_evaluation'])!=6 or len(z['pair_performance'])!=15:raise ValueError('inventory')
                for k,r in enumerate(z['state_evaluation']):
                    w=weights[:,k]; mass=w.sum(); close(r['support']['mass'],float(mass)); sq=float(np.square(w).sum()); kish=float(mass*mass/sq) if sq else 0.
                    days,day_index=np.unique(times//86400000,return_inverse=True); active_days=int(np.count_nonzero(np.bincount(day_index,weights=w,minlength=len(days))>=1))
                    supported=mass>=100 and kish>=100 and w[y==1].sum()>=20 and w[y==0].sum()>=20 and active_days>=10
                    if bool(r['support']['supported'])!=supported:raise ValueError('support flag')
                    if mass:
                        clipped=np.clip(p,1e-12,1-1e-12); losses=np.where(y[:,None]==1,-np.log(clipped),-np.log1p(-clipped))
                        for j in range(6):
                            close(r['raw_log_loss'][j],float(np.average(losses[:,j],weights=w)))
                            close_sum(r['active_support'][j]['mass'],float(w[s[:,j]!=0].sum()))
                        ep=np.clip(p.mean(axis=1),1e-12,1-1e-12); equal=np.where(y==1,-np.log(ep),-np.log1p(-ep)); close(r['equal_log_loss'],float(np.average(equal,weights=w)))
                        order=sorted(range(6),key=lambda j:(r['raw_log_loss'][j],j))
                        if r['evaluation_ranking']!=[j+1 for j in order]: raise ValueError('rank')
                    windows=r['selection_windows'];flags=[]
                    for window in ('short','broad'):
                        original=selected[window][k]; actual=windows[window]; eligible=bool(original['supported'] and supported);flags.append(eligible)
                        if actual['selection_supported']!=original['supported'] or actual['jointly_supported']!=eligible:raise ValueError('selection support mismatch')
                        expert=original['selected_expert'] if eligible else None
                        if actual['selected_expert']!=expert:raise ValueError('selected expert mismatch')
                        if eligible:
                            close(actual['selected_minus_equal'],r['raw_log_loss'][expert-1]-r['equal_log_loss'])
                            if actual['evaluation_rank_of_selected']!=r['evaluation_ranking'].index(expert)+1:raise ValueError('selected evaluation rank mismatch')
                        elif actual['selected_minus_equal'] is not None or actual['evaluation_rank_of_selected'] is not None:raise ValueError('unsupported selection scored')
                    if r['common_window_support']!=all(flags):raise ValueError('common support mismatch')
                for (i,j),r in zip(itertools.combinations(range(6),2),z['pair_performance']):
                    if (r['expert_i'],r['expert_j'])!=(i+1,j+1):raise ValueError('pair order')
                    both=(s[:,i]!=0)&(s[:,j]!=0)
                    if r['both_active']!=int(both.sum()):raise ValueError('pair support')
                    close(r['mean_absolute_probability_difference_all'],float(np.abs(p[:,i]-p[:,j]).mean()) if len(p) else None)
                    close(r['mean_absolute_probability_difference_both_active'],float(np.abs(p[both,i]-p[both,j]).mean()) if both.any() else None)
                    for j2,label in ((i,'i'),(j,'j')):
                        x=p[both,j2]; yy=y[both]; clipped=np.clip(x,1e-12,1-1e-12)
                        ll=float(np.where(yy==1,-np.log(clipped),-np.log1p(-clipped)).mean()) if len(x) else None
                        close(r[f'both_active_{label}_log_loss'],ll);close(r[f'both_active_{label}_brier'],float(np.square(x-yy).mean()) if len(x) else None)
            print(json.dumps({'fold':fold,'seed':seed,'state':'independently_verified'}),flush=True)
    receipt={'status':'pass_independent_selection_and_partial_diagnostics','cells':9,'subsets_per_cell':3,'states_per_subset':6,'design_sha256':design,'addendum_sha256':fit_stage5b.bytes_sha(target),'verifier_sha256':fit_stage5b.bytes_sha(Path(__file__)),'limits':'Does not establish all protocol acceptance, archive verification or publication.'}
    store5b.put_once(HERE/'SELECTION_ADDENDUM_V2_VERIFIED.json',(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode()); print(json.dumps(receipt),flush=True)
if __name__=='__main__':main()
