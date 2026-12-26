"""Exercise the actual inspector's altered-emission-hash rejection on a fixture."""
import importlib.util,json,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('fixture_inspector',ROOT/'inspection/inspect_worker5a.py');ins=importlib.util.module_from_spec(spec);spec.loader.exec_module(ins)
class FakeParent:
 def evaluation(self,key):return object()
class FakeCore:
 def __init__(self,*args):self.parent=FakeParent();self.prior_key=lambda *a:None
 def design(self):return 'fixture-design'
 def posterior(self,fold):return ('fixture',np.array([],dtype='i8'),np.empty((0,6)))
class FakeDiagnostics:
 def __init__(self,*args):pass
 def _inputs(self,*args):return None
class FakeKey:
 def __init__(self,*args):self.name='fixture'
class FakeContext:
 def guard(self):return True
with tempfile.TemporaryDirectory(prefix='phase5a-inspector-tamper-') as td:
 root=Path(td);(root/'receipts/annual').mkdir(parents=True);(root/'hmm/fold1').mkdir(parents=True);(root/'data').mkdir()
 (root/'receipts/annual/ALL_VERIFIED.json').write_text(json.dumps({'records':[]}));(root/'receipts/hmm_clock_join.json').write_text(json.dumps({'output_sha256':'0'*64}))
 np.savez(root/'hmm/fold1/filtered.npz',reset=np.array([True]));np.savez(root/'data/hmm_emissions.npz',raw=np.array([[1.,2.]]))
 ins.ROOT=root;ins.annual_lock5a.verify=lambda *a:{'sha256':'fixture'};ins.core5a.Core=FakeCore;ins.diagnostics5a.Diagnostics=FakeDiagnostics;ins.Key=FakeKey;ins.Context=FakeContext
 sys.argv=['inspect','--fold','1','--bank-seed','42','--gate-seed','43','--condition','X1H','--arm','N']
 try:ins.main()
 except ValueError as exc:
  if str(exc)!='emission source changed':raise
 else:raise AssertionError('inspector accepted altered source hash')
print('pass: actual inspector rejected altered fixture hash')
