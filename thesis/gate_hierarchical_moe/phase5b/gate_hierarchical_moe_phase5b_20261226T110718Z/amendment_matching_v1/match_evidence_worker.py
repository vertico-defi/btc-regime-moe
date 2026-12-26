"""Independently match committed trade times in memory, exporting only counts."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase5b_runner/src'))
import numpy as np
import context5b,evaluation5b,fit_stage5b,models5b,store5b

def load(fold,seed,policy):
    if policy in ('OP','OL'):
        k=f'fold{fold}_e{seed}_{policy}_p20'; receipt=json.loads((ROOT/'receipts/legacy'/f'{k}.json').read_text()); name='X1_F_p20' if policy=='OP' else 'X3_F_p20'; path=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'/'cells'/f'fold{fold}_seed{seed}'/'accounts'/name/'account.npz'; expected=receipt['account_sha256']
    else:
        k=f'fold{fold}_e{seed}_{policy}_p20';folder=ROOT/'accounts'/k;marker=json.loads((folder/'COMMIT.json').read_text());path=folder/'arrays.npz';expected=marker['arrays_sha256']
    if path.is_symlink() or fit_stage5b.bytes_sha(path)!=expected:raise ValueError('trade account identity: '+k)
    with np.load(path,allow_pickle=False) as z: tr=z['trades'].copy()
    if len(tr) and (len(np.unique(tr['entry']))!=len(tr) or not np.isin(tr['side'],[-1,1]).all()):raise ValueError('trade time or side invalid')
    return tr

def main():
    ctx=context5b.Context();fits=fit_stage5b.FitStages(ROOT,ctx.guard);fits._verify_design();design=fits.design_sha
    doc=json.loads((ROOT/'review/tables/diagnostics.json').read_text()); cells={(c['fold'],c['seed']):c for c in doc['cells']}; result=[]
    for fold in (1,2,3):
        sf=ROOT/'models'/f'fold{fold}'/'S';binding=json.loads((sf/'binding.json').read_text());choice=store5b.verify(sf,'single_selection',f'fold{fold}_S',binding)
        if choice is None or binding['design_sha256']!=design:raise ValueError('single expert selection identity')
        selected=choice['single_expert']
        for seed in (42,43,44):
            if not ctx.guard():raise RuntimeError('lost resource guard')
            data={p:load(fold,seed,p) for p in models5b.POLICIES};data['S']=data[f'E{selected}']; pairs=[]
            for name,left,right in evaluation5b.CONTRASTS:
                a=data[left];b=data[right];_,ia,ib=np.intersect1d(a['entry'],b['entry'],assume_unique=True,return_indices=True);same=int(np.count_nonzero(a['side'][ia]==b['side'][ib]));opp=len(ia)-same
                row={'contrast':name,'left_fills':len(a),'right_fills':len(b),'common_same_side':same,'simultaneous_opposite':opp,'left_only':len(a)-len(ia),'right_only':len(b)-len(ib)}
                old=cells[(fold,seed)]['matched_pairs'][name]
                if any(row[k]!=old[k] for k in row if k!='contrast'):raise ValueError('independent trade matching mismatch '+name)
                pairs.append(row)
            result.append({'fold':fold,'seed':seed,'pairs':pairs});print(json.dumps({'fold':fold,'seed':seed,'state':'match_counts_verified'}),flush=True)
    payload={'status':'pass_independent_match_counts','design_sha256':design,'annual_lock_sha256':fit_stage5b.bytes_sha(ROOT/'receipts/annual/ALL_VERIFIED.json'),'diagnostics_sha256':fit_stage5b.bytes_sha(ROOT/'review/tables/diagnostics.json'),'cells':result,'limits':'Counts only; entry times and individual trade records are not exported. Occupancy and replacement attribution remain based on the original verified state traces.'}
    store5b.put_once(HERE/'match_sufficient.json',(json.dumps(payload,sort_keys=True,indent=2)+'\n').encode());print(json.dumps({'status':payload['status'],'comparisons':sum(len(x['pairs']) for x in result),'sha256':fit_stage5b.bytes_sha(HERE/'match_sufficient.json')}),flush=True)
if __name__=='__main__':main()
