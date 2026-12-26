"""Rebuild weighted support decisions from aggregate sufficient statistics."""
import json,sys
from pathlib import Path
import numpy as np

def near(a,b):
    tol=max(2e-10,32*abs(float(np.spacing(max(abs(a),abs(b))))))
    if abs(a-b)>tol: raise ValueError(f'aggregate mismatch: {a} versus {b}')

def verify(doc,arrays):
    total=arrays['totals']; days=arrays['daily_mass']; observed=arrays['observed_days']; rows=arrays['rows']
    if total.shape!=(9,3,7,6,4) or days.shape!=(9,3,7,6,366) or observed.shape!=(9,3,366) or rows.shape!=(9,3):raise ValueError('sufficient-statistic axes')
    if not np.isfinite(total).all() or not np.isfinite(days).all() or np.any(total<0) or np.any(days<0):raise ValueError('invalid support sums')
    cells={(c['fold'],c['seed']):c for c in doc['cells']}
    for fold in (1,2,3):
        for seed in (42,43,44):
            i=(fold-1)*3+seed-42; cell=cells[(fold,seed)]
            for j,name in enumerate(('all_observed_hits','own_p20_hits','common_p20_hits')):
                subset=cell['subsets'][name]
                if subset['rows']!=int(rows[i,j]):raise ValueError('row count')
                for k,r in enumerate(subset['state_evaluation']):
                    for a in range(7):
                        target=r['support'] if a==0 else r['active_support'][a-1]
                        mass,sq,upper,lower=map(float,total[i,j,a,k]); dm=days[i,j,a,k]; kish=mass*mass/sq if sq else 0.
                        active=int(np.count_nonzero(dm>=1)); unique=int(np.count_nonzero(observed[i,j])); supported=mass>=100 and kish>=100 and upper>=20 and lower>=20 and active>=10
                        near(float(dm.sum()),mass)
                        for label,value in [('mass',mass),('kish',kish),('upper_mass',upper),('lower_mass',lower)]:near(target[label],value)
                        if target['active_days']!=active or target['unique_days']!=unique or target['supported']!=supported:raise ValueError('support reconstruction')
    return {'status':'pass_independent_support_reconstruction','cells':9,'subsets_per_cell':3,'state_activation_support_records':9*3*6*7}

def main():
    if len(sys.argv)!=3:raise ValueError('usage: offline_support_verify.py ADDENDUM_JSON SUPPORT_NPZ')
    doc=json.loads(Path(sys.argv[1]).read_text())
    with np.load(sys.argv[2],allow_pickle=False) as z:arrays={k:z[k] for k in z.files}
    result=verify(doc,arrays)
    bad={k:v.copy() for k,v in arrays.items()};bad['totals'][0,0,0,0,0]+=1
    try:verify(doc,bad)
    except ValueError:result['injected_support_fault']='rejected'
    else:raise ValueError('injected support fault accepted')
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':main()
