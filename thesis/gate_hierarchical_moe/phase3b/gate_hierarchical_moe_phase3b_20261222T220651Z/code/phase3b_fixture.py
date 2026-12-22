"""Isolated end-to-end Phase 3B driver fixture; no real data or remote push."""
import copy,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np,pandas as pd,torch
import engine
from clock import make_parts
from mixture import expert
from phase3b_registry import ARMS,TASKS,FOLDS,SEEDS
from phase3b_joint import fit,System
from phase3b_paths import run_account

def run():
 import phase3b_driver as driver,phase3b_evaluate as ev,phase3b_report as report,phase3b_package as package
 actual=Path(__file__).resolve().parent.parent;code=actual/'code';launcher=actual/'run_phase3b.sh';checkout=actual/'publication_fixture'
 if not (checkout/'test_publish.py').is_file():raise RuntimeError('local scoped publisher fixture unavailable')
 with tempfile.TemporaryDirectory(prefix='p3b-driver-fixture-') as td:
  root=Path(td);run=root/'run';p1=root/'p1';p2=root/'p2';p3=root/'p3a';fitroot=root/'fit';state={};rng=np.random.default_rng(42);x=rng.normal(size=(38,9));h=x[:,:5];y=rng.integers(0,2,38).astype(float)
  for p in (run/'review',run/'data',run/'calibration',run/'fits',p1/'runs/phase1',p2/'data',p2/'review',p3/'review'):p.mkdir(parents=True,exist_ok=True)
  for name in ('PROTOCOL.md','AMENDMENTS.md','RUNBOOK.md','STATUS.md','run_phase3b.sh'):shutil.copy2(actual/name,run/name)
  shutil.copytree(code,run/'code',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
  (run/'DESIGN_FROZEN.json').write_text('{}\n');(run/'CONFIG_FROZEN.json').write_text(json.dumps({'artifact_sha256':{}})+'\n');(run/'status.json').write_text('{"fixture_only":true}\n');cfg_hash=engine.sha(run/'CONFIG_FROZEN.json')
  states={}
  for name in ('E1','E2','E3','E4','S'):
   model=expert(1,42,name)
   with torch.no_grad():model[-1].bias.fill_(.9)
   states[name]={k:v.detach().clone() for k,v in model.state_dict().items()}
  def fake_fit(fold,seed):
   if (fold,seed)!=(1,42):raise ValueError('fixture supports one synthetic bank')
   models={};results={};fitroot.mkdir(parents=True,exist_ok=False)
   for arm in TASKS:
    model,result=fit(1,42,arm,states,(x[:30],h[:30],y[:30]),(x[30:],h[30:],y[30:]),fingerprint='fixture-'+arm,checkpoint_dir=fitroot/arm,max_epochs=3,patience=20,batch_size=8);models[arm]=model;results[arm]=result
   # Genuine epoch-zero and later interruption recovery in isolated directories.
   for arm in ('Nf','Nj'):
    for stop in (0,1):
     dest=fitroot/f'restart_{arm}_{stop}';args=dict(fingerprint='fixture-'+arm,checkpoint_dir=dest,max_epochs=3,patience=20,batch_size=8)
     try:fit(1,42,arm,states,(x[:30],h[:30],y[:30]),(x[30:],h[30:],y[30:]),interrupt_after=stop,**args)
     except InterruptedError:pass
     else:raise ValueError('fixture fit interruption not observed')
     model,result=fit(1,42,arm,states,(x[:30],h[:30],y[:30]),(x[30:],h[30:],y[30:]),**args)
     if result!=results[arm] or any(not torch.equal(v,model.state_dict()[k]) for k,v in models[arm].state_dict().items()):raise ValueError('fixture fit recovery mismatch')
   state['models']=models;state['results']=results
  def stream_spec(fold,seed,arm):
   year=2022+fold;lo=int(np.datetime64(f'{year}-01-01T00:00:00','ms').astype('int64'));hi=lo+86400000;t=lo+np.arange(1440,dtype=np.int64)*60000;ix=np.arange(len(t))%len(x);xx=torch.from_numpy(np.ascontiguousarray(x[ix]));hh=torch.from_numpy(np.ascontiguousarray(h[ix]));model=state['models'];p={};weights={};banks={}
   with torch.no_grad():
    z=torch.cat([expert_from(n)(xx) for n in ('E1','E2','E3','E4')],dim=1);P0=torch.sigmoid(z).numpy();p['Ff']=np.sum(P0*.25,axis=1);p['Sf']=torch.sigmoid(expert_from('S')(xx)).reshape(-1).numpy();p['U']=np.full(len(t),.7)
    for name in TASKS:
     logits,g=model[name](xx,hh)
     if name=='Sj':p[name]=torch.sigmoid(logits).reshape(-1).numpy()
     else:
      q=torch.sigmoid(logits);w=torch.softmax(g,dim=1);p[name]=(w*q).sum(dim=1).numpy();weights[name]=w.numpy()
      if name in ('Fj','Aj','Nj'):banks[name]=q.numpy()
   # Neutralize the remainder of the synthetic day so all paths finish flat.
   P0[30:]=.5
   for q in banks.values():q[30:]=.5
   for q in p.values():q[30:]=.5
   group=(P0>.5).sum(axis=1).astype(np.int8);grid=np.full(864000,100.);grid[775:]=101.;b=np.full(len(t),.4)
   return dict(pilot=False,lo=lo,hi=hi,guard_end=hi,t=t,b=b,p=p[arm],groups=group,grid=grid,cutoff=.15,decimal_direction=lambda a,b:0),P0,p,weights,banks
  def expert_from(name):
   net=expert(1,42,name);net.load_state_dict(states[name]);net.eval();return net
  def fake_pilot(dh):
   if dh!='fixture-design':raise ValueError('fixture design')
   kw,*_=stream_spec(1,42,'U');kw['pilot']=True;kw['guard_end']=1704067200000;key=(1,42,'U');first=run_account(root/'pilot/ref',key,'fixture-pilot',**kw)
   try:run_account(root/'pilot/restart',key,'fixture-pilot',interrupt_after_trace=True,**kw)
   except InterruptedError:pass
   else:raise ValueError('fixture replay interruption not observed')
   second=run_account(root/'pilot/restart',key,'fixture-pilot',**kw)
   for k in ('trades','events','daily_returns','equity','turnover'):
    if first[0][k]!=second[0][k]:raise ValueError('fixture replay recovery mismatch')
   for k in first[1]:
    if not np.array_equal(first[1][k],second[1][k]):raise ValueError('fixture replay trace mismatch')
   state['pilot']='pass';(run/'review/pilot_check.json').write_text('{"status":"pass","fixture_only":true}\n')
  def fake_production(ch):
   if ch!='fixture-config' or state.get('pilot')!='pass':raise ValueError('fixture production dependency')
   source={};banks={}
   for fold in FOLDS:
    for seed in SEEDS:
     for arm in ARMS:
      kw,P0,prob,weights,adaptive=stream_spec(fold,seed,arm);dest=fitroot/f'accounts/fold{fold}_seed{seed}/{arm}';result=run_account(dest,(fold,seed,arm),'fixture-production',**kw)
      if result[2]['status']!='pass' or not len(result[0]['trades']):raise ValueError('fixture replay verification')
      source[(fold,seed,arm)]=result[:2];banks[(fold,seed)]=(P0,prob,weights,adaptive)
   if len(source)!=81:raise ValueError('fixture replay count')
   state['accounts']=source;state['banks']=banks;(run/'review/production_complete.json').write_text(json.dumps({'status':'pass','config_sha256':cfg_hash,'accounts':81}))
  def fake_evaluation():
   if len(state.get('accounts',{}))!=81:raise ValueError('fixture accounts missing')
   folds=[];features=[];labels=[];streams={};p3hash={}
   for year in (2023,2024,2025):
    iso=lambda n:f'{n}-01-01T00:00:00Z';folds.append({'A':[iso(year-2),iso(year-1)],'B':[iso(year-1),iso(year)],'C':[iso(year-1),iso(year)],'E':[iso(year),iso(year+1)]})
   (p1/'split_manifest.json').write_text(json.dumps({'folds':folds}))
   for fold,split in enumerate(folds,1):
    parts=make_parts(split);af,_=parts['A_fit'];bf,_=parts['B_fit'];bv,_=parts['B_validation'];lo,hi=parts['E'];et=lo+np.arange(1440,dtype=np.int64)*60000;features.extend([af+60000,af+120000,af+180000,bf+60000,bv+60000,*et]);labels.extend([bf+60000,bv+60000]);q=p1/f'runs/phase1/fold{fold}_seed42/transforms.json';q.parent.mkdir(parents=True,exist_ok=True);q.write_text(json.dumps({'mean':[0,0,0],'std':[1,1,1]}))
    for seed in SEEDS:
     P0,prob,weights,adaptive=state['banks'][(fold,seed)];ts=np.array([bf+60000,bv+60000,*et],dtype=np.int64);index=np.arange(len(ts))%len(x);hh=h[index];arrays={'timestamp':ts,'h':hh,'P0':np.vstack((P0[:2],P0))}
     for arm in ('Fj','Aj','Nj'):arrays['P_'+arm]=np.vstack((adaptive[arm][:2],adaptive[arm]))
     for arm in ('Af','Nf','Aj','Nj'):arrays['weight_'+arm]=np.vstack((weights[arm][:2],weights[arm]))
     np.savez(run/f'data/fold{fold}_seed{seed}_inference.npz',**arrays);q=run/f'data/fold{fold}_seed{seed}_inference.npz';q.with_name(q.stem+'_COMMIT.json').write_text(json.dumps({'sha256':engine.sha(q)}))
     E={'timestamp':et,'B':np.full(len(et),.4),'h':hh[2:],'P0':P0,'group':state['accounts'][(fold,seed,'U')][1]['group']}
     for arm in ('Fj','Aj','Nj'):E['P_'+arm]=adaptive[arm]
     for arm in ('Af','Nf','Aj','Nj'):E['weight_'+arm]=weights[arm]
     for arm in ARMS:
      E['p_'+arm]=state['accounts'][(fold,seed,arm)][1]['direction'];(run/f'calibration/fold{fold}_seed{seed}_{arm}.json').write_text(json.dumps({'calibration':{'slope':1.}}))
     ef=run/f'data/fold{fold}_seed{seed}_E.npz';np.savez(ef,**E);eh=engine.sha(ef);ef.with_name(ef.stem+'_COMMIT.json').write_text(json.dumps({'sha256':eh}));streams[(fold,seed)]={'lo':lo,'hi':hi,'guard_end':hi,'timestamp':et,'B':E['B'],'group':E['group'],'probabilities':{a:E['p_'+a] for a in ARMS},'cutoff':.15,'stream_sha256':eh}
     for arm in TASKS:
      dest=run/f'fits/fold{fold}_seed{seed}/{arm}';dest.mkdir(parents=True,exist_ok=True);m=state['models'][arm];np.savez(dest/'selected.npz',**{k:v.detach().numpy() for k,v in m.state_dict().items()});meta={'fold':fold,'seed':seed,'arm':arm,'selected_sha256':engine.sha(dest/'selected.npz'),'fit_hits':30,'validation_hits':8,**state['results'][arm]};(dest/'COMMIT.json').write_text(json.dumps(meta))
      if arm in ('Af','Nf'):
       old=p3/f'allocators/fold{fold}_seed{seed}/{arm[0]}/COMMIT.json';old.parent.mkdir(parents=True,exist_ok=True);old.write_text(json.dumps({'history':state['results'][arm]['history'][1:]}));p3hash[old.relative_to(p3).as_posix()]=engine.sha(old)
     for name in ('E1','E2','E3','E4','S'):
      q=p3/f'models/fold{fold}_seed{seed}/{name}/selected.npz';q.parent.mkdir(parents=True,exist_ok=True);np.savez(q,**{k:v.detach().numpy() for k,v in states[name].items()});p3hash[q.relative_to(p3).as_posix()]=engine.sha(q)
    q=p3/f'models/fold{fold}_scaler.json';q.parent.mkdir(parents=True,exist_ok=True);q.write_text('{}\n');p3hash[q.relative_to(p3).as_posix()]=engine.sha(q)
   (p3/'CONFIG_FROZEN.json').write_text(json.dumps({'artifact_sha256':p3hash}));ft=np.array(sorted(set(features)),dtype=np.int64);lt=np.array(sorted(set(labels)),dtype=np.int64);np.savez(p2/'data/development_features.npz',timestamp=ft,log_v=np.linspace(-1,1,len(ft)),T=np.zeros(len(ft)),Z=np.zeros(len(ft)));np.savez(p2/'data/training_labels.npz',timestamp=lt,label_observed=np.ones(len(lt),bool),outcome=np.ones(len(lt),np.int8))
   for old,arms in ((p2,('T','M')),(p3,('F','A','N','S','U'))):
    q=old/'review/linked_metrics.csv';pd.DataFrame([{'seed':s,'cell':'fixture','arm':a,'gross_return':0.,'sharpe':np.nan,'max_drawdown_fine':0.,'max_drawdown_daily':0.,'turnover':0} for s in SEEDS for a in arms]).to_csv(q,index=False);(old/'review/EVALUATION_COMMIT.json').write_text(json.dumps({'status':'pass','sha256':{'linked_metrics.csv':engine.sha(q)}}))
   def load(f,s,arm,**kw):
    v=dict(streams[(f,s)]);v['direction']=v.pop('probabilities')[arm];return v
   def reader(dest,key,fingerprint,*,pilot,lo,hi,guard_end,t,b,p,groups,grid,cutoff,decimal_direction):
    f,s,arm=key;original,tr=state['accounts'][key];r=copy.deepcopy(original);tr={k:v.copy() for k,v in tr.items()};days=np.arange(lo//86400000,hi//86400000,dtype=np.int64);r['start']=lo;r['end']=hi;r['guard_end']=guard_end
    previous=r['daily_returns'][-1]['quote_end_valid']
    for day in days[1:]:r['daily_returns'].append({'day':int(day),'return':0.,'quote_start_valid':previous,'quote_end_valid':True});previous=True
    if not np.array_equal(tr['timestamp'],t) or not np.array_equal(tr['direction'],p) or not np.array_equal(tr['group'],groups):raise ValueError('fixture reader input mismatch')
    return r,tr,{'status':'pass'}
   def fake_sha(path):
    q=Path(path)
    if q==p2/'data/development_features.npz':return 'a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff'
    if q==p2/'data/training_labels.npz':return '4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9'
    return engine.sha(q)
   replacements={'P':run,'P1':p1,'P2':p2,'P3A':p3,'load_stream':load,'resolver':lambda:None,'year_grid':lambda lo,hi:None,'identity':lambda *args:'fixture','read_phase3b':reader,'labels_for_purged':lambda t,lo,hi:(np.ones(len(t),bool),np.ones(len(t),bool),np.ones(len(t),np.int8)),'start_states':lambda f,s:(states,{}),'check_reference':lambda f,s,a,r,tr,root,oldarm:{'fold':f,'seed':s,'arm':a,'reference_arm':oldarm,'status':'pass','fixture_only':True},'sha':fake_sha}
   with patch.multiple(ev,**replacements):state['evaluation']=ev.evaluate()
  def fake_report():
   with patch.multiple(report,P=run,OUT=run/'review',FIG=run/'review/figures'):return report.write()
  def fake_archive():
   oldsha=package.sha
   def fsha(q):return 'c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8' if Path(q)==p3/'CONFIG_FROZEN.json' else oldsha(q)
   with patch.multiple(package,P=run,P3A=p3,OUT=run/'review',sha=fsha):return package.package()
  def fake_publish(stage):
   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'};r=subprocess.run([sys.executable,'-B','-m','unittest','-v','test_publish.PublicationTest.test_success_and_repeat','test_publish.PublicationTest.test_rejected_push_then_retry'],cwd=checkout,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120,env=env)
   if r.returncode:raise ValueError('local publication fixture failed: '+r.stdout[-2000:])
   return {'status':'published','fixture_only':True,'stage':stage}
  stages={'design':lambda:'fixture-design','fit':fake_fit,'pilot':fake_pilot,'publish':fake_publish,'config':lambda:'fixture-config','production':fake_production,'verify_config':lambda ch:None if ch=='fixture-config' and len(state.get('accounts',{}))==81 else (_ for _ in ()).throw(ValueError('fixture config')),'evaluate':fake_evaluation,'report':fake_report,'archive':fake_archive}
  archive,pub=driver.graph(stages,[(1,42)])
  if pub.get('status')!='published' or archive.get('offline_recomputation')!='pass' or state['evaluation']['paired_rows']!=39:raise ValueError('fixture downstream completion')
  result={'status':'pass','scope':'complete_same_driver_end_to_end','fixture_only':True,'production_markers_created':False,'synthetic_accounts':81,'synthetic_optimizer_tasks':6,'archive_sha256':archive['sha256'],'archive_crc':archive['crc'],'limitations':['one synthetic starting bank','synthetic account days padded for annual evaluation','historical and account readers injected in evaluation'],'code_sha256':{q.name:engine.sha(q) for q in sorted(code.glob('*.py'))},'publisher_fixture_sha256':{q.name:engine.sha(q) for q in sorted(checkout.glob('*.py'))},'launcher_sha256':engine.sha(launcher)}
  target=actual/'review/integration_fixture.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(result,indent=2)+'\n');os.replace(tmp,target);print('PHASE3B_INTEGRATION_FIXTURE_PASS',flush=True);return result
