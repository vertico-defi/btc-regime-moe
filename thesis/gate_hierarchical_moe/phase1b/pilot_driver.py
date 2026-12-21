"""Integrated real-data reference versus deliberately interrupted pilot."""
from pathlib import Path
import json,torch,numpy as np
from gate_training import run
from pilot_pipeline import evaluate
from report_phase1b import daily
P=Path(__file__).resolve().parent

def main():
 a=P/'pilot/reference_final2';b=P/'pilot/resumed_final2';a.mkdir(parents=True,exist_ok=True);b.mkdir(parents=True,exist_ok=True)
 print('PILOT_REFERENCE_START',flush=True);run(1,42,2,out_override=a);evaluate(1,42,2,a,pilot=True)
 print('PILOT_INTERRUPT_START',flush=True)
 try:run(1,42,2,out_override=b,interrupt=True)
 except InterruptedError:print('PILOT_INTERRUPTED_AT_CHECKPOINT',flush=True)
 else:raise AssertionError('deliberate interruption did not occur')
 run(1,42,2,out_override=b);evaluate(1,42,2,b,pilot=True)
 for arm in ('affine_real','affine_neutral','nonlinear_real','nonlinear_neutral'):
  x=torch.load(a/(arm+'_best.pt'),map_location='cpu',weights_only=False);y=torch.load(b/(arm+'_best.pt'),map_location='cpu',weights_only=False);assert x['epoch']==y['epoch'] and all(torch.equal(x['model'][k],y['model'][k]) for k in x['model'])
  x=np.load(a/(arm+'_forecast.npz'));y=np.load(b/(arm+'_forecast.npz'));assert all(np.array_equal(x[k],y[k]) for k in x.files)
  for mode in ('raw','calibrated'):
   x=json.loads((a/f'{arm}_{mode}_replay.json').read_text());y=json.loads((b/f'{arm}_{mode}_replay.json').read_text());x.pop('elapsed_seconds');y.pop('elapsed_seconds');assert x==y;assert daily(x)==daily(y)
 result={'status':'pass','fold':1,'seed':42,'pilot_epochs':2,'arms':4,'replays_per_run':8,'identical':'selected checkpoints, forecast timestamps/values, events, trades, equity, metrics'};(P/'pilot/pilot_check.json').write_text(json.dumps(result,indent=2));print('PILOT_RESUME_VERIFIED',json.dumps(result),flush=True)
if __name__=='__main__':main()
