"""Reconcile both intact deterministic journals, preserving unequal inputs on shared origins."""
from pathlib import Path
import json,sys
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
import qualification as q

def reconcile(root,models):
    result=q.compare(root,models)
    assert all(result['criteria'].values())
    p=result['paired']
    assert p['same_input']>0 and p['same_input']==p['equal_prior_full_exact']
    assert p['recovery_windows'][-1]['max_consecutive']>=3 and all(r['same_inputs'] for r in p['recovery_windows'][-1]['first_three'])
    assert result['D']['late_batches'] and result['D']['late_origin_signals']==0
    q.arm.dump(out/'deterministic.json',result)
    return result

if __name__=='__main__':
    models=q.arm.bind(q.BASE.parents[1]).load()
    result=reconcile(out/'private/deterministic',models)
    print(json.dumps(result['paired'],indent=2))
