"""Exercise the authorized guarded inspector; keep individual rows private."""
import hashlib,json,math,os,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
os.umask(0o077)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def originals():
 manifest=read(ROOT/'CODE_MANIFEST.json');science=read(ROOT/'SCIENCE_COMPLETE.json')
 for name,want in manifest.items():
  if sha(ROOT/'phase5a_runner'/name)!=want:raise ValueError('frozen source changed '+name)
 for name,want in science['files'].items():
  if sha(ROOT/name)!=want:raise ValueError('science dependency changed '+name)
 return len(manifest),len(science['files'])
def call(f,e,g,c,a,event,last=1,timestamp=None,fail=False):
 args=['bash','inspection/inspect.sh','--fold',str(f),'--bank-seed',str(e),'--gate-seed',str(g),'--condition',c,'--arm',a,'--event',event,'--last',str(last)]
 if timestamp:args+=['--timestamp',timestamp]
 p=subprocess.run(args,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=420)
 if fail:
  if p.returncode==0 or 'reserved 2026 timestamp is forbidden' not in p.stderr:raise ValueError('reserved-date rejection failed')
  return None
 if p.returncode:raise RuntimeError('inspector '+event+' failed '+p.stderr[-1400:])
 out=json.loads(p.stdout)
 if out['design_sha256']!='54c2b5da917c6bd0b1be1d1ae61b229ebadfe2c595d1b8b99248bf7ffc402cd9' or out['annual_lock_sha256']!='60b81b024fa3ce011a31df2e4db458b246610bd7e35f4e1f6c7e7ba89002177e' or len(out['rows'])!=last:raise ValueError('inspector provenance or row count')
 for x in out['rows']:
  if not x['utc'].startswith(('2023','2024','2025')) or len(x['state_posterior'])!=6 or len(x['expert_probabilities'])!=4 or abs(sum(x['state_posterior'])-1)>1e-12:raise ValueError('inspector row shape')
  for v in x['matched_gates'].values():
   if len(v['weights'])!=4 or abs(sum(v['weights'])-1)>1e-12 or not math.isclose(sum(p*w for p,w in zip(x['expert_probabilities'],v['weights'])),v['direction_probability'],abs_tol=1e-12):raise ValueError('gate forecast arithmetic')
   if abs(sum(v['joint_mass'].values())-1)>1e-12:raise ValueError('joint probability')
  if event=='entry' and timestamp is None and x['fill'] is None:raise ValueError('not entry')
  if event=='blocked' and (x['decision_call']==0 or x['account_state']['available']):raise ValueError('not blocked')
  if event=='abstention' and (x['decision_call']!=0 or not x['account_state']['scheduled']):raise ValueError('not abstention')
 return out
ver=read(ROOT/'inspection/VERIFICATION.json')
if ver['status']!='pass_addendum_checks':raise ValueError('inspector verification')
for n,h in ver['source_sha256'].items():
 if sha(ROOT/'inspection'/n)!=h:raise ValueError('inspector source changed '+n)
before=originals();cases=[]
for args in ((1,42,43,'X1H','N','entry',10),(1,42,43,'X1H','N','blocked',1),(1,42,43,'X1H','N','abstention',1),(3,42,42,'X1','A','entry',1),(2,42,43,'X1','N','blocked',1)):
 x=call(*args);cases.append(x);print('passed guarded inspection',args[3],args[5],flush=True)
timestamp=cases[0]['rows'][0]['utc'];lookup=call(1,42,43,'X1H','N','all',1,timestamp)
if lookup['rows'][0]!=cases[0]['rows'][0]:raise ValueError('exact timestamp round trip')
cases.append(lookup);call(1,42,43,'X1H','N','all',1,'2026-01-01T00:00:00Z',True)
if originals()!=before:raise ValueError('original source/evidence changed')
private=HERE/'private';private.mkdir(mode=0o700,exist_ok=True)
with (private/'inspection_rows.json').open('x') as out:json.dump(cases,out,sort_keys=True);out.write('\n')
r={'status':'pass_guarded_inspection_cases','utc':datetime.now(timezone.utc).isoformat(),'original_source_files':before[0],'original_science_files':before[1],'inspector_source_sha256':sha(ROOT/'inspection/VERIFICATION.json'),'cases':{'x1h_entry_10':'pass','x1h_blocked':'pass','x1h_abstention':'pass','inherited_diagonal_entry':'pass','inherited_crossed_blocked':'pass','exact_utc_lookup':'pass','reserved_date_rejected':'pass'},'scope':'pre-2026 private saved artifacts; no individual rows disclosed','original_launcher_modified':False,'original_command_status':'unavailable: missing frozen inspect5a module'}
with (HERE/'INSPECTION_CASES.json').open('x') as out:json.dump(r,out,sort_keys=True,indent=2);out.write('\n')
print(json.dumps(r,sort_keys=True),flush=True)
