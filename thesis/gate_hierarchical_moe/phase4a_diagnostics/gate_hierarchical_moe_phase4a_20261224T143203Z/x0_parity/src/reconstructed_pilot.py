"""Independent seven-day original-model reconstruction and exact policy replay."""
import importlib.util,json,os,sys,time
from pathlib import Path
import numpy as np
import torch
ROOT=Path(__file__).resolve().parents[2];EX=ROOT.parent;sys.path.insert(0,str(ROOT/'phase4a_runner/src'))
from feature_stage4a import sha
from training4a import expert,gate
from replay_stage4a import prior_control,cutoff
from replay4a import account
from grid4a import Grid
from decimal4a import DecimalMidpoint

def require(ok,msg):
 if not ok:raise ValueError(msg)

def main():
 require(os.environ.get('PHASE4A_GUARD_PID'),'guard required');torch.set_num_threads(1);torch.use_deterministic_algorithms(True);utility=(Path.home()/'Downloads/phase4a_x0_parity.py');require(sha(utility)=='ce6714e7d20fb4374682dad64682e5107a92da34b3c5f6146136005f26121616','utility hash');spec=importlib.util.spec_from_file_location('external_phase4a_diagnostic',utility);diag=importlib.util.module_from_spec(spec);spec.loader.exec_module(diag)
 a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';cfg=a/'CONFIG_FROZEN.json';require(sha(cfg)=='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8','reference config');hashes=json.loads(cfg.read_text())['artifact_sha256']
 def checked(rel):
  p=a/rel;require(sha(p)==hashes[rel],'reference hash '+rel);return p
 source=EX/'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz'
 with np.load(source,allow_pickle=False) as z:t=z['timestamp'];require(int(t[-1])<diag.STOP_MS,'reserved features')
 require(sha(source)=='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff','feature source')
 nets={}
 for name in ('E1','E2','E3','E4','A','N'):
  path=checked(('allocators' if name in ('A','N') else 'models')+f'/fold1_seed42/{name}/selected.npz');model=gate(1,42,name,'X0') if name in ('A','N') else expert(1,42,name,'X0')
  with np.load(path,allow_pickle=False) as z:model.load_state_dict({k:torch.from_numpy(z[k].copy()) for k in z.files},strict=True)
  model.eval();nets[name]=model
 bank=checked('data/fold1_seed42_bank.npz');routed=checked('data/fold1_seed42_routed.npz');epath=checked('data/fold1_seed42_E.npz');scaler=checked('models/fold1_scaler.json')
 with np.load(bank,allow_pickle=False) as b,np.load(routed,allow_pickle=False) as r,np.load(epath,allow_pickle=False) as e,np.load(source,allow_pickle=False) as f:
  t=b['timestamp'];require(int(t[-1])<diag.STOP_MS,'reserved bank');ix=diag.positions(f['timestamp'],t);h=b['h'];X=np.column_stack((f['T'][ix],f['Z'][ix],f['J'][ix],f['R'][ix],h));s=json.loads(scaler.read_text());X=(X-np.array(s['mean']))/np.array(s['scale']);X[:,np.array(s['constant'],dtype=bool)]=0
  calls=diag.torch_calls([nets[k] for k in ('E1','E2','E3','E4')],{k:nets[k] for k in ('A','N')});full=diag.full_clock(t,X,h,*calls);check=diag.check_reconstruction(full,b,r,e);require(all(x['exact'] for x in check.values()),'full-clock reference reconstruction');et=e['timestamp'];values=diag.take(full,et);breakout=e['B'];lo=1672531200000;guard_end=1704067200000;native=cutoff(1,42);reader=Grid();decimal=DecimalMidpoint();start=time.monotonic()
  for days in range(7,15):
   end=lo+days*86400000;idx=np.flatnonzero(et<end);times=et[idx];p=breakout[idx];group=np.sum(values['P'][idx]>.5,axis=1).astype('i1');grid=reader.read(lo,end);results={}
   for arm in ('F','A','N'):
    for screen in ('native','p20'):
     try:out=account(times,p,values['p_'+arm][idx],np.ones(len(times),bool),native,screen,lo,end,grid,decimal.direction,arm,guard_end=guard_end,group=group,control=prior_control(1,42,arm,screen))
     except RuntimeError as err:
      if str(err)=='unresolved_position_or_order':break
      raise
     results[arm+'|'+screen]={'orders':int(out['orders'].sum()),'trades':len(out['trades']),'terminal':float(out['terminal']),'daily_rows':len(out['daily'])}
    if len(results)!=(('F','A','N').index(arm)+1)*2:break
   if len(results)==6:
    payload={'status':'pass_diagnostic_only','fold':1,'seed':42,'days':days,'scope':'full-clock reconstructed Phase 3A predictions; exact unchanged reference control; not amended pilot','reference_checks':len(check),'accounts':results,'seconds':round(time.monotonic()-start,3)};target=ROOT/'diagnostics/x0_parity/reconstructed_pilot.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(payload,sort_keys=True,indent=2)+'\n');os.replace(tmp,target);print(json.dumps(payload),flush=True);return
 raise RuntimeError('no flat pilot boundary within 14 days')
if __name__=='__main__':main()
