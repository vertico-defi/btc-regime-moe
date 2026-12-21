"""Freeze raw conditional direction streams and breakout clocks, without E labels."""
import hashlib,json,os
from pathlib import Path
import numpy as np,pandas as pd
from model_streams import selected_streams,sha
from decision_stream import ARMS,group_ids,verify_joint
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];E=ROOT/'experiments/gate_hierarchical_moe_phase1e_20261219T191902Z';F=ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z'
def atomic(p,x):
 tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def main():
 fm=json.loads((P/'review/forecast_preparation.json').read_text());gm=json.loads((P/'review/gate_verification.json').read_text());cm=json.loads((P/'review/C_calibration_verification.json').read_text());assert fm['status']==gm['status']==cm['status']=='pass';prov=F/'review/provenance.json';assert sha(prov)==json.loads((F/'CONFIG_FROZEN.json').read_text())['provenance_sha'];source=json.loads(prov.read_text())['sources'];gatecfg=sha(P/'GATE_FIT_CONFIG.json');split=json.loads((ROOT/'experiments/gate_hierarchical_moe/split_manifest.json').read_text())
 hashes={}
 for f in (1,2,3):
  for s in (42,43,44):
   p=E/f'data/fold{f}_seed{s}_breakout.npz';expected=source[p.relative_to(ROOT).as_posix()];assert sha(p)==expected;hashes[f'{f}_{s}']=expected
 gatehashes={f'{f}_{s}_{a}':sha(P/f'gates/fold{f}_seed{s}_{a}.json') for f in (1,2,3) for s in (42,43,44) for a in ('A','A0','N','N0')};gatehashes.update({f'{f}_K':sha(P/f'gates/fold{f}_K.json') for f in (1,2,3)})
 spec={'scope':'E clock and raw conditional direction streams only; no E outcomes or performance','gate_config_sha256':gatecfg,'gate_files':gatehashes,'forecast_config_sha256':sha(P/'FORECAST_CONFIG.json'),'forecast_files':{str(x['fold']):x['forecast_sha256'] for x in fm['records']},'breakout_files':hashes,'code':{n:sha(P/'code'/n) for n in ('prepare_e_streams.py','model_streams.py','decision_stream.py')},'arms':list(ARMS),'order':['fold','seed','arm'],'seeds':[42,43,44]};cfg=P/'E_STREAM_CONFIG.json'
 if cfg.exists():assert json.loads(cfg.read_text())==spec,'incompatible E forecast stream resume'
 else:atomic(cfg,spec)
 frozen=sha(cfg);results=[]
 for fold in (1,2,3):
  fp=P/f'data/fold{fold}_forecasts.npz';assert sha(fp)==spec['forecast_files'][str(fold)]
  with np.load(fp,allow_pickle=False) as z:forecast={k:z[k] for k in z.files}
  a,b=split['folds'][fold-1]['E'];lo=int(pd.Timestamp(a).timestamp()*1000);hi=int(pd.Timestamp(b).timestamp()*1000);idx=np.flatnonzero((forecast['timestamp']>=lo)&(forecast['timestamp']<hi));assert len(idx)==[516535,506530,522725][fold-1]
  for seed in (42,43,44):
   t,h,streams,weights=selected_streams(fold,seed,forecast,idx);bp=E/f'data/fold{fold}_seed{seed}_breakout.npz';assert sha(bp)==hashes[f'{fold}_{seed}']
   with np.load(bp,allow_pickle=False) as z:assert np.array_equal(t,z['timestamp']);B=z['calibrated'].astype(np.float64)
   group=group_ids(h,streams['T'],streams['M']);
   for name in ARMS:verify_joint(B,streams[name])
   if np.all(streams['M']==.5):assert np.array_equal(streams['A'],streams['A0']) and np.array_equal(streams['N'],streams['N0'])
   target=P/f'data/fold{fold}_seed{seed}_streams.npz';tmp=P/f'data/fold{fold}_seed{seed}_streams.tmp.npz';arrays={'timestamp':t,'B':B,'group':group,'I':h[:,3].astype(bool),'D':h[:,4].astype(bool),'N_weight':weights['N'],**{f'p_{k}':v for k,v in streams.items()}};np.savez(tmp,**arrays);os.replace(tmp,target)
   with np.load(target,allow_pickle=False) as z:
    assert set(z.files)==set(arrays)
    for key in arrays:assert np.array_equal(z[key],arrays[key]),key
   results.append({'fold':fold,'seed':seed,'rows':len(t),'stream_sha256':sha(target),'E_labels_accessed':False});print('E_STREAMS_VERIFIED',fold,seed,len(t),flush=True)
 atomic(P/'review/E_stream_verification.json',{'status':'pass','config_sha256':frozen,'records':results,'E_outcomes_accessed':False,'performance_inspected':False})
if __name__=='__main__':main()
