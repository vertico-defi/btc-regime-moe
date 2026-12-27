"""Create a fail-closed initial registry; pending labels cannot trade."""
import json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=ROOT/'MODEL_INVENTORY.json';model=json.loads(p.read_text());entries=[]
 for row in model['labels']:
  entries.append({'key':row['key'],'phase':row['phase'],'variant':row['variant'],'screen':row['screen'],'fold':row['fold'],'upstream_seed':row['upstream_seed'],'gate_seed':row['gate_seed'],'status':'pending','canonical_account_id':None,'reason':'full frozen recipe, live input and per-key parity not yet verified'})
 refs=[{'key':f'{phase}.{policy}.native.e{seed}','status':'pending','canonical_account_id':None,'reason':'same-feed reference cohort not yet verified'} for phase,policies in [('3A',('F','A','N','S')),('3B',('Aj','Nj'))] for policy in policies for seed in (42,43,44)]
 result={'schema':'expansion-deployment-registry-v1','production_ready':False,'original_legacy_accounts':'separate, untouched','expected_historical_keys':len(entries),'reference_accounts':refs,'historical_keys':entries,'active_accounts':0,'aliases':[],'note':'No entry is eligible for deployment until independent source, adapter, parity, load, pilot and resource checks pass.'};path=ROOT/'DEPLOYMENT_REGISTRY.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':'initialized_all_pending','historical_keys':len(entries),'reference_accounts':len(refs),'active':0}))
if __name__=='__main__':main()
