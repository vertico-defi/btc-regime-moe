"""Independently audit inherited X1 state and economics without replay."""
import json,os,sys,tempfile
import numpy as np
from preflight5a import sha

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('inherited account audit requires guard')
 base=root.parent;p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z';p4a=base/'gate_hierarchical_moe_phase4a_20261224T143203Z';src=p4b/'phase4b_runner/src'
 receipt=root/'receipts/control_sources.json';records={r['key']:r for r in json.loads(receipt.read_text())['mapped']}
 if len(records)!=54:raise ValueError('inherited source map incomplete')
 with np.load(p4b/'review/numeric/canonical.npz',allow_pickle=False) as z:cube=z['daily'];ext=z['extrema']
 if cube.shape!=(1096,3,3,2,2) or ext.shape!=(3,3,3,2,2,5):raise ValueError('parent cube shape')
 parts=(slice(0,365),slice(365,731),slice(731,1096));sys.path.insert(0,str(src))
 try:
  import context4b,replay_bridge
  from cross_keys import Key
  parent=context4b.Parent(root,ctx.guard);target=root/'receipts/inherited_accounts';target.mkdir(parents=True,mode=0o700,exist_ok=True);done=[]
  for fold in (1,2,3):
   grid,_identity,_hashes,exact,_account=parent.market(fold)
   for e in (42,43,44):
    E=parent.evaluation(Key(fold,e,e,'X1','A'))
    for g in (42,43,44):
     for arm in ('A','N'):
      if ctx.guard() is not True:raise RuntimeError('guard lost')
      key=Key(fold,e,g,'X1',arm);name=key.name;r=records[name]
      parity=root/'receipts/inherited_forecasts'/(name+'.json')
      if not parity.is_file() or json.loads(parity.read_text()).get('status')!='pass_exact_forecast':raise ValueError('forecast parity required '+name)
      if e==g:
       account=p4a/'cells'/key.upstream/'accounts'/f'X1_{arm}_p20'/'account.npz';forecast=p4a/'forecasts'/key.upstream/'E.npz';pn='p_X1_'+arm
      else:account=p4b/'accounts'/name/'account.npz';forecast=p4b/'forecasts'/name/'forecast.npz';pn='p'
      if sha(account)!=r['account_sha256']:raise ValueError('account hash changed '+name)
      with np.load(account,allow_pickle=False) as z:out={field:z[field].copy() for field in z.files}
      with np.load(forecast,allow_pickle=False) as z:p=z[pn].copy()
      replay_bridge.validate(key,E.t,E.b,p,grid,exact,out)
      i=(42,43,44).index(e);j=(42,43,44).index(g);a=('A','N').index(arm)
      if not np.array_equal(out['daily'],cube[parts[fold-1],i,j,0,a]) or not np.array_equal(out['extrema'],ext[fold-1,i,j,0,a]):raise ValueError('4B cube exact mismatch '+name)
      record={'status':'pass_independent_account_audit','key':name,'source':r['source'],'account_sha256':r['account_sha256'],'forecast_commit_sha256':r['forecast_commit_sha256'],'forecast_parity_sha256':sha(parity),'daily_rows':len(out['daily'])}
      path=target/(name+'.json');data=(json.dumps(record,sort_keys=True)+'\n').encode()
      if path.exists():
       if path.read_bytes()!=data:raise ValueError('account audit receipt changed '+name)
      else:
       fd,tmp=tempfile.mkstemp(dir=target,prefix='.pending-')
       try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.link(tmp,path)
       finally:os.unlink(tmp)
      done.append(name);print(json.dumps({'stage':'inherited_account_audit','verified':len(done),'total':54,'key':name}),flush=True)
   # Release the caller's annual-grid reference before Parent.market switches
   # folds, so the prior and next multi-gigabyte grids cannot overlap.
   del grid
  if set(done)!=set(records):raise ValueError('inherited account inventory incomplete')
 finally:sys.path.remove(str(src))
