"""Reconstruct all 54 Phase 5A inherited X1 E forecasts exactly."""
import json,os,sys,tempfile
import numpy as np
from preflight5a import sha

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('parity needs protected worker')
 base=root.parent;p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z';p4a=base/'gate_hierarchical_moe_phase4a_20261224T143203Z';src=p4b/'phase4b_runner/src'
 receipt=root/'receipts/control_sources.json'
 if not receipt.is_file():raise ValueError('inherited source map required')
 mapping=json.loads(receipt.read_text());records={r['key']:r for r in mapping['mapped']}
 if len(records)!=54:raise ValueError('invalid inherited source map')
 sys.path.insert(0,str(src))
 try:
  import context4b,gate_bridge
  from cross_keys import Key
  parent=context4b.Parent(root,ctx.guard);done=[];target=root/'receipts/inherited_forecasts';target.mkdir(parents=True,mode=0o700,exist_ok=True)
  for fold in (1,2,3):
   for e in (42,43,44):
    E=parent.evaluation(Key(fold,e,e,'X1','A'))
    for g in (42,43,44):
     for arm in ('A','N'):
      if ctx.guard() is not True:raise RuntimeError('lost resource guard')
      key=Key(fold,e,g,'X1',arm);name=key.name;r=records[name]
      if e==g:
       model=p4a/'models'/key.upstream/'X1'/arm;fpath=p4a/'forecasts'/key.upstream/'E.npz';expectedw='w_X1_'+arm;expectedp='p_X1_'+arm;expectedb='B'
      else:
       model=p4b/'models'/name;fpath=p4b/'forecasts'/name/'forecast.npz';expectedw='weights';expectedp='p';expectedb='B'
       forecast_commit=json.loads((fpath.parent/'COMMIT.json').read_text())
       if sha(fpath.parent/'COMMIT.json')!=r['forecast_commit_sha256'] or sha(fpath)!=forecast_commit['forecast_sha256']:raise ValueError('forecast bytes changed '+name)
      commit=model/'COMMIT.json'
      if sha(commit)!=r['model_commit_sha256']:raise ValueError('model commitment changed '+name)
      data=json.loads(commit.read_text())
      if sha(model/'selected.npz')!=data['selected_sha256']:raise ValueError('model parameters changed '+name)
      with np.load(model/'selected.npz',allow_pickle=False) as z:weights={n:z[n].copy() for n in z.files}
      net=gate_bridge.restore_gate(key,weights);actual=gate_bridge.predict_e(key,net,E.H,E.P,E.b)
      with np.load(fpath,allow_pickle=False) as z:
       for field,computed in (('timestamp',E.t),(expectedb,actual['B']),(expectedw,actual['weights']),(expectedp,actual['p'])):
        expected=z[field]
        if expected.shape!=computed.shape or expected.dtype!=computed.dtype or not np.array_equal(expected,computed):
         if expected.shape!=computed.shape:raise ValueError('shape mismatch '+name+' '+field)
         bad=np.flatnonzero(expected!=computed);row=int(bad[0]//4) if computed.ndim==2 else int(bad[0]);raise ValueError('forecast mismatch '+name+' '+field+' timestamp '+str(int(E.t[row])))
      record={'status':'pass_exact_forecast','key':name,'source':r['source'],'model_commit_sha256':r['model_commit_sha256'],'forecast_commit_sha256':r['forecast_commit_sha256'],'rows':len(E.t)}
      path=target/(name+'.json');data=(json.dumps(record,sort_keys=True)+'\n').encode()
      if path.exists():
       if path.read_bytes()!=data:raise ValueError('existing parity receipt differs '+name)
      else:
       fd,tmp=tempfile.mkstemp(dir=target,prefix='.pending-')
       try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.link(tmp,path)
       finally:os.unlink(tmp)
      done.append(name);print(json.dumps({'stage':'inherited_forecast_parity','verified':len(done),'total':54,'key':name}),flush=True)
  if len(done)!=54 or set(done)!=set(records):raise ValueError('forecast inventory incomplete')
 finally:sys.path.remove(str(src))
