"""Frozen full-clock evaluation forecasts; no E outcomes are read here."""
from pathlib import Path
import numpy as np
import fit_stage5b,store5b,streams5b,models5b

class ForecastStages:
 def __init__(self,root,guard,fits,parent,key_factory):
  self.root=Path(root).resolve(strict=True);self.guard=guard;self.fits=fits;self.parent=parent;self.key_factory=key_factory
  if self.root!=fits.root or not callable(guard) or not callable(key_factory):raise ValueError('forecast dependency identity')
 def _inputs(self,fold,seed):
  if self.guard() is not True:raise RuntimeError('lost resource guard')
  if fold not in (1,2,3) or seed not in (42,43,44):raise ValueError('unregistered forecast key')
  heads=self.fits.heads(fold);alloc={'allocators':{'K4':self.fits.allocation(fold,4),'K6':self.fits.allocation(fold,6)},'single_expert':self.fits.single(fold)['single_expert']}
  cal=[self.fits.calibration(fold,p) for p in models5b.POLICIES[:12]]
  key=self.key_factory(fold,seed,seed,'X1','A');upstream=self.parent.pin(key,'forecasts');E=self.parent.evaluation(key)
  t,S,source=streams5b.evaluation_signals(self.root,fold,self.guard)
  binding={'design_sha256':self.fits.design_sha,'fold':fold,'seed':seed,'parent_forecast_commit_sha256':upstream,'evaluation_signal_inputs':source,'expert_sha256':[fit_stage5b.digest(x) for x in heads],'allocation_sha256':[fit_stage5b.digest(alloc['allocators'][x]) for x in ('K4','K6')],'selection':alloc['single_expert'],'calibration_sha256':[fit_stage5b.digest(x) for x in cal],'E_outcomes_accessed':False}
  return key,E,t,S,heads,alloc,binding
 def run(self,fold,seed):
  key,E,t,S,heads,alloc,binding=self._inputs(fold,seed);name=f'fold{fold}_e{seed}';folder=self.root/'forecasts'/name
  prior=store5b.verify_arrays(folder,'evaluation_forecast',name,binding)
  expected=streams5b.evaluation_forecast(t,S,E.t,E.b,heads,alloc)
  if prior is None:
   if self.guard() is not True:raise RuntimeError('lost resource guard')
   store5b.commit_arrays(folder,'evaluation_forecast',name,binding,expected);prior=store5b.verify_arrays(folder,'evaluation_forecast',name,binding)
  if set(prior)!=set(expected) or any(not np.array_equal(prior[k],expected[k]) for k in expected):raise ValueError('forecast reconstruction mismatch '+name)
  if self.parent.pin(key,'forecasts')!=binding['parent_forecast_commit_sha256']:raise ValueError('upstream forecast changed')
  return prior
