"""Read-only fold-3 bank-parity diagnosis; never creates a preflight pass."""
import json,sys
import numpy as np
from preflight5a import sha

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('bank diagnostic requires resource guard')
 base=root.parent;p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z';src=p4b/'phase4b_runner/src';sys.path.insert(0,str(src))
 try:
  import context4b,kernels4b,input_bridge
  from cross_keys import Key
  parent=context4b.Parent(root,ctx.guard);support=parent.support['records'][2]['common_training_support']['B_validation']
  if (support['upper'],support['lower'])!=(255,249):raise ValueError('authenticated predecessor support differs from diagnosed issue')
  results=[]
  for e in (42,43,44):
   if ctx.guard() is not True:raise RuntimeError('guard lost')
   key=Key(3,e,e,'X1','A');tr,digest,bundle=parent.training(key);E=parent.evaluation(key);y=tr['B_validation'].y;actual=(int(np.count_nonzero(y==1)),int(np.count_nonzero(y==0)))
   if actual!=(support['upper'],support['lower']):raise ValueError('actual labels disagree with authenticated predecessor')
   _,_,forecast,_=input_bridge._header(parent.parent,key,parent.pin(key,'forecasts'));experts=[kernels4b.selection(parent.parent,key,forecast,'X1',f'E{j}') for j in range(1,5)]
   kernels4b.bank_parity(experts,{**tr,'E':E});parent.verify_bundle(key,bundle)
   results.append({'fold':3,'upstream_seed':e,'bundle_sha256':digest,'actual_upper_lower':actual,'protocol_table_upper_lower':[249,255],'bank_parity':'exact','source_support_sha256':sha(parent.parent/'supervised_support.json')})
   print(json.dumps({'stage':'fold3_bank_diagnostic','seed':e,'exact_bank_parity':True,'protocol_count_mismatch':True}),flush=True)
 finally:sys.path.remove(str(src))
 folder=root/'receipts/diagnostics';folder.mkdir(mode=0o700,parents=True,exist_ok=True);p=folder/'fold3_count_discrepancy.json';value={'status':'diagnostic_only_protocol_mismatch','records':results,'note':'This is not a preflight pass or authorization to change the protocol.'}
 if p.exists() and json.loads(p.read_text())!=value:raise ValueError('prior diagnostic changed')
 if not p.exists():p.write_text(json.dumps(value,sort_keys=True)+'\n')
