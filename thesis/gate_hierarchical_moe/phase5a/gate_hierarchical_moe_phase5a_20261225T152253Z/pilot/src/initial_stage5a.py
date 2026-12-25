"""Receipt-bound verification of preflight and inherited X1 controls."""
import json
from pathlib import Path
import receipt5a

def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing input '+str(p))
 return json.loads(p.read_text())

class Initial:
 def __init__(self,root,guard):self.root=Path(root).resolve(strict=True);self.guard=guard
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('guard lost')
 def _authenticate_check(self,step,payload,root):
  self._guard();p=read(root/'receipts/preliminary_authentication.json');clock=read(root/'receipts/hmm_clock_join.json');em=read(root/'receipts/emission_audits.json');labels=read(root/'receipts/training_label_audit.json')
  if p.get('status')!='pass_preliminary_authentication' or p.get('archive_members')!=155 or p.get('runner_files')!=112 or clock.get('status')!='pass_clock_join' or clock.get('rows')!=2040251 or clock.get('output_sha256')!=receipt5a.sha(root/'data/hmm_emissions.npz') or em.get('status')!='pass_emission_audits' or em.get('clock_sha256')!=clock['output_sha256'] or labels.get('status')!='pass_training_label_audit' or labels.get('evaluation_outcomes_accessed') is not False or len(labels.get('records',[]))!=3 or any(r.get('checked')!=256 for r in labels['records']):raise ValueError('incomplete authenticated input evidence')
  for f in (1,2,3):
   for e in (42,43,44):
    r=read(root/'receipts/upstream_banks'/f'fold{f}_seed{e}.json')
    if r.get('status')!='pass_bank_parity' or (r.get('fold'),r.get('upstream_seed'))!=(f,e):raise ValueError('upstream bank parity missing')
 def authenticate(self,step,prior):
  artifacts=['receipts/preliminary_authentication.json','receipts/hmm_clock_join.json','receipts/emission_audits.json','receipts/training_label_audit.json']+[f'receipts/upstream_banks/fold{f}_seed{e}.json' for f in (1,2,3) for e in (42,43,44)]
  receipt5a.commit(self.root,step,prior,artifacts=artifacts,metadata={'scope':'pre-2026 predecessor authentication'},scientific_check=self._authenticate_check)
 def _inherit_check(self,step,payload,root):
  self._guard();k=step.key
  if not k.inherited:raise ValueError('only X1 inherited')
  rows=read(root/'receipts/control_sources.json')['mapped'];byname={r['key']:r for r in rows}
  if len(byname)!=54 or k.name not in byname:raise ValueError('inherited source map')
  ref=byname[k.name];p=read(root/'receipts/inherited_forecasts'/(k.name+'.json'));a=read(root/'receipts/inherited_accounts'/(k.name+'.json'))
  if ref['source']!=k.source or p.get('status')!='pass_exact_forecast' or a.get('status')!='pass_independent_account_audit' or p.get('key')!=k.name or a.get('key')!=k.name or p.get('forecast_commit_sha256')!=ref['forecast_commit_sha256'] or a.get('account_sha256')!=ref['account_sha256'] or a.get('forecast_parity_sha256')!=receipt5a.sha(root/'receipts/inherited_forecasts'/(k.name+'.json')):raise ValueError('inherited evidence mismatch '+k.name)
  base=root.parent;parent=base/('gate_hierarchical_moe_phase4a_20261224T143203Z' if k.source=='4a' else 'gate_hierarchical_moe_phase4b_20261225T084552Z')
  folder=parent/'cells'/f'fold{k.fold}_seed{k.e}'/'accounts'/f'X1_{k.arm}_p20' if k.source=='4a' else parent/'accounts'/k.name
  if receipt5a.sha(folder/'account.npz')!=ref['account_sha256'] or receipt5a.sha(folder/'COMMIT.json')!=ref['account_commit_sha256']:raise ValueError('inherited account changed '+k.name)
 def inherit(self,step,prior):
  k=step.key;receipt5a.commit(self.root,step,prior,artifacts=[f'receipts/inherited_forecasts/{k.name}.json',f'receipts/inherited_accounts/{k.name}.json'],metadata={'source':k.source},scientific_check=self._inherit_check)
 def _control_check(self,step,payload,root):
  self._guard();v=read(root/'receipts/control_sources.json');expected={7:(-.09976192177498784,-.26998131422408644,.06060255098440218),3:(-.09976192177498784,-.26095558866443935,.061958200131458835),14:(-.09976192177498784,-.27890115383495473,.04977474018745381)}
  if v.get('status')!='pass_source_map_and_control' or v.get('source_counts')!={'4a':18,'4b':36}:raise ValueError('control source inventory')
  for n,vals in expected.items():
   r=v['d0_off'][str(n)]
   if r['valid']!=5000 or any(abs(r[k]-x)>1e-10 for k,x in zip(('estimate','lower','upper'),vals)):raise ValueError('positive control mismatch')
 def control(self,step,prior):receipt5a.commit(self.root,step,prior,artifacts=['receipts/control_sources.json'],metadata={'bootstrap_draws':5000},scientific_check=self._control_check)
 def check(self,step,prior):
  funcs={'authenticate':self._authenticate_check,'inherit':self._inherit_check,'control':self._control_check}
  if step.op not in funcs:raise ValueError('not an initial verification stage')
  return receipt5a.read_verified(self.root,step,prior,scientific_check=funcs[step.op])
