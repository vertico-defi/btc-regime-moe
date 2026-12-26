"""Authenticate and independently validate the 18 inherited OP/OL accounts."""
import gc,hashlib,json,os,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
import replay5b
from registry5b import Key
from context5b import Context
ctx=Context();P4A=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';P4B=ROOT.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z';SRC=P4B/'phase4b_runner/src'
def sha(p):
 if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe/missing input '+str(p))
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(p.read_text())
def put(path,value):
 data=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode();fd,tmp=tempfile.mkstemp(prefix='.legacy-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.link(tmp,path)
 finally:Path(tmp).unlink(missing_ok=True)
def main():
 p=P4B/'CODE_MANIFEST.json'
 if sha(p)!='db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5':raise ValueError('4B manifest identity')
 manifest=read(p)
 for name in ('context4b.py','gate_bridge.py','input_bridge.py','kernels4b.py','cross_keys.py','replay_bridge.py'):
  if sha(SRC/name)!=manifest['src/'+name]:raise ValueError('parent source changed '+name)
 scpath=P4A/'SCIENCE_COMPLETE.json'
 if sha(scpath)!='22d7f120d46affa5bc3974d34709fa374d1f5cf8e4cfc15ab6364fa6c23fbda0':raise ValueError('4A science identity')
 science=read(scpath);outdir=ROOT/'receipts/legacy';outdir.mkdir(mode=0o700,parents=True,exist_ok=True)
 sys.path.insert(0,str(SRC))
 try:
  import context4b,cross_keys
  if Path(context4b.__file__).resolve()!=SRC/'context4b.py' or Path(cross_keys.__file__).resolve()!=SRC/'cross_keys.py':raise ValueError('wrong parent module')
  parent=context4b.Parent(ROOT,ctx.guard);allrows=[]
  for fold in (1,2,3):
   pending=[]
   for seed in (42,43,44):
    for policy in ('OP','OL'):
     key=Key(fold,seed,policy);receipt=outdir/(key.name+'.json')
     if receipt.exists():
      old=read(receipt);p=P4A/'cells'/f'fold{fold}_seed{seed}'/'accounts'/('X1_F_p20' if policy=='OP' else 'X3_F_p20')
      if old.get('status')!='pass_inherited_account_audit' or old.get('key')!=key.name or sha(p/'COMMIT.json')!=old['account_commit_sha256'] or sha(p/'account.npz')!=old['account_sha256']:raise ValueError('existing inherited receipt changed '+key.name)
      allrows.append(old)
     else:pending.append(key)
   if not pending:continue
   if not ctx.guard():raise RuntimeError('lost resource guard')
   grid,identity,hashes,exact,_=parent.market(fold)
   for seed in (42,43,44):
    keys=[k for k in pending if k.seed==seed]
    if not keys:continue
    oldkey=cross_keys.Key(fold,seed,seed,'X1','A');E=parent.evaluation(oldkey);stem=f'fold{fold}_seed{seed}';fdir=P4A/'forecasts'/stem;fm=fdir/'COMMIT.json';cell=P4A/'cells'/stem;cellmarker=cell/'COMMIT.json'
    if sha(fm)!=science['files'][f'forecasts/{stem}/COMMIT.json'] or sha(cellmarker)!=science['files'][f'cells/{stem}/COMMIT.json']:raise ValueError('parent cell/forecast commit')
    meta=read(fm);cellmeta=read(cellmarker);forecast=fdir/'E.npz'
    if sha(forecast)!=meta['E_sha256'] or meta['E_labels_accessed'] is not False:raise ValueError('parent forecast source')
    with np.load(forecast,allow_pickle=False) as z:
     t=z['timestamp'];b=z['B'];b1=z['P_B1'];b3=z['P_B3'];p1=z['p_X1_F'];p3=z['p_X3_F']
    if not np.array_equal(t,E.t) or not np.array_equal(b,E.b) or not np.array_equal(b1,E.P) or not np.array_equal(np.sum(b1*.25,axis=1),p1) or not np.array_equal(np.sum(b3*.25,axis=1),p3):raise ValueError('legacy fixed forecast parity')
    for key in keys:
     if not ctx.guard():raise RuntimeError('lost resource guard')
     label='X1' if key.policy=='OP' else 'X3';path=cell/'accounts'/f'{label}_F_p20';marker=path/'COMMIT.json';m=read(marker);spec=m['spec'];a=path/'account.npz'
     if sha(marker)!=cellmeta['accounts'][f'{label}|F|p20'] or sha(a)!=m['sha256'] or spec['forecast_sha256']!=meta['E_sha256'] or spec['grid_month_hashes']!=hashes or spec['grid_source_identity']!=list(identity):raise ValueError('legacy account provenance '+key.name)
     with np.load(a,allow_pickle=False) as z:account={n:z[n].copy() for n in z.files}
     replay5b.verify_parent(key,t,b,p1 if key.policy=='OP' else p3,grid,exact,account,spec,m)
     obj={'status':'pass_inherited_account_audit','key':key.name,'parent_cell_sha256':sha(cellmarker),'forecast_commit_sha256':sha(fm),'account_commit_sha256':sha(marker),'account_sha256':sha(a),'no_replay_executed':True};put(outdir/(key.name+'.json'),obj);allrows.append(obj);print(json.dumps({'stage':'legacy_account_audit','fold':fold,'seed':seed,'policy':key.policy,'verified_total':len(allrows),'total':18}),flush=True)
   parent.grid_cache=None;del grid;gc.collect()
 finally:sys.path.remove(str(SRC))
 if len(allrows)!=18 or len({x['key'] for x in allrows})!=18:raise ValueError('legacy inventory')
 result={'status':'pass_18_inherited_accounts','accounts':18,'receipts':{x['key']:sha(outdir/(x['key']+'.json')) for x in sorted(allrows,key=lambda v:v['key'])},'no_replays_executed':True};p=ROOT/'receipts/legacy_accounts.json'
 if p.exists():
  if read(p)!=result:raise ValueError('legacy summary changed')
 else:put(p,result)
 print(json.dumps({'stage':'legacy_account_audit','status':result['status'],'accounts':18}),flush=True)
if __name__=='__main__':main()
