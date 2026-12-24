"""One-week Phase 3A native-account replay parity; no Phase 4A model fit."""
import json,os,time
import numpy as np
from inputs4a import ROOT,EX
from feature_stage4a import sha,atomic
from grid4a import Grid
from decimal4a import DecimalMidpoint
from replay4a import account

DAY=86400000

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('control pilot requires guard')
 started=time.monotonic();a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';cfg=a/'CONFIG_FROZEN.json'
 if sha(cfg)!='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8':raise ValueError('Phase 3A config identity')
 hashes=json.loads(cfg.read_text())['artifact_sha256'];name='data/fold1_seed42_E.npz';source=a/name
 if sha(source)!=hashes[name]:raise ValueError('reference stream identity')
 hist=json.loads((ROOT/'historical_forecast_parity.json').read_text());cell=[v for v in hist['records'] if (v['fold'],v['seed'])==(1,42)]
 if hist['status']!='pass' or len(cell)!=1:raise ValueError('reference parity prerequisite')
 cutoff=cell[0]['native_cutoff'];lo=1672531200000;year_end=1704067200000;reader=Grid();decimal=DecimalMidpoint()
 with np.load(source,allow_pickle=False) as z:
  all_t=z['timestamp'];all_b=z['B'];all_group=z['group'];ps={arm:z['p_'+arm] for arm in ('F','A','N')}
  for days in range(7,15):
   end=lo+days*DAY;ii=np.flatnonzero(all_t<end);t=all_t[ii];b=all_b[ii];group=all_group[ii];grid=reader.read(lo,end);results={}
   for arm in ('F','A','N'):
    control=a/f'runs/fold1_seed42/{arm}'
    try:
     out=account(t,b,ps[arm][ii],np.ones(len(t),dtype=bool),cutoff,'native',lo,end,grid,decimal.direction,arm,guard_end=year_end,group=group,control=control)
    except RuntimeError as err:
     if str(err)=='unresolved_position_or_order':break
     raise
    results[arm]={'orders':int(out['orders'].sum()),'trades':len(out['trades']),'terminal':float(out['terminal']),'daily_rows':len(out['daily'])}
   if len(results)==3:
    result={'status':'pass','scope':'Phase 3A full-support native replay parity only; no new model fit','fold':1,'seed':42,'days':days,'accounts':results,'seconds':round(time.monotonic()-started,3)}
    atomic('historical_control_pilot.json',result);print(json.dumps(result),flush=True);return result
 raise RuntimeError('no common flat pilot boundary within 14 days')
