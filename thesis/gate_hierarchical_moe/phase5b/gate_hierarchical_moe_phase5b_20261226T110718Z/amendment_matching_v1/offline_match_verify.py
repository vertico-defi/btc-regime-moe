"""Check independently derived aggregate match counts without individual trades."""
import copy,json,sys
from pathlib import Path

def verify(evidence,diagnostics):
    source={(c['fold'],c['seed']):c for c in diagnostics['cells']}
    cells=evidence['cells']
    if len(cells)!=9 or {(c['fold'],c['seed']) for c in cells}!={(f,e) for f in (1,2,3) for e in (42,43,44)}:raise ValueError('match cell inventory')
    n=0
    for cell in cells:
        reference=source[(cell['fold'],cell['seed'])]['matched_pairs']
        if len(cell['pairs'])!=10 or {p['contrast'] for p in cell['pairs']}!=set(reference):raise ValueError('match contrast inventory')
        for pair in cell['pairs']:
            old=reference[pair['contrast']]
            for name in ('left_fills','right_fills','common_same_side','simultaneous_opposite','left_only','right_only'):
                if type(pair[name]) is not int or pair[name]<0 or pair[name]!=old[name]:raise ValueError('match count mismatch')
            if pair['left_fills']!=pair['common_same_side']+pair['simultaneous_opposite']+pair['left_only'] or pair['right_fills']!=pair['common_same_side']+pair['simultaneous_opposite']+pair['right_only']:raise ValueError('match conservation')
            n+=1
    return {'status':'pass_independent_match_sufficient','cells':9,'comparisons':n,'limits':'Aggregate counts only; private entry times and occupancy traces are not portable.'}

def main():
    if len(sys.argv)!=3:raise ValueError('usage: offline_match_verify.py MATCH_JSON DIAGNOSTICS_JSON')
    evidence=json.loads(Path(sys.argv[1]).read_text());diagnostics=json.loads(Path(sys.argv[2]).read_text());result=verify(evidence,diagnostics)
    bad=copy.deepcopy(evidence);bad['cells'][0]['pairs'][0]['left_only']+=1
    try:verify(bad,diagnostics)
    except ValueError:result['injected_match_fault']='rejected'
    else:raise ValueError('injected match fault accepted')
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
