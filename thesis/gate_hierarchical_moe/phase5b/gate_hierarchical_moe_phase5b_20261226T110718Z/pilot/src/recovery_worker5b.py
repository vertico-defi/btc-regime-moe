"""Disposable child for interrupting real pilot operations, never production units."""
import importlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
import models5b,parent5b,replay5b,store5b,training5b
from context5b import Context
from registry5b import Key

def main():
 if len(sys.argv)!=5 or sys.argv[1] not in ('expert','allocation','replay') or sys.argv[2] not in ('interrupt','resume'):raise ValueError('recovery worker arguments')
 kind,mode=sys.argv[1:3];source=Path(sys.argv[3]).absolute();folder=Path(sys.argv[4]).absolute();ctx=Context();allowed=ROOT/'pilot/recovery'
 if allowed not in source.parents or allowed not in folder.parents or source.resolve()!=source or folder.resolve()!=folder or source.is_symlink() or folder.is_symlink():raise ValueError('recovery scope')
 with np.load(source,allow_pickle=False) as z:data={k:z[k].copy() for k in z.files}
 binding=json.loads((allowed/'INPUT_BINDING.json').read_text());expert=int(binding['expert']);days=int(binding['days'])
 if parent5b.sha(source)!=binding['input_sha256']:raise ValueError('recovery input identity')
 if mode=='interrupt':
  def trace(frame,event,arg):
   filename=Path(frame.f_code.co_filename).name;name=frame.f_code.co_name
   reached=(kind=='expert' and filename=='models5b.py' and name=='fit_head' and event=='line' and 'active' in frame.f_locals) or (kind=='allocation' and filename=='models5b.py' and name=='fit_constant' and event=='line' and 'iteration' in frame.f_locals) or (kind=='replay' and filename=='replay3d.py' and name=='account' and event=='line' and 'approved' in frame.f_locals)
   if reached:
    sys.settrace(None);print('EXECUTION_REACHED',flush=True);sys.stdin.readline();raise RuntimeError('interruption controller failed to terminate child')
   return trace
  sys.settrace(trace)
 if kind=='expert':
  A={'S':data['A_S'],'y':data['A_y']};V={'S':data['V_S'],'y':data['V_y']};value=training5b.fit_expert(A,V,expert-1)
  store5b.commit(folder,'recovery_expert','expert',binding,value)
 elif kind=='allocation':
  value=models5b.fit_constant(data['B_F'],data['B_y']);value['weights']=value['weights'].tolist();value['B_fit_hits']=len(data['B_y']);store5b.commit(folder,'recovery_allocation','allocation',binding,value)
 else:
  import receipt5b
  synthetic=receipt5b._scope(ROOT)=='synthetic'
  if synthetic:replay5b.CLOCK_LENGTH=(72,72,72)
  parent=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4a_20261224T143203Z';src=parent/'phase4a_runner/src';manifest=parent/'CODE_MANIFEST.json'
  if parent5b.sha(manifest)!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('recovery parent manifest')
  m=json.loads(manifest.read_text())
  for name in ('replay4a','replay3d','simulator','decimal4a','grid4a','inputs4a'):
   if parent5b.sha(src/(name+'.py'))!=m['src/'+name+'.py']:raise ValueError('recovery parent source '+name)
  sys.path.insert(0,str(src))
  try:
   replay=importlib.import_module('replay4a');decimal=importlib.import_module('decimal4a')
   if Path(replay.__file__).resolve()!=src/'replay4a.py' or Path(decimal.__file__).resolve()!=src/'decimal4a.py':raise ValueError('recovery imported wrong simulator')
   if synthetic:
    def exact(*args):raise ValueError('synthetic price unexpectedly at exact barrier')
   else:exact=decimal.DecimalMidpoint().direction
   out=replay5b.replay(Key(1,42,'K6'),data['t'],data['b'],data['p'],data['grid'],exact,replay.account,pilot_days=days)
  finally:sys.path.remove(str(src))
  store5b.commit_arrays(folder,'recovery_replay','replay',binding,{k:out[k] for k in replay5b.FIELDS},compress=True)
 print(json.dumps({'status':'completed','kind':kind},sort_keys=True),flush=True)
if __name__=='__main__':main()
