"""Sequential matched Phase 1B fits and replay; never tunes on E."""
from pathlib import Path
import json,os,time
from gate_training import run
from pilot_pipeline import evaluate
P=Path(__file__).resolve().parent

def main():
 start=time.monotonic();done=0
 for budget in (50,300):
  for fold in (1,2,3):
   for seed in (42,43,44):
    p=P/f'runs/fold{fold}_seed{seed}/budget{budget}';print('FIT_START',budget,fold,seed,'completed_fits',done,'/',72,flush=True)
    run(fold,seed,budget);done+=4;evaluate(fold,seed,budget,p);print('BLOCK_COMPLETE',budget,fold,seed,'fits',done,'/',72,'elapsed_s',round(time.monotonic()-start,1),flush=True)
 print('PRODUCTION_FITS_AND_REPLAYS_COMPLETE',flush=True)
 import report_phase1b
 report_phase1b.main()
 print('REPORT_COMPLETE',flush=True)
if __name__=='__main__':main()
