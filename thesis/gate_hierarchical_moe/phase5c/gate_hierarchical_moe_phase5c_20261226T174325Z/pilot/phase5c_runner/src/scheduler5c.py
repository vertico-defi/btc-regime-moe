"""Receipt-driven Phase 5C downstream scheduler; no rehearsal recursion."""
import json,os,time
from pathlib import Path
import analysis5c,archive5c,budget5c,config5c,diagnostics5c,freeze5c,lock5c,parent_audit5c as auth,pilot5c,postinspect5c,production5c,publish5c,recovery5c,report5c,science5c,scope5c,scoring5c,store5c
STAGES=('pilot','recovery','budget','config','production','lock','scoring','analysis','diagnostics','postinspect','report','science','archive')
def event(root,stage,state):
 path=root/'logs/stages.jsonl';path.parent.mkdir(mode=0o700,parents=True,exist_ok=True);fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a') as f:f.write(json.dumps({'stage':stage,'state':state,'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'worker_pid':os.getpid()})+'\n');f.flush();os.fsync(f.fileno())
def artifacts(root,stage):
 if stage=='pilot':
  files=['pilot/BOUNDARY.json','pilot/INTEGRATED_VERIFIED.json']
  for name in ('E1','K6N','K6'):
   files += [f'pilot/accounts/fold3_e42_{name}_p20/{x}' for x in ('binding.json','arrays.npz','COMMIT.json')]
  return files
 if stage=='recovery':return ['pilot/RECOVERY_VERIFIED.json']
 if stage=='budget':return ['pilot/STORAGE_BUDGET.json']
 if stage=='config':return ['CONFIG_FROZEN.json']
 if stage=='production':return ['receipts/PRODUCTION_ACCOUNTS.json']+[f'accounts/fold3_e{seed}_K6N_p20/{x}' for seed in (42,43,44) for x in ('binding.json','arrays.npz','COMMIT.json')]
 if stage=='lock':return ['receipts/ACCOUNT_LOCK.json']+[f'numeric/canonical/{x}' for x in ('binding.json','arrays.npz','COMMIT.json')]
 if stage=='scoring':return ['receipts/SCORING_VERIFIED.json']+[f'numeric/scoring/{x}' for x in ('binding.json','arrays.npz','COMMIT.json')]
 if stage in ('analysis','diagnostics'):
  folder='analysis/registered' if stage=='analysis' else 'diagnostics/aggregate';return [f'{folder}/{x}' for x in ('binding.json','payload.json','COMMIT.json')]
 if stage=='postinspect':
  r=json.loads((root/'receipts/INSPECTION_POST_PRODUCTION.json').read_text());return ['receipts/INSPECTION_POST_PRODUCTION.json']+[v['private_log'] for v in r['cases'].values()]
 if stage=='report':
  m=json.loads((root/'review/REPORT_MANIFEST.json').read_text());return ['review/REPORT_MANIFEST.json']+m['files']
 if stage=='science':return ['SCIENCE_COMPLETE.json']
 if stage=='archive':return ['ARCHIVE_VERIFIED.json','review/accepted/'+archive5c.NAME]
 raise ValueError('unknown stage')
def verify_stage(root,stage,design,dependencies):
 path=root/'receipts/stages'/f'{stage}.json'
 if not path.exists():return False
 if path.is_symlink():raise ValueError('unsafe stage receipt')
 r=json.loads(path.read_text())
 if r.get('status')!='verified' or r.get('stage')!=stage or r.get('design_sha256')!=design or r.get('dependencies')!=dependencies:raise ValueError('stale stage receipt: '+stage)
 expected=artifacts(root,stage)
 if set(r['artifacts'])!=set(expected):raise ValueError('stage artifact inventory: '+stage)
 for name in expected:
  p=root/name
  if p.is_symlink() or not p.is_file() or auth.sha(p)!=r['artifacts'][name]:raise ValueError('stage artifact changed: '+name)
 return True
def queue(root,stage):
 try:publish5c.prepare(root,stage);event(root,'publication_'+stage,'queued')
 except Exception as e:
  event(root,'publication_'+stage,'preparation_failed');v=store5c.encode({'stage':stage,'status':'pending','error_type':type(e).__name__,'reason':str(e).replace(str(Path.home()),'<HOME>')[:500]});p=root/'publication/pending'/(stage+'_'+store5c.sha(v)[:16]+'.json');store5c.put_once(p,v)
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);callbacks={'pilot':pilot5c.run,'recovery':recovery5c.run,'budget':budget5c.run,'config':config5c.run,'production':production5c.run,'lock':lock5c.run,'scoring':scoring5c.run,'analysis':analysis5c.run,'diagnostics':diagnostics5c.run,'postinspect':postinspect5c.run,'report':report5c.run,'science':science5c.run,'archive':archive5c.run};dependencies={};queue(root,'implementation')
 for stage in STAGES:
  if guard() is not True:raise RuntimeError('lost resource guard')
  if not verify_stage(root,stage,design,dependencies):
   event(root,stage,'starting');callbacks[stage](root,guard);names=artifacts(root,stage);r={'status':'verified','stage':stage,'design_sha256':design,'dependencies':dict(dependencies),'artifacts':{n:auth.sha(root/n) for n in names}};store5c.put_once(root/'receipts/stages'/f'{stage}.json',store5c.encode(r));verify_stage(root,stage,design,dependencies);event(root,stage,'verified')
  dependencies[stage]=auth.sha(root/'receipts/stages'/f'{stage}.json')
  if stage=='config':queue(root,'pilot')
 queue(root,'final_results')
 for stage in publish5c.STAGES:
  delay=5
  while True:
   if guard() is not True:raise RuntimeError('lost resource guard')
   try:publish5c.publish(root,stage,guard);event(root,'publication_'+stage,'verified');break
   except Exception as e:
    event(root,'publication_'+stage,'retry_pending')
    if scope5c.fixture(root):raise
    time.sleep(delay);delay=min(300,delay*2)
 return {'status':'pass_downstream_pipeline','design_sha256':design,'stages':len(STAGES),'scope':'synthetic_only' if scope5c.fixture(root) else 'production'}
