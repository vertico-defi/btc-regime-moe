"""Receipt-driven post-freeze stage scheduler; publication is independent."""
import json,os,time
from pathlib import Path
import scope6a,account_lock6a,analysis_stage6a,archive6a,budget6a,config6a,design6a,diagnostic_check6a,diagnostics_stage6a,fit_stage6a,forecast_stage6a,pilot6a,postinspect6a,production6a,publish6a,recovery6a,report6a,science6a,scoring6a,scoring_check6a,scoring_detail6a,state_diagnostics6a,store6a,visual_check6a
ROOT=Path(__file__).resolve().parents[2]
STAGES=('pilot','recovery','budget','config','fits','forecasts','production','lock','scoring','predictive','scoring_check','analysis','state','diagnostics','diagnostic_check','report','visual','postinspect','science','archive')
def sha(p):return store6a.sha(Path(p).read_bytes())
def event(stage,state,detail=None):
 p=ROOT/'logs/progress.log';p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600);v={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'worker_pid':os.getpid(),'stage':stage,'state':state}
 if detail is not None:v['detail']=detail
 with os.fdopen(fd,'a') as f:f.write(json.dumps(v,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())
def artifacts(stage):
 if stage=='pilot':return ['pilot/BOUNDARY.json','pilot/INTEGRATED_VERIFIED.json']+[f'pilot/accounts/fold1_e42_{p}_p20/{x}' for p in ('G','GC','H','S','P') for x in ('binding.json','arrays.npz','COMMIT.json')]+[f'pilot/fits/fold1/{x}' for x in ('binding.json','payload.json','COMMIT.json','gains/binding.json','gains/payload.json','gains/COMMIT.json','C_forecast/binding.json','C_forecast/arrays.npz','C_forecast/COMMIT.json')]+[f'pilot/forecasts/fold1/{x}' for x in ('binding.json','arrays.npz','COMMIT.json')]
 direct={'recovery':['pilot/RECOVERY_VERIFIED.json'],'budget':['pilot/STORAGE_BUDGET.json'],'config':['CONFIG_FROZEN.json'],'fits':['receipts/FITS_VERIFIED.json'],'forecasts':['receipts/FORECASTS_VERIFIED.json'],'production':['receipts/PRODUCTION_ACCOUNTS.json'],'lock':['receipts/ACCOUNT_LOCK.json'],'scoring':['receipts/SCORING_VERIFIED.json'],'scoring_check':['receipts/SCORING_COMPLETENESS.json'],'diagnostic_check':['receipts/DIAGNOSTICS_COMPLETENESS.json'],'visual':['receipts/REPORT_VISUAL_CHECK.json'],'postinspect':['receipts/POST_PRODUCTION_INSPECTION.json'],'science':['SCIENCE_COMPLETE.json'],'archive':['ARCHIVE_VERIFIED.json','review/accepted/'+archive6a.NAME]}
 if stage in direct:
  names=list(direct[stage])
  if stage=='fits':names += [f'fits/fold{f}/{x}' for f in (1,2,3) for x in ('binding.json','payload.json','COMMIT.json','gains/binding.json','gains/payload.json','gains/COMMIT.json','C_forecast/binding.json','C_forecast/arrays.npz','C_forecast/COMMIT.json')]
  if stage=='forecasts':names += [f'forecasts/fold{f}/{x}' for f in (1,2,3) for x in ('binding.json','arrays.npz','COMMIT.json')]
  if stage=='production':names += [f'accounts/fold{f}_e{seed}_{policy}_p20/{x}' for f in (1,2,3) for seed in (42,43,44) for policy in ('G','GC','H','S','P') for x in ('binding.json','arrays.npz','COMMIT.json')]
  if stage=='lock':names += [f'numeric/canonical/{x}' for x in ('binding.json','arrays.npz','COMMIT.json')]
  if stage=='scoring':names += [f'numeric/scoring/{x}' for x in ('binding.json','arrays.npz','COMMIT.json')]
  if stage=='postinspect':names += [x['private_log'] for x in json.loads((ROOT/'receipts/POST_PRODUCTION_INSPECTION.json').read_text())['cases'].values()]
  return names
 folders={'predictive':'analysis/predictive_detail','analysis':'analysis/registered','state':'diagnostics/state','diagnostics':'diagnostics/aggregate'}
 if stage in folders:return [folders[stage]+'/'+x for x in ('binding.json','payload.json','COMMIT.json')]
 if stage=='report':
  m=json.loads((ROOT/'review/REPORT_MANIFEST.json').read_text());return ['review/REPORT_MANIFEST.json']+m['files']
 raise ValueError('unknown stage')
def check(stage,design,dependencies):
 p=ROOT/'receipts/stages'/f'{stage}.json'
 if not p.exists():return False
 if p.is_symlink():raise ValueError('unsafe stage receipt')
 r=json.loads(p.read_text())
 if r.get('status')!='verified' or r.get('scope')!=('synthetic_only' if scope6a.fixture(ROOT) else 'production') or r.get('stage')!=stage or r.get('design_sha256')!=design or r.get('dependencies')!=dependencies:raise ValueError('stale stage receipt '+stage)
 names=artifacts(stage)
 if set(r['artifacts'])!=set(names):raise ValueError('stage artifact inventory '+stage)
 for name in names:
  q=ROOT/name
  if q.is_symlink() or not q.is_file() or sha(q)!=r['artifacts'][name]:raise ValueError('stage artifact changed '+name)
 return True
def queue(stage):
 try:publish6a.prepare(stage);event('publication_'+stage,'queued')
 except Exception as e:
  event('publication_'+stage,'preparation_failed',type(e).__name__);v=store6a.encode({'stage':stage,'status':'pending','error_type':type(e).__name__,'reason':str(e).replace(str(Path.home()),'<HOME>')[:500]});store6a.put_once(ROOT/'publication/pending'/(stage+'_'+store6a.sha(v)[:16]+'.json'),v)
def run(guard):
 if guard() is not True:raise RuntimeError('real resource guard required')
 design=design6a.verify(ROOT);callbacks={'pilot':pilot6a.run,'recovery':recovery6a.run,'budget':budget6a.run,'config':config6a.run,'fits':fit_stage6a.run,'forecasts':forecast_stage6a.run,'production':production6a.run,'lock':account_lock6a.run,'scoring':scoring6a.run,'predictive':scoring_detail6a.run,'scoring_check':scoring_check6a.run,'analysis':analysis_stage6a.run,'state':state_diagnostics6a.run,'diagnostics':diagnostics_stage6a.run,'diagnostic_check':diagnostic_check6a.run,'report':report6a.run,'visual':visual_check6a.run,'postinspect':postinspect6a.run,'science':science6a.run,'archive':archive6a.run};dependencies={};queue('implementation')
 for stage in STAGES:
  if guard() is not True:raise RuntimeError('lost resource guard')
  if not check(stage,design,dependencies):
   event(stage,'starting');start=time.monotonic();callbacks[stage](guard);names=artifacts(stage);r={'status':'verified','scope':'synthetic_only' if scope6a.fixture(ROOT) else 'production','stage':stage,'design_sha256':design,'dependencies':dict(dependencies),'artifacts':{n:sha(ROOT/n) for n in names},'elapsed_seconds':round(time.monotonic()-start,3)};store6a.put_once(ROOT/'receipts/stages'/f'{stage}.json',store6a.encode(r));check(stage,design,dependencies);event(stage,'verified',{'elapsed_seconds':r['elapsed_seconds']})
  dependencies[stage]=sha(ROOT/'receipts/stages'/f'{stage}.json')
  if stage=='config':queue('pilot')
 queue('final_results')
 for stage in publish6a.STAGES:
  delay=5
  while True:
   if guard() is not True:raise RuntimeError('lost resource guard')
   try:publish6a.publish(stage,guard);event('publication_'+stage,'verified');break
   except Exception as e:
    event('publication_'+stage,'retry_pending',type(e).__name__)
    if scope6a.fixture(ROOT):raise
    time.sleep(delay);delay=min(300,delay*2)
 return {'status':'pass_postfreeze_scheduler','design_sha256':design,'stages':len(STAGES)}
