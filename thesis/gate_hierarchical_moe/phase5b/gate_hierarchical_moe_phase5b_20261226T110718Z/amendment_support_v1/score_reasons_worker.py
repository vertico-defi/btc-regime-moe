"""Document reasons for missing scores without changing scoring outcomes."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase5b_runner/src'))
import context5b,fit_stage5b,store5b

def binary_reasons(d):
    n=d['n'];tp=d['tp'];fp=d['fp'];fn=d['fn']; result={}
    reasons={'log_loss':(n,'no observations'),'brier':(n,'no observations'),'accuracy':(n,'no observations'),'precision':(tp+fp,'no positive predictions'),'recall':(tp+fn,'no positive labels'),'f1':(2*tp+fp+fn,'no positive predictions or labels'),'call_accuracy':(d['calls'],'no directional calls')}
    for key,(denom,reason) in reasons.items():
        if d[key] is None:
            if denom!=0:raise ValueError('missing score with nonzero denominator: '+key)
            result[key]=reason
        elif denom==0:raise ValueError('defined score with zero denominator: '+key)
    for i,b in enumerate(d['reliability']):
        for field in ('mean_probability','observed_rate'):
            if b[field] is None:
                if b['count']!=0:raise ValueError('missing nonempty reliability bin')
                result[f'reliability[{i}].{field}']='empty reliability bin'
    return result

def main():
    ctx=context5b.Context();fits=fit_stage5b.FitStages(ROOT,ctx.guard);fits._verify_design();science=json.loads((ROOT/'SCIENCE_COMPLETE.json').read_text());source=ROOT/'review/tables/predictive_scores.json'
    manifest=json.loads((ROOT/'review/REPORT_MANIFEST.json').read_text())
    rel=source.relative_to(ROOT).as_posix()
    if rel not in manifest['files'] or manifest['sha256'].get(rel)!=fit_stage5b.bytes_sha(source):raise ValueError('score table absent or changed in report manifest')
    scores=json.loads(source.read_text());out=[]
    if len(scores)!=126:raise ValueError('score inventory')
    for unit in scores:
        for row in unit['rows']:
            reasons={'direction':binary_reasons(row['direction']),'breakout':binary_reasons(row['breakout'])}
            j=row['joint']; reasons['joint']={k:'no observations' for k in ('log_loss','brier') if j[k] is None and j['n']==0}
            if any(j[k] is None and j['n']!=0 for k in ('log_loss','brier')):raise ValueError('missing nonempty joint score')
            out.append({'key':unit['key'],'subset':row['subset'],'version':row['version'],'reasons':reasons})
    result={'status':'pass_missing_score_reasons','design_sha256':fits.design_sha,'science_sha256':fit_stage5b.bytes_sha(ROOT/'SCIENCE_COMPLETE.json'),'score_table_sha256':fit_stage5b.bytes_sha(source),'records':out}
    store5b.put_once(HERE/'missing_score_reasons.json',(json.dumps(result,sort_keys=True,indent=2)+'\n').encode());print(json.dumps({'status':result['status'],'records':len(out),'sha256':fit_stage5b.bytes_sha(HERE/'missing_score_reasons.json')}),flush=True)
if __name__=='__main__':main()
