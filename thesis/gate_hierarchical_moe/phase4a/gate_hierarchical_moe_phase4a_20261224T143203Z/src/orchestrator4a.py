"""Ordered, checkpoint-aware Phase 4A stage graph; not launched before freeze checks."""
import json,os,queue,threading,traceback
from inputs4a import ROOT
from feature_stage4a import atomic,sha

CELLS=[(f,s) for f in (1,2,3) for s in (42,43,44)]

def graph(stages):
 """The synthetic scheduler fixture and production use the same stage order."""
 token=stages['freeze']()
 stages['publish']('implementation')
 initial=stages['fit'](1,42);stages['forecast'](1,42,initial)
 pilot=stages['pilot'](initial);verified=stages['recovery'](initial,pilot);stages['config'](token,verified)
 stages['publish']('pilot')
 for fold,seed in CELLS:
  if (fold,seed)!=(1,42):
   model=stages['fit'](fold,seed);stages['forecast'](fold,seed,model)
  stages['replay'](fold,seed)
 for fold,seed in CELLS:stages['diagnostics'](fold,seed)
 stages['evaluation']();stages['postdiagnostics']();stages['report']();stages['science']();stages['archive']();stages['publish']('final_results')
 return stages['finish']()

class Publisher:
 def __init__(self):
  self.jobs=queue.Queue();self.thread=threading.Thread(target=self.worker,name='phase4a-publication',daemon=False);self.thread.start()
 def worker(self):
  from publish4a import attempt
  while True:
   stage=self.jobs.get()
   try:
    if stage is None:return
    try:attempt(stage)
    except Exception as e:atomic('github_status.json',{'status':'pending','stage':stage,'reason':str(e)[:400]})
   finally:self.jobs.task_done()
 def submit(self,stage):self.jobs.put(stage)
 def finish(self):self.jobs.put(None);self.thread.join()

def config(design_hash,pilot):
 path=ROOT/'CONFIG_FROZEN.json';payload={'status':'frozen_complete','design_sha256':design_hash,'pilot_sha256':sha(ROOT/'pilot/INTEGRATED_VERIFIED.json'),'canonical_annual_accounts':198,'annual_aliases':18,'linked_canonical':66,'daily_canonical':72336}
 if pilot.get('status')!='pass' or pilot.get('design_sha256')!=design_hash:raise ValueError('integrated pilot mismatch')
 if path.exists():
  if json.loads(path.read_text())!=payload:raise ValueError('frozen config changed')
 else:atomic('CONFIG_FROZEN.json',payload)
 return payload

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('production graph requires guard')
 from freeze4a import freeze
 from training4a import fit_cell
 from forecast_stage4a import run as forecast
 from pilot_models4a import run as pilot
 from pilot_recovery4a import run as recovery
 from replay_stage4a import run_cell as replay
 from diagnostics4a import run_cell as diagnostics
 from evaluation4a import run as evaluation
 from postdiagnostics4a import run as postdiagnostics
 from report4a import run as report
 from finalize4a import science,complete
 from archive4a import run as archive
 pub=Publisher();models={}
 def fit_stage(fold,seed):
  atomic('phase4a_status.json',{'phase':'model_fitting','fold':fold,'seed':seed});value=fit_cell(fold,seed);models[(fold,seed)]=value;return value
 def forecast_stage(fold,seed,model):
  atomic('phase4a_status.json',{'phase':'forecast_generation','fold':fold,'seed':seed});return forecast(fold,seed,*model)
 def pilot_stage(model):
  p=ROOT/'pilot/model_replay_component.json'
  if p.exists():
   d=json.loads(p.read_text())
   if d.get('status')!='pass_model_replay_component' or d.get('design_sha256')!=sha(ROOT/'DESIGN_FROZEN.json') or d.get('forecast_sha256')!=json.loads((ROOT/'forecasts/fold1_seed42/COMMIT.json').read_text())['E_sha256']:raise ValueError('pilot component identity mismatch')
   return d
  atomic('phase4a_status.json',{'phase':'real_data_model_pilot'});return pilot(*model)
 def recovery_stage(model,pilot_result):
  p=ROOT/'pilot/INTEGRATED_VERIFIED.json'
  if p.exists():
   d=json.loads(p.read_text())
   if d.get('status')!='pass' or d.get('design_sha256')!=sha(ROOT/'DESIGN_FROZEN.json') or d.get('model_replay_sha256')!=sha(ROOT/'pilot/model_replay_component.json'):raise ValueError('integrated pilot identity mismatch')
   return d
  atomic('phase4a_status.json',{'phase':'real_data_recovery_tests'});return recovery(model[0])
 def diagnostic_stage(fold,seed):
  p=ROOT/f'review/diagnostics/fold{fold}_seed{seed}.json';m=ROOT/f'review/diagnostics/fold{fold}_seed{seed}_COMMIT.json'
  if m.exists():
   d=json.loads(m.read_text())
   if d.get('status')!='pass_intermediate' or sha(p)!=d['sha256'] or sha(ROOT/f'cells/fold{fold}_seed{seed}/COMMIT.json')!=d['cell_commit_sha256'] or sha(ROOT/f'forecasts/fold{fold}_seed{seed}/COMMIT.json')!=d['forecast_commit_sha256']:raise ValueError('diagnostic identity mismatch')
   return d
  atomic('phase4a_status.json',{'phase':'diagnostics','fold':fold,'seed':seed});return diagnostics(fold,seed)
 def evaluation_stage():atomic('phase4a_status.json',{'phase':'statistical_evaluation'});return evaluation()
 def post_stage():atomic('phase4a_status.json',{'phase':'feature_and_model_diagnostics'});return postdiagnostics()
 def report_stage():atomic('phase4a_status.json',{'phase':'reporting'});return report()
 def science_stage():atomic('phase4a_status.json',{'phase':'science_verification'});return science()
 def archive_stage():atomic('phase4a_status.json',{'phase':'independent_archive_verification'});return archive()
 def finish():
  pub.finish();state=json.loads((ROOT/'github_status.json').read_text()) if (ROOT/'github_status.json').exists() else {}
  if state.get('status')!='verified' or set(state.get('verified',{}))!={'implementation','pilot','final_results'}:
   atomic('phase4a_status.json',{'phase':'SCIENCE_COMPLETE_PUBLICATION_PENDING','reason':state.get('reason','publication not verified')});return {'status':'SCIENCE_COMPLETE_PUBLICATION_PENDING'}
  result=complete();atomic('phase4a_status.json',{'phase':'PHASE4A_COMPLETE','receipt':result});return result
 stages={'freeze':freeze,'publish':pub.submit,'fit':fit_stage,'forecast':forecast_stage,'pilot':pilot_stage,'recovery':recovery_stage,'config':config,'replay':replay,'diagnostics':diagnostic_stage,'evaluation':evaluation_stage,'postdiagnostics':post_stage,'report':report_stage,'science':science_stage,'archive':archive_stage,'finish':finish}
 try:return graph(stages)
 except BaseException:
  pub.finish();raise
