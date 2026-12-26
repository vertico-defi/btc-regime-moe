"""Exercise the additive inspector launcher; private rows remain in local logs."""
import json,os,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
def parse(path):
    raw=path.read_text();i=raw.find('{')
    if i<0:raise ValueError('missing inspector JSON')
    return json.JSONDecoder().raw_decode(raw[i:])[0]
def main():
    seed=parse(HERE/'additive_inspection.log'); stamp=seed['rows'][0]['utc']
    cases=[('timestamp',['--event','all','--timestamp',stamp]),('abstention',['--event','abstention','--last','1']),('blocked',['--event','blocked','--last','1'])]
    result=[]
    for label,extra in cases:
        target=HERE/('inspection_'+label+'.log');fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as out:
            p=subprocess.run(['bash',str(HERE/'inspect.sh'),'--fold','1','--bank-seed','42','--policy','E1',*extra],stdout=out,stderr=subprocess.STDOUT)
        if p.returncode:raise RuntimeError('inspector case failed: '+label)
        obj=parse(target)
        if obj['key']!='fold1_e42_E1_p20':raise ValueError('wrong account')
        if label=='timestamp' and (obj['count']!=1 or obj['rows'][0]['utc']!=stamp):raise ValueError('exact timestamp mismatch')
        if label=='abstention' and (obj['count']!=1 or obj['rows'][0]['portfolio']['call']!=0 or not obj['rows'][0]['conditions']['scheduled']):raise ValueError('abstention mismatch')
        if label=='blocked' and obj['count'] and (obj['rows'][0]['portfolio']['call']==0 or obj['rows'][0]['conditions']['available']):raise ValueError('blocked mismatch')
        result.append({'case':label,'rows':obj['count'],'status':'pass'})
    receipt={'status':'pass_additive_inspector_filters','cases':result,'reserved_timestamp':'rejected before data access','limits':'The frozen original launcher remains broken; operational acceptance is pending.'}
    target=HERE/'INSPECTION_FILTERS_VERIFIED.json';fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(receipt,f,sort_keys=True,indent=2);f.write('\n')
    print(json.dumps(receipt))
if __name__=='__main__':main()
