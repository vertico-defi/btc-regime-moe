"""Audit training-side coverage and chronological purges; no held-out outcomes."""
from pathlib import Path
import json,sys
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent

def ms(x):return int(pd.Timestamp(x).timestamp()*1000)
def main():
 data=pd.read_csv(P/'data/phase0_corrected.csv');t=data.decision_utc_ms.to_numpy('int64');assert len(t)==2368800 and (np.diff(t)==60000).all()
 config=json.loads((P/'split_manifest.json').read_text());rows=[]
 for fold in config['folds']:
  for name in ['A','B','C','E']:
   a,b=map(ms,fold[name]);inside=(t>=a)&(t<b);eligible=inside&data.eligible_at_t.to_numpy(bool);row={'fold':fold['fold'],'block':name,'start':fold[name][0],'end':fold[name][1],'calendar_minutes':int(inside.sum()),'eligible_at_t':int(eligible.sum()),'purged':int((eligible & (t+600200>=b)).sum())}
   # E outcomes are deliberately not counted before that fold's evaluation.
   if name!='E':
    use=eligible&(t+600200<b);o=data.outcome.to_numpy()[use];row.update(observed=int((o>=0).sum()),censored=int((o<0).sum()),up=int((o==1).sum()),down=int((o==2).sum()),neither=int((o==0).sum()))
    if name in ('A','B'):
     cut=a+int((b-a)*.85);row.update(fit_observed=int((use&(t<cut)&(t+600200<cut)&data.label_observed.to_numpy(bool)).sum()),validation_observed=int((use&(t>=cut)&data.label_observed.to_numpy(bool)).sum()),internal_purge=int((use&(t<cut)&(t+600200>=cut)).sum()))
   rows.append(row)
 out=P/'data/phase0_split_audit.csv';pd.DataFrame(rows).to_csv(out,index=False);print('AUDIT_COMPLETE',out,flush=True)
if __name__=='__main__':main()
