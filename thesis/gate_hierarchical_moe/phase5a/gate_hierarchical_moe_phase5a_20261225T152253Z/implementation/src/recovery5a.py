"""Disposable real-input EM, filter, gate and pilot interruption tests."""
import json,shutil,uuid
from pathlib import Path
import numpy as np
import gate_bridge5a,gatefit5a,hmmfilter5a,hmmfit5a,pilot5a,replay_bridge5a,receipt5a
from keys5a import Key

def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing recovery input')
 return json.loads(p.read_text())
def npz(p):
 with np.load(p,allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}

class Recovery:
 def __init__(self,root,guard,core,library,pilot):self.root=Path(root).resolve(strict=True);self.guard=guard;self.core=core;self.library=Path(library).resolve(strict=True);self.pilot=pilot
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('recovery guard lost')
 def validate(self,step,payload,root):
  self._guard();v=read(root/'pilot/INTEGRATED_VERIFIED.json');design=self.core.design()
  if v.get('status')!='pass' or v.get('design_sha256')!=design or v.get('canonical_accounts')!=4 or v.get('model_replay_sha256')!=hmmfit5a.sha(root/'pilot/MODEL_REPLAY.json') or set(v.get('recovery',{}))!={'em','filter','gate','replay'}:raise ValueError('pilot recovery inventory')
  for item in v['recovery'].values():
   if item.get('status')!='pass' or not item.get('artifacts'):raise ValueError('missing recovery evidence')
   for rel,want in item['artifacts'].items():
    p=root/rel
    if p.resolve()!=p or root not in p.parents or hmmfit5a.sha(p)!=want:raise ValueError('recovery evidence changed '+rel)
 def run(self,step,prior):
  self._guard();design=self.core.design();target=self.root/'pilot/INTEGRATED_VERIFIED.json'
  if not target.exists():
   scratch=self.root/'pilot/recovery'/uuid.uuid4().hex;scratch.mkdir(mode=0o700,parents=True);(scratch/'DESIGN_FROZEN.json').write_bytes((self.root/'DESIGN_FROZEN.json').read_bytes())
   if hmmfit5a.sha(scratch/'DESIGN_FROZEN.json')!=design:raise ValueError('recovery design copy')
   with np.load(self.root/'data/hmm_emissions.npz',allow_pickle=False) as z:t=z['timestamp'];raw=z['raw']
   mask=t<1704067200000;t=t[mask];raw=raw[mask];scaler=hmmfit5a.fit_scaler(t,raw,1);fit_t=t[scaler['mask']];fit_z=np.ascontiguousarray((raw[scaler['mask']]-scaler['mean'])/scaler['std']);all_z=np.ascontiguousarray((raw-scaler['mean'])/scaler['std'])
   selected=read(self.root/'hmm/fold1/SELECTED.json');r=selected['selected_start'];ref=selected['attempts'][r]
   class Interrupted(Exception):pass
   def stop_em(ev):
    if ev['iteration']==2:raise Interrupted()
   try:hmmfit5a.fit_start(scratch,1,r,fit_t,fit_z,self.library,design,self.guard,stop_em)
   except Interrupted:pass
   else:raise ValueError('EM interruption not triggered')
   recovered,theta=hmmfit5a.fit_start(scratch,1,r,fit_t,fit_z,self.library,design,self.guard)
   if any(recovered[n]!=ref[n] for n in ('status','final_objective','iterations','history','input_sha256')):raise ValueError('EM recovery differs from selected production attempt')
   source=self.root/'hmm/fold1'/f'start{r}'/f"iteration_{ref['iterations']:03d}.npz";actual=scratch/'hmm/fold1'/f'start{r}'/f"iteration_{ref['iterations']:03d}.npz"
   with np.load(source,allow_pickle=False) as a,np.load(actual,allow_pickle=False) as b:
    if set(a.files)!=set(b.files) or any(not np.array_equal(a[n],b[n]) for n in a.files):raise ValueError('EM recovered parameters differ')
   checkpoint=scratch/'hmm/fold1'/f'start{r}'/'iteration_001.npz';original_checkpoint=checkpoint.read_bytes();bad=scratch/'corrupt_em.npz';bad.write_bytes(original_checkpoint+b'corrupt');checkpoint.write_bytes(bad.read_bytes())
   try:hmmfit5a.fit_start(scratch,1,r,fit_t,fit_z,self.library,design,self.guard)
   except ValueError:pass
   else:raise ValueError('corrupt committed EM checkpoint accepted')
   params=npz(self.root/'hmm/fold1/selected.npz');canonical=tuple(params[n] for n in ('pi','P','mu','var'));modelsha=hmmfit5a.sha(self.root/'hmm/fold1/SELECTED.json')
   def stop_filter(ev):
    if ev['chunk']==0:raise Interrupted()
   try:hmmfilter5a.chunks(scratch,1,t,all_z,canonical,self.library,design,modelsha,self.guard,event=stop_filter)
   except Interrupted:pass
   else:raise ValueError('filter interruption not triggered')
   filt=hmmfilter5a.chunks(scratch,1,t,all_z,canonical,self.library,design,modelsha,self.guard);blocks=[];scores=[];resets=[]
   for rel in filt['paths']:
    v=npz(scratch/rel);blocks.append(v['q']);scores.append(v['scores']);resets.append(v['reset'])
   original=npz(self.root/'hmm/fold1/filtered.npz')
   if not np.array_equal(t,original['timestamp']) or not np.array_equal(np.concatenate(blocks),original['q']) or not np.array_equal(np.concatenate(scores),original['scores']) or not np.array_equal(np.concatenate(resets),original['reset']):raise ValueError('recovered filter differs')
   k=Key(1,42,43,'X1H','N');pk,tr,E,bundle,bindings,upstream=self.core.load(k);gate_root=scratch/'gate';gate_root.mkdir();(gate_root/'DESIGN_FROZEN.json').write_bytes((self.root/'DESIGN_FROZEN.json').read_bytes())
   def stop_gate(ev):
    if ev['epoch']==2:raise Interrupted()
   try:gatefit5a.fit(gate_root,k,tr,design,upstream,self.guard,stop_gate)
   except Interrupted:pass
   else:raise ValueError('gate interruption not triggered')
   gate=gatefit5a.fit(gate_root,k,tr,design,upstream,self.guard);original_gate=read(self.root/'models'/k.name/'COMMIT.json')
   if any(gate[n]!=original_gate[n] for n in ('history','best_epoch','best_loss','final_epoch')):raise ValueError('gate recovery history differs')
   a=npz(gate_root/'models'/k.name/'selected.npz');b=npz(self.root/'models'/k.name/'selected.npz')
   if set(a)!=set(b) or any(not np.array_equal(a[n],b[n]) for n in a):raise ValueError('gate recovery weights differ')
   net=gate_bridge5a.restore_gate(k,a);pred=gate_bridge5a.predict_e(k,net,E.H,E.P,E.b);stored=npz(self.root/'forecasts'/k.name/'forecast.npz')
   for n in ('B','weights','p','joint'):
    if not np.array_equal(pred[n],stored[n]):raise ValueError('gate recovery prediction mismatch '+n)
   c=tr['C'];cal=gate_bridge5a.calibrate_c(k,net,c.H,c.P,c.y,self.core.parent.calibrate)
   if cal['calibration']!=read(self.root/'forecasts'/k.name/'calibration.json') or not np.array_equal(cal['p'],stored['C_p']):raise ValueError('gate recovery calibration differs')
   pilot=read(self.root/'pilot/MODEL_REPLAY.json');days=pilot['days'];grid,ident,hashes,exact,replay=self.core.parent.market(1);bounded=grid[:days*replay_bridge5a.DAY//100];E,pred,parent,bind=self.pilot.inputs(k);output=replay_bridge5a.replay(k,E.t,E.b,pred['p'],bounded,exact,replay,pilot_days=days)
   original_pilot=npz(self.root/'pilot/accounts'/k.name/'account.npz');replay_bridge5a.compare_recovery(output,original_pilot)
   def stop_account():raise Interrupted()
   try:pilot5a.Pilot.store(scratch,k,output,bind,days,stop_account)
   except Interrupted:pass
   else:raise ValueError('pilot replay interruption not triggered')
   folder=scratch/'pilot/accounts'/k.name
   if (folder/'COMMIT.json').exists():raise ValueError('interrupted account was committed')
   again=replay_bridge5a.replay(k,E.t,E.b,pred['p'],bounded,exact,replay,pilot_days=days);replay_bridge5a.compare_recovery(output,again);pilot5a.Pilot.store(scratch,k,again,bind,days);replay_bridge5a.compare_recovery(npz(folder/'account.npz'),original_pilot)
   remnants=list(folder.glob('account.npz.interrupted.*'))
   if len(remnants)!=1:raise ValueError('pilot interrupted output not preserved')
   artifact_groups={'em':[actual,bad],'filter':[scratch/filt['paths'][0],scratch/filt['paths'][-1]],'gate':[gate_root/'models'/k.name/'COMMIT.json',gate_root/'models'/k.name/'selected.npz'],'replay':[remnants[0],folder/'account.npz',folder/'COMMIT.json']};recovery={}
   for name,paths in artifact_groups.items():recovery[name]={'status':'pass','artifacts':{str(p.relative_to(self.root)):hmmfit5a.sha(p) for p in paths}}
   value={'status':'pass','design_sha256':design,'canonical_accounts':4,'model_replay_sha256':hmmfit5a.sha(self.root/'pilot/MODEL_REPLAY.json'),'recovery':recovery};hmmfit5a._write_once(target,(json.dumps(value,sort_keys=True)+'\n').encode())
  receipt5a.commit(self.root,step,prior,artifacts=['pilot/INTEGRATED_VERIFIED.json','pilot/MODEL_REPLAY.json'],metadata={'design_sha256':design},scientific_check=self.validate)
