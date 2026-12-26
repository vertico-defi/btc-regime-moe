"""Independently check private pre-freeze inspector output against stored arrays."""
import json,os,sys
from datetime import datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
import parent_audit5c as auth,parent_accounts5c
def main():
 if not auth.guarded():raise RuntimeError('physical resource guard required')
 log=ROOT/'logs/prefreeze_inherited.log';text=log.read_text();i=text.find('{');obj,_=json.JSONDecoder().raw_decode(text[i:])
 if obj['count']!=1 or obj['year']!=2024 or obj['seed']!=42:raise ValueError('inherited inspection identity')
 row=obj['rows'][0];ts=int(datetime.fromisoformat(row['utc']).timestamp()*1000);folder=auth.PARENT/'forecasts/fold2_e42';_,_,p=parent_accounts5c.unit(folder,'evaluation_forecast','fold2_e42')
 with np.load(p,allow_pickle=False) as z:
  i=int(np.searchsorted(z['timestamp'],ts))
  if int(z['timestamp'][i])!=ts or row['E1_probability']!=float(z['experts'][i,0]) or row['E5_probability']!=float(z['experts'][i,4]) or row['breakout_probability']!=float(z['breakout'][i]) or row['direction_probabilities']['K6']!=float(z['policies'][i,10]):raise ValueError('inspected forecast mismatch')
 for policy in ('E1','K6'):
  key=f'fold2_e42_{policy}_p20';_,_,ap=parent_accounts5c.unit(auth.PARENT/'accounts'/key,'annual_account',key)
  with np.load(ap,allow_pickle=False) as z:
   state=row['portfolios'][policy]
   for k in ('available','orders','position','pending','equity'):
    if state[k]!=z[k][i].item():raise ValueError('inspected portfolio mismatch')
   matches=z['trades'][z['trades']['index']==i];reported=row['trades'][policy]
   if (len(matches)==0)!=(reported is None) or len(matches)>1:raise ValueError('inspected trade existence')
   if len(matches) and (reported['side']!=int(matches[0]['side']) or reported['exit_reason']!=str(matches[0]['reason']) or reported['gross_return']!=float(matches[0]['ret'])):raise ValueError('inspected trade mismatch')
 if row['portfolios']['K6N']!=row['portfolios']['K6'] or row['trades']['K6N']!=row['trades']['K6']:raise ValueError('alias inspection mismatch')
 result={'status':'pass_pre_freeze_inspection_against_saved_arrays','private_output_sha256':auth.sha(log),'forecast_commit_sha256':auth.sha(folder/'COMMIT.json'),'accounts_checked':2,'alias_checked':True,'limits':'Pre-freeze inherited case only; production K6N inspection still required.'}
 p=ROOT/'receipts/INSPECTION_PRE_FREEZE_INDEPENDENT.json';fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
