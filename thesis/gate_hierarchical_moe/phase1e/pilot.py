"""Nontrivial real BTC pilot and deliberate clean-boundary restart test."""
from pathlib import Path
import sys,json,time,subprocess,os
import numpy as np
from replay_stage import run_path,ARMS
import simulator
assert Path(simulator.__file__).resolve().parent == Path(__file__).resolve().parent
P=Path(__file__).resolve().parent

def main():
 start=time.monotonic();records=[];chosen=None
 for arm in ARMS:
  for mode in ('raw','calibrated'):
   dest=P/f'pilot/reference/{mode}_{arm}';r=run_path(1,42,arm,mode,pilot_days=3,dest=dest);tr=r['trades'];assert 'minimum_equity' in r and 'maximum_equity' in r;eq=1.
   for q in tr:
    assert abs(q['pnl']-q['entry_equity']*q['return'])<1e-8;eq*=1+q['return']
   assert abs(eq-r['equity'])<1e-8
   records.append({'arm':arm,'mode':mode,'fills':len(tr),'equity':r['equity']})
   if chosen is None and tr:chosen=(arm,mode)
 assert chosen is not None,'pilot had no fills; nontrivial replay verification unavailable'
 arm,mode=chosen;dest=P/'pilot/interrupted';child=subprocess.Popen([sys.executable,str(P/'pilot_worker.py'),arm,mode],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1);seen=False
 for line in child.stdout:
  print('PILOT_CHILD',line.strip(),flush=True)
  if line.startswith('PATH_START '):seen=True;break
 assert seen,'pilot child failed before replay start';time.sleep(.1);assert child.poll() is None,'pilot completed before deliberate interruption';child.terminate();child.wait(timeout=10);assert not (dest/'COMPLETE.json').exists();(P/'pilot/interruption_observed.json').write_text(json.dumps({'arm':arm,'mode':mode,'returncode':child.returncode}));print('PILOT_INTERRUPTED',child.returncode,arm,mode,flush=True)
 run_path(1,42,arm,mode,pilot_days=3,dest=dest);actual=json.loads((dest/'COMPLETE.json').read_text());expected=json.loads((P/f'pilot/reference/{mode}_{arm}/COMPLETE.json').read_text());x=dict(actual);y=dict(expected);x.pop('elapsed_seconds');y.pop('elapsed_seconds');assert x==y
 a=np.load(dest/'decision_trace.npz');b=np.load(P/f'pilot/reference/{mode}_{arm}/decision_trace.npz');assert all(np.array_equal(a[k],b[k]) for k in a.files)
 obj={'status':'pass','fold':1,'seed':42,'days':3,'paths':records,'interrupted_arm':arm,'interrupted_mode':mode,'restart':'clean path beginning','matches':'forecasts, decisions, events, trades, accounting and decision trace','elapsed_seconds':time.monotonic()-start};(P/'pilot/pilot_check.json').write_text(json.dumps(obj,indent=2));print('PILOT_VERIFIED',json.dumps(obj),flush=True)
if __name__=='__main__':main()
