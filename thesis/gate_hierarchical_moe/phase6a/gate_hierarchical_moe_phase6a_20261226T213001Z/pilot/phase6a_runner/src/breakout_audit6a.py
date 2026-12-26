"""Compare nine archived breakout streams to authenticated 4B parent reader."""
import hashlib,importlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import guard_identity6a as auth
if not auth.guarded():raise RuntimeError('verified resource guard required')
EX=ROOT.parent;P=EX/'gate_hierarchical_moe_phase4b_20261225T084552Z';B=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';src=P/'phase4b_runner/src'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
manifest=P/'CODE_MANIFEST.json'
if sha(manifest)!='db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5':raise ValueError('4B manifest')
m=json.loads(manifest.read_text());names=('context4b','gate_bridge','input_bridge','kernels4b','cross_keys','replay_bridge')
for name in names:
 p=src/(name+'.py')
 if sha(p)!=m['src/'+name+'.py']:raise ValueError('4B source '+name)
sys.path.insert(0,str(src));context=importlib.import_module('context4b');keys=importlib.import_module('cross_keys')
for name in names:
 module=sys.modules.get(name)
 if module is not None and Path(module.__file__).resolve()!=src/(name+'.py'):raise ValueError('foreign upstream import '+name)
parent=context.Parent(ROOT,auth.guarded);records=[]
for fold in (1,2,3):
 for seed in (42,43,44):
  if not auth.guarded():raise RuntimeError('lost resource guard')
  key=keys.Key(fold,seed,seed,'X1','A');pin=parent.pin(key,'forecasts');v=parent.evaluation(key);folder=B/'forecasts'/f'fold{fold}_e{seed}';binding=json.loads((folder/'binding.json').read_text());commit=json.loads((folder/'COMMIT.json').read_text());path=folder/'arrays.npz'
  if pin!=binding['parent_forecast_commit_sha256'] or commit['arrays_sha256']!=sha(path) or commit['binding_sha256']!=sha(folder/'binding.json'):raise ValueError('upstream forecast binding')
  with np.load(path,allow_pickle=False) as z:t=z['timestamp'];b=z['breakout']
  if not np.array_equal(t,v.t) or not np.array_equal(b,v.b):raise ValueError('inherited breakout mismatch '+str(key))
  records.append({'fold':fold,'seed':seed,'rows':len(t),'parent_commit_sha256':pin,'forecast_sha256':sha(path)});print(json.dumps({'stage':'breakout_parity','fold':fold,'seed':seed,'rows':len(t)}),flush=True)
out={'status':'pass_nine_upstream_breakout_parity','records':records,'lookup':'Key(f,e,e,X1,A); no gate training','exact_values_and_timestamps':True};path=ROOT/'receipts/BREAKOUT_PARITY.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(out),flush=True)
