"""Independently verify the full missing-score reason table from archived scores."""
import copy,hashlib,json,sys
from pathlib import Path

def binary(d):
    n,tp,fp,fn,calls=(d[x] for x in ('n','tp','fp','fn','calls'))
    conditions={'log_loss':(n,'no observations'),'brier':(n,'no observations'),'accuracy':(n,'no observations'),'precision':(tp+fp,'no positive predictions'),'recall':(tp+fn,'no positive labels'),'f1':(2*tp+fp+fn,'no positive predictions or labels'),'call_accuracy':(calls,'no directional calls')}
    result={}
    for k,(denom,reason) in conditions.items():
        if (d[k] is None)!=(denom==0):raise ValueError('score denominator inconsistency '+k)
        if denom==0:result[k]=reason
    for i,bin in enumerate(d['reliability']):
        for field in ('mean_probability','observed_rate'):
            if (bin[field] is None)!=(bin['count']==0):raise ValueError('reliability denominator inconsistency')
            if bin['count']==0:result[f'reliability[{i}].{field}']='empty reliability bin'
    return result

def verify(scores,reasons):
    if len(scores)!=126 or len(reasons['records'])!=756:raise ValueError('score inventory')
    records={(r['key'],r['subset'],r['version']):r for r in reasons['records']}
    if len(records)!=756:raise ValueError('duplicate reason key')
    seen=set()
    for unit in scores:
        for row in unit['rows']:
            key=(unit['key'],row['subset'],row['version'])
            if key in seen or key not in records:raise ValueError('score key mismatch')
            seen.add(key); actual=records[key]['reasons']; expected={'direction':binary(row['direction']),'breakout':binary(row['breakout']),'joint':{}}
            joint=row['joint']
            for name in ('log_loss','brier'):
                if (joint[name] is None)!=(joint['n']==0):raise ValueError('joint denominator inconsistency')
                if joint['n']==0:expected['joint'][name]='no observations'
            if actual!=expected:raise ValueError('missing reason mismatch')
    if seen!=set(records):raise ValueError('unmatched reason key')
    return {'status':'pass_independent_missing_score_reasons','annual_accounts':126,'scoring_records':len(seen)}

def main():
    if len(sys.argv)!=3:raise ValueError('usage: offline_score_reasons_verify.py SCORES_JSON REASONS_JSON')
    source=Path(sys.argv[1]).read_bytes();scores=json.loads(source);reasons=json.loads(Path(sys.argv[2]).read_text())
    if reasons['score_table_sha256']!=hashlib.sha256(source).hexdigest():raise ValueError('score table fingerprint mismatch')
    result=verify(scores,reasons);bad=copy.deepcopy(reasons);bad['records'][0]['reasons']['joint']['brier']='injected wrong reason'
    try:verify(scores,bad)
    except ValueError:result['injected_reason_fault']='rejected'
    else:raise ValueError('injected reason fault accepted')
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
