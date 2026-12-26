"""Exercise the real guarded shell entry point before freeze; outputs stay private."""
import hashlib,json,os,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];LAUNCH=ROOT/'phase5c_runner/launch.sh';LOGS=ROOT/'logs'
def run(name,args,expected=0):
 path=LOGS/('prefreeze_'+name+'.log');fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 cmd=['bash',str(LAUNCH),'inspect',*args]
 with os.fdopen(fd,'wb') as out:p=subprocess.run(cmd,cwd='/tmp',stdout=out,stderr=subprocess.STDOUT)
 if p.returncode!=expected:raise RuntimeError('inspector case failed: '+name+' exit='+str(p.returncode))
 raw=path.read_bytes();text=raw.decode();return path,hashlib.sha256(raw).hexdigest(),text,p.returncode
def parse(text):
 i=text.find('{')
 if i<0:raise ValueError('missing inspector JSON')
 return json.JSONDecoder().raw_decode(text[i:])[0]
def main():
 base=['--year','2024','--seed','42','--policy','K6N'];cases={}
 p,h,t,rc=run('synthetic',base+['--event','all','--synthetic']);s=parse(t)
 if s['scope']!='synthetic-only' or s['count']!=3 or abs(s['rows'][0]['direction_probabilities']['K6N']-.58)>1e-14 or abs(s['rows'][0]['direction_probabilities']['K6']-.62)>1e-14:raise ValueError('synthetic E5 substitution')
 cases['synthetic']={'exit':rc,'output_sha256':h}
 p,h,t,rc=run('inherited',base+['--event','entry','--last','1']);r=parse(t)
 if r['count']!=1 or r['scope']!='private pre-2026 historical decisions' or r['rows'][0]['trades']['K6N'] is None:raise ValueError('inherited entry missing')
 expected={'inspector':ROOT/'phase5c_runner/src/inspect5c.py','numerics':ROOT/'phase5c_runner/src/numerics5c.py','parent_audit':ROOT/'phase5c_runner/src/parent_audit5c.py','parent_accounts':ROOT/'phase5c_runner/src/parent_accounts5c.py'}
 for k,v in expected.items():
  if r['module_origins'][k]!=str(v.resolve()):raise ValueError('foreign module origin: '+k)
 cases['inherited']={'exit':rc,'output_sha256':h}
 stamp=r['rows'][0]['utc'];p,h,t,rc=run('timestamp',base+['--event','all','--timestamp',stamp]);x=parse(t)
 if x['count']!=1 or x['rows'][0]!=r['rows'][0]:raise ValueError('exact timestamp lookup mismatch')
 cases['timestamp']={'exit':rc,'output_sha256':h}
 p,h,t,rc=run('reserved',['--year','2025','--seed','42','--policy','K6N','--timestamp','2026-01-01T00:00:00Z'],1)
 if 'reserved 2026 timestamp is forbidden' not in t or 'prelaunch' in t:raise ValueError('reserved timestamp not rejected before worker launch')
 cases['reserved']={'exit':rc,'output_sha256':h}
 receipt={'status':'pass_pre_freeze_actual_inspector_cases','cases':cases,'module_sources_sha256':{k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in expected.items()},'clean_working_directory':True,'limits':'Pre-freeze CLI cases only; complete connected rehearsal and post-production inspection remain required.'}
 path=ROOT/'receipts/INSPECTION_PRE_FREEZE.json';fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:json.dump(receipt,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':main()
