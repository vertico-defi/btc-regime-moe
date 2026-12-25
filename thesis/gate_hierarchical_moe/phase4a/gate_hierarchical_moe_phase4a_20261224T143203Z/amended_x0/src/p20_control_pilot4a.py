"""One-week Phase 3C p20 account parity; no Phase 4A model fit."""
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
 started=time.monotonic();a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';c=EX/'gate_hierarchical_moe_phase3c_20261223T181655Z'
 cfg=a/'CONFIG_FROZEN.json';science=c/'SCIENCE_COMPLETE.json'
 if sha(cfg)!='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8' or sha(science)!='688f7c3d07bdf76b8e91020f4d8eab18e6ae45de7730492a60e58d0e342e825d':raise ValueError('historical control config identity')
 marker=json.loads((c/'PHASE3C_COMPLETE.json').read_text())
 if marker['science']!=sha(science):raise ValueError('Phase 3C science pointer')
 cell=c/'cells/fold2_seed42/CELL.json';sd=json.loads(science.read_text())
 if sha(cell)!=sd['files']['cells/fold2_seed42/CELL.json']:raise ValueError('Phase 3C cell identity')
 cellmeta=json.loads(cell.read_text());hashes=json.loads(cfg.read_text())['artifact_sha256'];name='data/fold2_seed42_E.npz';source=a/name
 if sha(source)!=hashes[name]:raise ValueError('reference stream identity')
 hist=json.loads((ROOT/'historical_forecast_parity.json').read_text());h=[x for x in hist['records'] if (x['fold'],x['seed'])==(2,42)]
 if hist['status']!='pass' or len(h)!=1:raise ValueError('historical forecast parity prerequisite')
 cutoff=h[0]['native_cutoff'];lo=1704067200000;year_end=1735689600000;reader=Grid();decimal=DecimalMidpoint()
 with np.load(source,allow_pickle=False) as z:
  all_t=z['timestamp'];all_b=z['B'];all_group=z['group'];ps={arm:z['p_'+arm] for arm in ('F','A','N')}
  for days in range(7,15):
   end=lo+days*DAY;ii=np.flatnonzero(all_t<end);t=all_t[ii];b=all_b[ii];group=all_group[ii];grid=reader.read(lo,end);results={}
   for arm in ('F','A','N'):
    policy=arm+'@p20';rr=c/f'cells/fold2_seed42/receipts/{policy}.json'
    if sha(rr)!=cellmeta['files']['receipts/'+policy+'.json']:raise ValueError('Phase 3C receipt mismatch')
    info=json.loads(rr.read_text());control=c/f'cells/fold2_seed42/accounts/{policy}'
    if info['source']!='new' or sha(control/'COMMIT.json')!=info['receipt']:raise ValueError('Phase 3C account identity')
    try:
     out=account(t,b,ps[arm][ii],np.ones(len(t),dtype=bool),cutoff,'p20',lo,end,grid,decimal.direction,arm,guard_end=year_end,group=group,control=control)
    except RuntimeError as err:
     if str(err)=='unresolved_position_or_order':break
     raise
    results[arm]={'orders':int(out['orders'].sum()),'trades':len(out['trades']),'terminal':float(out['terminal']),'daily_rows':len(out['daily'])}
   if len(results)==3:
    result={'status':'pass','scope':'Phase 3C full-support p20 replay parity only; no new model fit','fold':2,'seed':42,'days':days,'accounts':results,'seconds':round(time.monotonic()-started,3)}
    atomic('historical_p20_control_pilot.json',result);print(json.dumps(result),flush=True);return result
 raise RuntimeError('no common flat pilot boundary within 14 days')
