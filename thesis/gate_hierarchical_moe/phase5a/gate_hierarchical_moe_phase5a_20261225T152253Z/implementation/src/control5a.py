"""Authenticate X1 source identities and reproduce the registered bootstrap control."""
import json,os,tempfile
import numpy as np
import paired5a
from keys5a import KEYS
from preflight5a import sha

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('control verification requires guard')
 base=root.parent;p4a=base/'gate_hierarchical_moe_phase4a_20261224T143203Z';p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z'
 if not (root/'receipts/preliminary_authentication.json').is_file():raise ValueError('predecessor authentication required')
 lock=json.loads((p4b/'receipts/annual/ALL_VERIFIED.json').read_text());rows={x['key']:x for x in lock['records']}
 if len(rows)!=108:raise ValueError('parent annual inventory')
 mapped=[]
 for k in (x for x in KEYS if x.inherited):
  if ctx.guard() is not True:raise RuntimeError('guard lost')
  r=rows[k.name]
  if r['origin']!=k.source:raise ValueError('X1 source origin mismatch '+k.name)
  if k.source=='4a':
   stem=f'fold{k.fold}_seed{k.e}'; account=p4a/'cells'/stem/'accounts'/f'X1_{k.arm}_p20';forecast=p4a/'forecasts'/stem;model=p4a/'models'/stem/'X1'/k.arm
  else:account=p4b/'accounts'/k.name;forecast=p4b/'forecasts'/k.name;model=p4b/'models'/k.name
  for path,want in ((account/'account.npz',r['account_sha256']),(account/'COMMIT.json',r['account_commit_sha256']),(forecast/'COMMIT.json',r['forecast_commit_sha256'])):
   if path.is_symlink() or path.resolve()!=path or sha(path)!=want:raise ValueError('source content mismatch '+k.name+' '+str(path))
  if not (model/'selected.npz').is_file() or not (model/'COMMIT.json').is_file():raise ValueError('selected inherited gate missing '+k.name)
  mapped.append({'key':k.name,'source':k.source,'account_sha256':r['account_sha256'],'account_commit_sha256':r['account_commit_sha256'],'forecast_commit_sha256':r['forecast_commit_sha256'],'model_commit_sha256':sha(model/'COMMIT.json')})
 if len(mapped)!=54 or sum(x['source']=='4a' for x in mapped)!=18 or sum(x['source']=='4b' for x in mapped)!=36:raise ValueError('incorrect inherited source inventory')
 with np.load(p4b/'review/numeric/canonical.npz',allow_pickle=False) as x:
  daily=x['daily'];dates=x['dates']
 if daily.shape!=(1096,3,3,2,2) or not np.array_equal(dates,np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]').astype('U10')):raise ValueError('parent cube clock')
 reference=paired5a.control(np.ascontiguousarray(daily[:,:,:,0,:]))
 result={'status':'pass_source_map_and_control','source_counts':{'4a':18,'4b':36},'mapped':mapped,'d0_off':reference,'limitations':'does not replace full model prediction reconstruction or independent inherited account-state verification'}
 path=root/'receipts/control_sources.json';data=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
 if path.exists():
  if path.read_bytes()!=data:raise ValueError('existing control receipt differs')
 else:
  fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.control-')
  try:
   with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
   os.link(tmp,path)
  finally:os.unlink(tmp)
 print(json.dumps({'stage':'control_sources','status':'verified','counts':result['source_counts'],'d0_off':reference}),flush=True)
