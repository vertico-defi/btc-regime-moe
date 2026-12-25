"""Isolated scheduler-driven rehearsal. Never uses market data or remote Git."""
import contextlib,hashlib,json,os,shutil,subprocess,tempfile
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch
import archive4a,diagnostics4a,evaluation4a,feature_stage4a,fit_core4a,forecast_stage4a,grid4a,orchestrator4a,pilot_models4a,pilot_recovery4a,postdiagnostics4a,publish4a,replay_stage4a,report4a,store4a,training4a
from inputs4a import ROOT as PRODUCTION_ROOT
from model_inputs4a import inputs,training_scalers
from inference4a import KEYS


def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('synthetic rehearsal requires resource guard')
 actual_sources=PRODUCTION_ROOT/'phase4a_runner/src'
 codes={p.name:feature_stage4a.sha(p) for p in sorted(actual_sources.glob('*.py'))}
 production_markers=('DESIGN_FROZEN.json','CONFIG_FROZEN.json','SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json','PHASE4A_COMPLETE.json')
 before={name:(feature_stage4a.sha(PRODUCTION_ROOT/name) if (PRODUCTION_ROOT/name).is_file() else None) for name in production_markers}
 with tempfile.TemporaryDirectory(dir=PRODUCTION_ROOT/'tmp',prefix='synthetic-rehearsal-') as name:
  root=Path(name);(root/'tmp').mkdir();(root/'logs').mkdir();(root/'phase4a_runner').mkdir();shutil.copytree(actual_sources,root/'phase4a_runner/src');shutil.copy(PRODUCTION_ROOT/'phase4a_runner/launch.sh',root/'phase4a_runner/launch.sh');shutil.copy(PRODUCTION_ROOT/'PROTOCOL.md',root/'PROTOCOL.md')
  rng=np.random.default_rng(413);n=64;x=rng.normal(size=(n,9));h=rng.normal(size=(n,5));u=rng.normal(size=(n,8));l=rng.normal(size=(n,8));y=(np.arange(n)%2).astype(float);t=np.arange(n,dtype='i8')*60000;idx=np.arange(n)
  masks={'A_fit':idx<16,'A_validation':(idx>=16)&(idx<24),'B_fit':(idx>=24)&(idx<40),'B_validation':(idx>=40)&(idx<48),'C':idx>=48};sc=training_scalers(x,u,l,masks['A_fit']);views=inputs(x,h,u,l,sc);training={'t':t,'y':y}
  fake_ex=root/'synthetic_upstream';upstream=fake_ex/'gate_hierarchical_moe_phase3a_20261221T222741Z';(upstream/'data').mkdir(parents=True);features=root/'features';features.mkdir();frozen={'feature_months':{}}
  for year in (2022,2023,2024,2025):
   for month in range(1,13):
    start=int(datetime(year,month,1,tzinfo=timezone.utc).timestamp()*1000);count=40 if month==1 else 2;ts=start+np.arange(count,dtype='i8')*60000;X=rng.normal(size=(count,9));H=rng.normal(size=(count,5));U=rng.normal(size=(count,8));L=rng.normal(size=(count,8));tag=f'{year}-{month:02}';path=features/(tag+'.npz');fields={'selected_timestamp':ts,'U':U,'L':L}
    for fold in (1,2,3):fields[f'X_fold{fold}']=X;fields[f'h_fold{fold}']=H
    np.savez(path,**fields);digest=feature_stage4a.sha(path);(features/(tag+'.json')).write_text(json.dumps({'sha256':digest}));frozen['feature_months'][tag]=digest
  source_hashes={}
  for fold in (1,2,3):
   year=2022+fold;times=[];contexts=[]
   for month in range(1,13):
    with np.load(features/f'{year}-{month:02}.npz',allow_pickle=False) as z:times.append(z['selected_timestamp']);contexts.append(z[f'h_fold{fold}'])
   for seed in (42,43,44):
    path=upstream/f'data/fold{fold}_seed{seed}_E.npz';np.savez(path,timestamp=np.concatenate(times),h=np.concatenate(contexts),B=np.full(sum(map(len,times)),.8));source_hashes[f'data/fold{fold}_seed{seed}_E.npz']=feature_stage4a.sha(path)
  upstream_config=upstream/'CONFIG_FROZEN.json';upstream_config.write_text(json.dumps({'artifact_sha256':source_hashes}))
  class Grid:
   def __init__(self):self.months={f'{year}-{month:02}':{'sha256':f'synthetic-{year}-{month}'} for year in (2023,2024,2025) for month in range(1,13)}
   def _identity(self):return (1,2,3,4,5)
   def read(self,lo,end):return np.broadcast_to(np.array([100.]),((end-lo)//100,))
  class Decimal:
   def direction(self,*args):raise AssertionError('flat fixture cannot touch a barrier')
  def synthetic_labels(clock,lo,end,guard):
   selected=np.asarray(clock,dtype='i8');return {'timestamp':selected,'observed':np.ones(len(selected),bool),'outcome':np.resize(np.array([0,1,2],dtype='i1'),len(selected)),'prefix_sha256':'synthetic-only'}
  current_sha=feature_stage4a.sha
  def source_sha(path):return 'c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8' if Path(path)==upstream_config else current_sha(path)
  actual_fit=training4a.fit
  def short_fit(*args,**kwargs):return actual_fit(*args,max_epochs=2,**kwargs)
  result_box={}
  with contextlib.ExitStack() as stack:
   for mod in (archive4a,diagnostics4a,evaluation4a,feature_stage4a,fit_core4a,forecast_stage4a,orchestrator4a,pilot_models4a,pilot_recovery4a,postdiagnostics4a,publish4a,replay_stage4a,report4a,store4a,training4a):stack.enter_context(patch.object(mod,'ROOT',root))
   stack.enter_context(patch.object(forecast_stage4a,'EX',fake_ex));stack.enter_context(patch.object(forecast_stage4a,'sha',side_effect=source_sha));stack.enter_context(patch.object(grid4a,'Grid',Grid));stack.enter_context(patch.object(replay_stage4a,'Grid',Grid));stack.enter_context(patch.object(pilot_models4a,'Grid',Grid));stack.enter_context(patch.object(replay_stage4a,'DecimalMidpoint',Decimal));stack.enter_context(patch.object(pilot_models4a,'DecimalMidpoint',Decimal));stack.enter_context(patch.object(replay_stage4a,'prior_control',return_value=None));stack.enter_context(patch.object(pilot_models4a,'prior_control',return_value=None));stack.enter_context(patch.object(replay_stage4a,'cutoff',return_value=.2));stack.enter_context(patch.object(pilot_models4a,'cutoff',return_value=.2));stack.enter_context(patch.object(diagnostics4a,'cutoff',return_value=.2));stack.enter_context(patch.object(diagnostics4a,'training_labels',side_effect=synthetic_labels));stack.enter_context(patch.object(training4a,'fit',side_effect=short_fit));stack.enter_context(patch.object(training4a,'fold_inputs',return_value=(training,masks,sc,views)));stack.enter_context(patch.object(forecast_stage4a,'fold_inputs',return_value=(training,masks,sc,views)))
   # Exercise full inference before filtering in the same graph as production.
   # The synthetic fixture has no predecessor checkpoints or real source hashes.
   import x0_clock4a,x0_adopt4a
   fixtures={};checked=set()
   class FixtureSource:
    def __init__(self,ex,fold,seed):
     if ex!=fake_ex:raise ValueError('synthetic source must stay isolated')
     self.fold=fold;self.cell=(fold,seed)
    def summary(self):return {'synthetic_only':True,'cell':list(self.cell)}
    def build(self,nets,scale,logit_fn,gates=None):
     ts=[t[24:]];xx=[views['X0'][0][24:]];hh=[views['X0'][1][24:]]
     for mo in range(1,13):
      with np.load(features/f'{2022+self.fold}-{mo:02}.npz',allow_pickle=False) as z:
       ts.append(z['selected_timestamp'])
       a,b=inputs(z[f'X_fold{self.fold}'],z[f'h_fold{self.fold}'],z['U'],z['L'],scale)['X0']
       xx.append(a);hh.append(b)
     tt,fx,fh=[np.concatenate(q) for q in (ts,xx,hh)]
     zz=logit_fn(nets,fx);pp=torch.sigmoid(torch.from_numpy(zz)).numpy()
     obj=x0_clock4a.Clock(tt,fx,fh,zz,pp)
     if gates is not None:
      obj.add_gates(*(x0_clock4a.gate_weights(gates['X0',arm],fh) for arm in ('A','N')))
      fixtures[self.cell]=obj
     return obj
    def check_calibration(self,c):
     if any(not c['X0',a]['slope']>0 for a in ('F','A','N')):raise ValueError('synthetic C')
    def check_e(self,e):
     obj=fixtures[self.cell];i=x0_clock4a.locate(obj.t,e['timestamp'])
     x0_clock4a.exact(obj.z[i],e['z_B0'],'synthetic saved E logits')
     x0_clock4a.exact(obj.p[i],e['P_B0'],'synthetic saved E probabilities')
     for a in ('F','A','N'):
      weight=np.full_like(obj.p,.25) if a=='F' else obj.w[a]
      x0_clock4a.exact((obj.p*weight).sum(axis=1)[i],e['p_X0_'+a],'synthetic E mixture')
     checked.add(self.cell)
   stack.enter_context(patch.object(training4a,'EX',fake_ex))
   stack.enter_context(patch.object(x0_clock4a,'Source',FixtureSource))
   stack.enter_context(patch.object(x0_adopt4a,'adopt_if_eligible',return_value=False))
   def freeze():
    design={'status':'frozen_complete','pipeline_integrated':True,'scope':'synthetic-only','feature_months':frozen['feature_months'],'feature_dictionary':'Synthetic fixture features only.','primary':{'contrast':'D_X2_minus_X1'},'contrasts':{},'execution':{},'optimisation':{},'versions':{},'expected':{}};(root/'DESIGN_FROZEN.json').write_text(json.dumps(design));inventory={f'src/{p.name}':current_sha(p) for p in (root/'phase4a_runner/src').glob('*.py')};inventory['launch.sh']=current_sha(root/'phase4a_runner/launch.sh');(root/'CODE_MANIFEST.json').write_text(json.dumps(inventory));dh=current_sha(root/'DESIGN_FROZEN.json');result_box['design']=dh;return dh
   def design():return dict(frozen,predecessor_design_sha256='synthetic-only'),result_box['design']
   for mod in (training4a,forecast_stage4a,replay_stage4a,pilot_models4a,pilot_recovery4a,diagnostics4a,postdiagnostics4a):stack.enter_context(patch.object(mod,'design',side_effect=design))
   def recovery(model,pilot):
    folder=root/'synthetic-recovery';folder.mkdir();X=views['X3'][0];a=np.flatnonzero(masks['A_fit']);b=np.flatnonzero(masks['A_validation']);expert=pilot_recovery4a._fit_test(folder/'expert','E1','X3',(X[a],y[a]),(X[b],y[b]));H=views['X2'][1];X2=views['X2'][0];a=np.flatnonzero(masks['B_fit']);b=np.flatnonzero(masks['B_validation']);za=training4a.logits(model[0]['B1'],X2[a]);zb=training4a.logits(model[0]['B1'],X2[b]);gate=pilot_recovery4a._fit_test(folder/'gate','N','X2',(H[a],y[a],za),(H[b],y[b],zb));payload={'status':'pass','scope':'synthetic-only','design_sha256':result_box['design'],'canonical_accounts':pilot['canonical_accounts'],'aliases':pilot['aliases'],'model_replay_sha256':current_sha(root/'pilot/model_replay_component.json'),'recovery':{'expert_fit':expert,'neural_gate_fit':gate}}
    feature_stage4a.atomic('pilot/INTEGRATED_VERIFIED.json',payload);return payload
   def publish(stage):
    payload=publish4a.prepare(stage);result_box.setdefault('publish_stages',[]).append(stage)
    result_box.setdefault('publication_payloads',{})[stage]={name:hashlib.sha256(data).hexdigest() for name,data in payload.items()}
   def science():
    for fold in (1,2,3):
     for seed in (42,43,44):evaluation4a._cell(fold,seed,result_box['design'])
    ev=json.loads((root/'evaluation_intermediate.json').read_text());report=json.loads((root/'report_intermediate.json').read_text())
    if ev['status']!='pass_intermediate' or report['status']!='pass_intermediate':raise ValueError('synthetic evaluation or report incomplete')
    feature_stage4a.atomic('SCIENCE_COMPLETE.json',{'status':'pass','scope':'synthetic-only','design_sha256':result_box['design']})
   def replay(fold,seed):
    if (fold,seed)!=(1,42):return replay_stage4a.run_cell(fold,seed)
    original=replay_stage4a.commit;seen=[]
    def interrupt(*args,**kwargs):
     value=original(*args,**kwargs);seen.append(args[2])
     if len(seen)==3:raise InterruptedError('synthetic account recovery rehearsal')
     return value
    try:
     with patch.object(replay_stage4a,'commit',side_effect=interrupt):replay_stage4a.run_cell(fold,seed)
    except InterruptedError:pass
    else:raise ValueError('synthetic account interruption was not exercised')
    before={key:current_sha(store4a._safe(fold,seed,key)/'COMMIT.json') for key in seen}
    cell=replay_stage4a.run_cell(fold,seed)
    if len(before)!=3 or before!={key:current_sha(store4a._safe(fold,seed,key)/'COMMIT.json') for key in seen}:raise ValueError('synthetic committed accounts changed on restart')
    return cell
   def finish():
    if result_box.get('publish_stages')!=['implementation','pilot','final_results']:raise ValueError('synthetic publication stages incomplete')
    script=root/'synthetic_git_check.py';script.write_text('''import hashlib,json,os,shutil,subprocess\nfrom pathlib import Path\nif os.readlink("/proc/self/ns/net")==os.environ.get("PHASE4A_PARENT_NETNS"):raise RuntimeError("network namespace was not isolated")\nroot=Path("/tmp");git=root/"git-fixture";git.mkdir();remote=git/"remote.git";work=git/"work";fresh=git/"fresh"\nenv={**os.environ,"GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_TERMINAL_PROMPT":"0","GIT_AUTHOR_NAME":"Synthetic","GIT_AUTHOR_EMAIL":"synthetic@example.invalid","GIT_COMMITTER_NAME":"Synthetic","GIT_COMMITTER_EMAIL":"synthetic@example.invalid"}\ndef run(*args,cwd=None,input=None):return subprocess.run(["git",*map(str,args)],cwd=cwd,env=env,input=input,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout\nrun("init","--bare","--initial-branch=main",remote);run("init","--initial-branch=main",work);(work/"README.md").write_text("synthetic only\\n");run("add","README.md",cwd=work);run("commit","-qm","base",cwd=work);run("remote","add","origin",remote,cwd=work);run("push","-q","origin","main",cwd=work)\nchecks=json.loads((root/"synthetic_payload_hashes.json").read_text());commits={}\nfor stage in ("implementation","pilot","final_results"):\n source=root/"publication/snapshots"/stage;dest=work/"synthetic/thesis";dest.mkdir(parents=True,exist_ok=True)\n for name in checks[stage]:\n  p=dest/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/name,p)\n run("add","--","synthetic/thesis",cwd=work);run("commit","-qm",stage,cwd=work);head=run("rev-parse","HEAD",cwd=work).decode().strip();run("push","-q","origin","main",cwd=work);remote_head=run("ls-remote","--heads",remote,"refs/heads/main").decode().split()[0]\n if head!=remote_head:raise ValueError("synthetic remote head mismatch")\n commits[stage]=head\nrun("clone","-q","--branch","main",remote,fresh)\nfor stage,files in checks.items():\n for name,digest in files.items():\n  path="synthetic/thesis/"+name;data=run("show",commits[stage]+":"+path,cwd=fresh);oid=run("rev-parse",commits[stage]+":"+path,cwd=fresh).decode().strip();actual=run("hash-object","--stdin",cwd=fresh,input=data).decode().strip()\n  if hashlib.sha256(data).hexdigest()!=digest or oid!=actual:raise ValueError("synthetic remote content mismatch "+path)\nprint(json.dumps({"status":"pass","scope":"synthetic-only","commits":commits,"files_verified":sum(map(len,checks.values()))}))\n''')
    (root/'synthetic_payload_hashes.json').write_text(json.dumps(result_box['publication_payloads']))
    parent=os.readlink('/proc/self/ns/net');env={**os.environ,'PHASE4A_PARENT_NETNS':parent};venv=archive4a.EX/'macrohft_benchmark/.venv311'
    args=['bwrap','--ro-bind','/','/','--dev','/dev','--bind',str(root),'/tmp','--ro-bind',str(venv),'/tmp/_venv','--tmpfs',str(archive4a.EX.parent),'--unshare-net','--chdir','/tmp','--setenv','HOME','/tmp','--','/tmp/_venv/bin/python','-I','-B','/tmp/synthetic_git_check.py']
    (root/'_venv').mkdir(exist_ok=True);proc=subprocess.run(args,capture_output=True,text=True,env=env,timeout=300)
    if proc.returncode:raise RuntimeError('synthetic isolated Git failed: '+proc.stderr[-4000:])
    check=json.loads(proc.stdout.strip().splitlines()[-1]);result_box['git']=check
    return {'status':'synthetic_stages_complete','scope':'synthetic-only','git':check}
   stages={'freeze':freeze,'publish':publish,'fit':training4a.fit_cell,'forecast':lambda f,s,m:forecast_stage4a.run(f,s,*m),'pilot':lambda m:pilot_models4a.run(*m),'recovery':recovery,'config':orchestrator4a.config,'replay':replay,'diagnostics':diagnostics4a.run_cell,'evaluation':evaluation4a.run,'postdiagnostics':postdiagnostics4a.run,'report':report4a.run,'science':science,'archive':archive4a.run,'finish':finish}
   # Synthetic coverage/support inventories are derived from the generated data only.
   feature_stage4a.atomic('feature_summary.json',{'status':'synthetic-only','fold_common_counts':{str(f):{k:int(masks[k+'_fit'].sum()+masks[k+'_validation'].sum()) if k in ('A','B') else int(masks['C'].sum()) if k=='C' else 62 for k in ('A','B','C','E')} for f in (1,2,3)}})
   feature_stage4a.atomic('supervised_support.json',{'records':[{'fold':f,'common_training_support':{k:{'hits':int(masks[k].sum())} for k in ('A_fit','A_validation','B_fit','B_validation','C')}} for f in (1,2,3)]})
   coverage=[]
   for tag in ['2021-12']+sorted(frozen['feature_months']):
    path=root/'l1_projection'/f'{tag}.receipt.json';path.parent.mkdir(exist_ok=True);path.write_text(json.dumps({'counts':{'valid':0 if tag=='2021-12' else (40 if tag.endswith('-01') else 2),'invalid':0},'scope':'synthetic-only'}));coverage.append({'month':tag,'receipt_sha256':current_sha(path)})
   feature_stage4a.atomic('extraction_authentication.json',{'status':'synthetic-only','months_receipts':coverage})
   result=orchestrator4a.graph(stages)
   if result['status']!='synthetic_stages_complete':raise ValueError('synthetic scheduler did not finish')
   if {p.name:feature_stage4a.sha(p) for p in sorted(actual_sources.glob('*.py'))}!=codes:raise RuntimeError('implementation changed during synthetic rehearsal')
   after={name:(feature_stage4a.sha(PRODUCTION_ROOT/name) if (PRODUCTION_ROOT/name).is_file() else None) for name in production_markers}
   if before!=after:raise RuntimeError('synthetic rehearsal modified production markers')
   if checked!=set(orchestrator4a.CELLS):raise RuntimeError('incomplete synthetic X0 forward coverage')
   components=['feature_join','expert_fit','shared_bank','gate_fit','forecast','replay','recovery','account_store','evaluation','report','archive','mock_publication']
   receipt={'status':'pass','scope':'synthetic-only','synthetic_only':True,'same_driver_graph':True,'production_markers_created':False,'verified_components':components,'code_sha256':codes,'synthetic_git':result['git'],'synthetic_x0_clock_cells':len(checked),'synthetic_accounts':198,'synthetic_contrasts':44,'synthetic_intervals':132}
   # The atomic helper is rebound to the synthetic fixture during the run.
   path=PRODUCTION_ROOT/'synthetic_end_to_end.json';tmp=path.with_name(path.name+'.tmp')
   with tmp.open('w') as f:json.dump(receipt,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
   os.replace(tmp,path);return receipt
