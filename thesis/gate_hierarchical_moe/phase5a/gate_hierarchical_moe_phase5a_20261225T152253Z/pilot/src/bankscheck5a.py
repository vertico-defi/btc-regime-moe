"""Verify nine frozen B1 expert banks, supervised clocks and class support."""
import json,os,sys,tempfile
import numpy as np
from preflight5a import sha

EXPECTED={1:((4115,4352),(270,297),(2268,2625)),2:((1015,1198),(647,639),(1120,1201)),3:((4174,4555),(255,249),(3464,3773))}
def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('bank audit requires guard')
 if not (root/'receipts/training_label_audit.json').is_file():raise ValueError('independent label audit required')
 err=json.loads((root/'receipts/protocol_erratum.json').read_text())
 if err.get('status')!='authorized_protocol_table_erratum' or err.get('protocol_upper_lower')!=[249,255] or err.get('authenticated_upper_lower')!=[255,249] or err.get('scientific_design_changed') is not False:raise ValueError('authorized count-table erratum required')
 base=root.parent;p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z';src=p4b/'phase4b_runner/src';sys.path.insert(0,str(src))
 try:
  import context4b,kernels4b,input_bridge
  from cross_keys import Key
  parent=context4b.Parent(root,ctx.guard);target=root/'receipts/upstream_banks';target.mkdir(parents=True,mode=0o700,exist_ok=True)
  for fold in (1,2,3):
   for e in (42,43,44):
    if ctx.guard() is not True:raise RuntimeError('guard lost')
    key=Key(fold,e,e,'X1','A');tr,digest,bundle=parent.training(key);E=parent.evaluation(key)
    counts=[]
    for label in ('B_fit','B_validation','C'):
     y=tr[label].y;counts.append((int(np.count_nonzero(y==1)),int(np.count_nonzero(y==0))))
    if tuple(counts)!=EXPECTED[fold]:raise ValueError('class support mismatch fold '+str(fold)+' seed '+str(e)+' '+repr(counts))
    _,_,forecast,_=input_bridge._header(parent.parent,key,parent.pin(key,'forecasts'))
    experts=[kernels4b.selection(parent.parent,key,forecast,'X1',f'E{j}') for j in range(1,5)]
    kernels4b.bank_parity(experts,{**tr,'E':E});parent.verify_bundle(key,bundle)
    result={'status':'pass_bank_parity','fold':fold,'upstream_seed':e,'bundle_sha256':digest,'B_fit_upper_lower':counts[0],'B_validation_upper_lower':counts[1],'C_upper_lower':counts[2],'E_rows':len(E.t),'clock_sha256':sha(root/'data/hmm_emissions.npz')}
    path=target/f'fold{fold}_seed{e}.json';payload=(json.dumps(result,sort_keys=True)+'\n').encode()
    if path.exists():
     if path.read_bytes()!=payload:raise ValueError('existing bank receipt differs')
    else:
     fd,tmp=tempfile.mkstemp(dir=target,prefix='.bank-')
     try:
      with os.fdopen(fd,'wb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
      os.link(tmp,path)
     finally:os.unlink(tmp)
    print(json.dumps({'stage':'upstream_bank_parity','fold':fold,'seed':e,'status':'verified'}),flush=True)
 finally:sys.path.remove(str(src))
