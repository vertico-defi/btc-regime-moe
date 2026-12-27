"""Run independent local checks for the supervisor's stopped pilot only."""
import json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from assess_pilot import assess
def main():
 state=json.loads((ROOT/'pilot/supervisor.json').read_text());folder=Path(state['folder']).absolute();base=ROOT/'pilot'
 if base not in folder.parents or folder.resolve()!=folder:raise ValueError('invalid pilot folder')
 plan=json.loads((folder/'plan.json').read_text());result=assess(folder,int(plan['prepilot_storage']['drain_bytes']));out=folder/'PILOT_LOCAL_ASSESSMENT.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'sessions':result['sessions'],'accounts':result['replay']['accounts']}),flush=True)
if __name__=='__main__':main()
