"""Real fold-one pilot and isolated fit/replay recovery checks."""
import json,time
from pathlib import Path
import numpy as np,torch
from phase3b_registry import ARMS
from phase3b_training import P,start_states,samples,frozen_design
from phase3b_joint import fit,digest
from phase3b_run_paths import DAY,atomic,status,resolver,year_grid,load_stream,run_one,same,control_prefix

def equal(a,b):
 if isinstance(a,torch.Tensor):
  if not isinstance(b,torch.Tensor) or not torch.equal(a,b):raise ValueError('recovery tensor mismatch')
 elif isinstance(a,np.ndarray):
  if not isinstance(b,np.ndarray) or not np.array_equal(a,b):raise ValueError('recovery array mismatch')
 elif isinstance(a,dict):
  if set(a)!=set(b):raise ValueError('recovery dictionary keys')
  for k in a:equal(a[k],b[k])
 elif isinstance(a,(tuple,list)):
  if len(a)!=len(b):raise ValueError('recovery sequence length')
  for x,y in zip(a,b):equal(x,y)
 elif a!=b:raise ValueError('recovery value mismatch')
def checkpoint(path,epoch):
 q=path/f'epoch_{epoch:03d}.pt'
 if not q.is_file():raise ValueError('missing recovery checkpoint')
 return torch.load(q,map_location='cpu',weights_only=False)

def recovery():
 _,dh=frozen_design();states,_=start_states(1,42);blocks,_,_=samples(1,42);tr=tuple(x[:2048] for x in blocks[0][:3]);va=tuple(x[:1024] for x in blocks[1][:3]);root=P/'pilot/fit_recovery';receipt=root/'receipt.json'
 if receipt.exists():
  d=json.loads(receipt.read_text())
  if d.get('status')!='pass' or d.get('design_sha256')!=dh:raise ValueError('recovery receipt mismatch')
  for name,h in d['checkpoint_hashes'].items():
   if digest(P/name)!=h:raise ValueError('recovery checkpoint changed')
  return d
 records={};hashes={}
 for arm in ('Nf','Nj'):
  kwargs=dict(fingerprint=dh+'|isolated-real-recovery|'+arm,checkpoint_dir=root/arm/'continuous',max_epochs=3,patience=20,min_improvement=10.,batch_size=512)
  net1,r1=fit(1,42,arm,states,tr,va,**kwargs)
  for stop in (0,1):
   path=root/arm/f'resumed_{stop}';args={**kwargs,'checkpoint_dir':path}
   if not (path/'HEAD.json').exists():
    try:fit(1,42,arm,states,tr,va,interrupt_after=stop,**args)
    except InterruptedError:pass
    else:raise ValueError('controlled fit interruption not observed')
   net2,r2=fit(1,42,arm,states,tr,va,**args);equal(r1,r2);equal(net1.state_dict(),net2.state_dict())
   for epoch in range(4):
    a=checkpoint(root/arm/'continuous',epoch);b=checkpoint(path,epoch)
    for key in ('model','optimizer','best_state','best_loss','best_epoch','stale','updates','history','order_sha256'):equal(a[key],b[key])
   with torch.no_grad():equal(net1.probability(torch.from_numpy(np.ascontiguousarray(va[0])),torch.from_numpy(np.ascontiguousarray(va[1]))),net2.probability(torch.from_numpy(np.ascontiguousarray(va[0])),torch.from_numpy(np.ascontiguousarray(va[1]))))
  if r1['best_epoch']!=0:raise ValueError('controlled epoch-zero selection mismatch')
  for path in (root/arm/'continuous',root/arm/'resumed_0',root/arm/'resumed_1'):
   for f in (path/'HEAD.json',path/'epoch_003.pt'):hashes[f.relative_to(P).as_posix()]=digest(f)
  records[arm]={'train_rows':len(tr[2]),'validation_rows':len(va[2]),'best_epoch':0,'controlled_min_improvement':10.0,'purpose':'isolated recovery test only','tensors_optimizer_history_order_predictions_equal':True}
 out={'status':'pass','design_sha256':dh,'models':records,'checkpoint_hashes':hashes};atomic(receipt,out);return out

def pilot(design_hash):
 _,dh=frozen_design()
 if dh!=design_hash:raise ValueError('pilot design mismatch')
 began=time.monotonic();rec=recovery();sample=load_stream(1,42,'U');lo=sample['lo'];guard=sample['guard_end'];exact=resolver();day=7
 while lo+day*DAY<guard:
  hi=lo+day*DAY;grid=year_grid(lo,hi);records={};status('pilot',days=day,completed=0,expected=9)
  for arm in ARMS:
   stream=load_stream(1,42,arm,hi=hi)
   try:r=run_one(P/f'pilot/day{day}/{arm}',(1,42,arm),dh,stream,grid,exact,pilot=True)
   except RuntimeError as e:
    if 'unresolved' not in str(e):raise
    break
   records[arm]=r;status('pilot',days=day,completed=len(records),expected=9,arm=arm)
  if len(records)==len(ARMS):break
  day+=1
 else:raise ValueError('no common flat pilot boundary')
 controls={a:control_prefix(records[a],hi,a) for a in ('Ff','Sf','U')}
 for arm in ('Af','Nf','Fj','Aj','Nj','Sj'):
  meta=json.loads((P/f'fits/fold1_seed42/{arm}/COMMIT.json').read_text())
  if meta['best_epoch']==0:
   ref='Sf' if arm=='Sj' else 'Ff';a=records[arm][1];b=records[ref][1]
   for k in ('timestamp','B','direction','group','position','pending','order','equity'):
    if not np.array_equal(a[k],b[k]):raise ValueError('epoch-zero control mismatch: '+arm+' '+k)
 chosen=next((a for a in ARMS if len(records[a][0]['trades'])>0),None)
 if chosen is None:raise ValueError('real pilot needs a filled path')
 stream=load_stream(1,42,chosen,hi=hi);dest=P/f'pilot/restart_day{day}/{chosen}'
 if not (dest/'COMMIT.json').exists():
  try:run_one(dest,(1,42,chosen),dh,stream,grid,exact,pilot=True,interrupt=True)
  except InterruptedError:pass
  else:raise ValueError('replay interruption not observed')
 resumed=run_one(dest,(1,42,chosen),dh,stream,grid,exact,pilot=True);same(records[chosen],resumed)
 left,right=records['Nj'][1],records['Aj'][1]
 if not np.array_equal(left['timestamp'],right['timestamp']):raise ValueError('pilot clock mismatch')
 ix=np.flatnonzero((left['order']!=right['order'])|(left['position']!=right['position']));example=None
 if len(ix):
  i=int(ix[0]);example={'timestamp':int(left['timestamp'][i]),'cutoff':stream['cutoff']}
  for name,tr in (('Nj',left),('Aj',right)):
   v={k:tr[k][i].item() for k in ('B','direction','scheduled','flat_opportunity','position','pending','order')};v['direction_signal']='long' if v['direction']>=.55 else 'short' if v['direction']<=.45 else 'abstain';example[name]=v
  if example['Nj']['direction_signal']!=example['Aj']['direction_signal']:example['cause']='different raw directional threshold signal'
  elif any(example['Nj'][k]!=example['Aj'][k] for k in ('flat_opportunity','position','pending')):example['cause']='different account availability or position'
  else:raise ValueError('unexplained pilot decision divergence')
 out={'status':'pass','design_sha256':dh,'fold':1,'seed':42,'start_ms':lo,'end_ms':hi,'guard_end_ms':guard,'days':day,'arms':{a:{'accounting':records[a][2]['status'],'fills':len(records[a][0]['trades'])} for a in ARMS},'fixed_controls':controls,'fit_recovery':rec,'replay_restart_arm':chosen,'first_Nj_Aj_action_divergence':example,'elapsed_seconds':time.monotonic()-began};atomic(P/'review/pilot_check.json',out);atomic(P/'review/pilot_public_summary.json',{'status':'pass','fold':1,'seed':42,'days':day,'arms':out['arms'],'fixed_control_checks':{k:v['status'] for k,v in controls.items()},'fit_recovery':'pass','replay_recovery':'pass','has_action_divergence':example is not None});status('pilot_complete',days=day,arms=len(records));return out
