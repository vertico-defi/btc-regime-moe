"""Independently validate nine existing 5B F6 accounts on bounded historical grids."""
import hashlib,importlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import guard_identity6a as auth,replay6a
from registry6a import Key
if not auth.guarded():raise RuntimeError('verified resource guard required')
EX=ROOT.parent;P=EX/'gate_hierarchical_moe_phase4b_20261225T084552Z';B=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';src=P/'phase4b_runner/src'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
if json.loads((ROOT/'receipts/F6_PARENT_CONTROL.json').read_text())['status']!='pass_parent_F6_reconstruction_and_account_positive_control':raise ValueError('F6 positive control prerequisite')
m=json.loads((P/'CODE_MANIFEST.json').read_text())
if sha(P/'CODE_MANIFEST.json')!='db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5':raise ValueError('4B manifest')
names=('context4b','gate_bridge','input_bridge','kernels4b','cross_keys','replay_bridge')
for name in names:
 if sha(src/(name+'.py'))!=m['src/'+name+'.py']:raise ValueError('4B source '+name)
sys.path.insert(0,str(src));context=importlib.import_module('context4b')
for name in names:
 module=sys.modules.get(name)
 if module is not None and Path(module.__file__).resolve()!=src/(name+'.py'):raise ValueError('foreign upstream import')
parent=context.Parent(ROOT,auth.guarded);records=[]
for fold in (1,2,3):
 if not auth.guarded():raise RuntimeError('lost resource guard')
 grid,identity,month_hashes,exact,account=parent.market(fold)
 for seed in (42,43,44):
  if not auth.guarded():raise RuntimeError('lost resource guard')
  name=f'fold{fold}_e{seed}';forecast=B/'forecasts'/name;fc=json.loads((forecast/'COMMIT.json').read_text())
  if fc['arrays_sha256']!=sha(forecast/'arrays.npz') or fc['binding_sha256']!=sha(forecast/'binding.json'):raise ValueError('forecast commitment')
  with np.load(forecast/'arrays.npz',allow_pickle=False) as z:t=z['timestamp'];b=z['breakout'];p=z['policies'][:,8]
  folder=B/'accounts'/(name+'_F6_p20');cm=json.loads((folder/'COMMIT.json').read_text())
  if cm['arrays_sha256']!=sha(folder/'arrays.npz') or cm['binding_sha256']!=sha(folder/'binding.json'):raise ValueError('account commitment')
  with np.load(folder/'arrays.npz',allow_pickle=False) as z:out={k:z[k] for k in z.files}
  # The key supplies only the year and seed to the pure validator; this is an
  # inherited F6 audit, not a Phase 6A production account or policy result.
  replay6a.validate(Key(fold,seed,'G'),t,b,p,grid,exact,out)
  records.append({'fold':fold,'seed':seed,'parent_account_commit_sha256':sha(folder/'COMMIT.json'),'grid_month_sha256':month_hashes,'trades':len(out['trades'])});print(json.dumps({'stage':'F6_grid_audit','fold':fold,'seed':seed,'trades':len(out['trades'])}),flush=True)
result={'status':'pass_nine_f6_account_grid_validations','scope':'inherited positive-control accounts only; no new replays','records':records,'economic_absolute_tolerance':2e-10};path=ROOT/'receipts/F6_GRID_INDEPENDENT.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(result),flush=True)
