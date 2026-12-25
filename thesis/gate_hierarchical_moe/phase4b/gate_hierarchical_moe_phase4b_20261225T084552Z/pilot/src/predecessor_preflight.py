"""Read-only Phase 4A archive, receipt and diagonal account authentication."""
import hashlib,io,json,os,stat,sys,zipfile
from pathlib import Path,PurePosixPath
import numpy as np
R=Path(__file__).resolve().parents[2]; P=R.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'
D='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37'
PINS={'DESIGN_FROZEN.json':D,'CODE_MANIFEST.json':'ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5','CONFIG_FROZEN.json':'c54144ed90be3af691d48415a28f912e6c9514abb6af485dfa514b0d1ca25142','pilot/INTEGRATED_VERIFIED.json':'60846cad57921a80c20d2ac78a27115160a0593a463453f6c84fb29f51fd8b97','x0_amendment_seal.json':'32079adbbefa22fbc4d2fbbc763d358f0d7a2593d69cbf9e28efa29da3b8dad7','phase4a_feature_expansion_review_small.zip':'287fe175140c54f8f088d4e9c8008ab8472b723b9c547ff644f1d8aa2ccff3cf','review/tables/intervals.json':'fb78385887d86ceb27cabe184523da4579fb888cb0a11e7c2988ccddfbf3377f'}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def ensure(x,msg):
 if not x:raise ValueError(msg)
def read(p):return json.loads(p.read_bytes())
def run():
 ensure(os.environ.get('PHASE4A_GUARD_PID'),'guard required')
 ensure(sha(R/'PROTOCOL.md')=='cd1f4fa0808d5d5cd03ec47d8f9def6758f9be8e323335086522558494e23e0c','protocol')
 for name,h in PINS.items():ensure(sha(P/name)==h,'pin '+name)
 science=read(P/'SCIENCE_COMPLETE.json');archive=read(P/'ARCHIVE_VERIFIED.json')
 ensure(science['status']=='pass' and archive['status']=='pass' and archive['science_sha256']==sha(P/'SCIENCE_COMPLETE.json'),'predecessor receipts')
 for name,h in science['files'].items():ensure(sha(P/name)==h,'science artifact '+name)
 manifest=read(P/'CODE_MANIFEST.json')
 for name,h in manifest.items():ensure(sha(P/'phase4a_runner'/name)==h,'code '+name)
 zp=P/'phase4a_feature_expansion_review_small.zip';ensure(zp.stat().st_size==1703888,'archive size')
 with zipfile.ZipFile(zp) as z:
  entries=z.infolist();names=[x.filename for x in entries]
  ensure(len(names)==173 and len(names)==len(set(names)) and z.testzip() is None,'zip inventory/CRC')
  for x in entries:
   q=PurePosixPath(x.filename);ensure(not q.is_absolute() and '..' not in q.parts and not stat.S_ISLNK(x.external_attr>>16) and x.file_size<50_000_000,'unsafe ZIP member')
  m=json.loads(z.read('MANIFEST.json'));ensure(len(m)==172 and set(names)=={'MANIFEST.json'}|{x['path'] for x in m},'manifest inventory')
  for x in m:
   b=z.read(x['path']);ensure(len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],'archive member '+x['path'])
  raw=z.read('numeric/canonical.npz');ensure(hashlib.sha256(raw).hexdigest()=='396c74f0bdc269552a8d9df80ddb2e7b7c240de88a4bc4de0fafd21f74edfc0f','numeric pin')
  with np.load(io.BytesIO(raw),allow_pickle=False) as n:
   daily=n['daily']; keys=list(n['keys']);dates=n['dates'];valid=n['valid']
   ensure(daily.shape==(1096,3,22) and np.isfinite(daily).all() and valid.all() and len(set(keys))==22,'numeric schema')
   dates=dates.copy();daily=daily.copy()
 refs=[];offsets=[0,365,731,1096]
 for fold in (1,2,3):
  for si,seed in enumerate((42,43,44)):
   base=P/f'cells/fold{fold}_seed{seed}';cp=base/'COMMIT.json';cell=read(cp)
   ensure(sha(cp)==science['files'][str(cp.relative_to(P))] and cell['status']=='pass' and cell['pilot'] is False and cell['design_sha256']==D,'cell commit')
   ensure(sha(base/'economics.npz')==cell['economics_sha256'],'economics')
   for cond in ('X1','X2'):
    for arm in ('A','N'):
     key=f'{cond}|{arm}|p20';d=base/'accounts'/f'{cond}_{arm}_p20';c=d/'COMMIT.json';v=read(c)
     ensure(sha(c)==cell['accounts'][key] and v['status']=='pass' and v['pilot'] is False and v['spec']['design_sha256']==D and sha(d/'account.npz')==v['sha256'],'account '+key)
     with np.load(d/'account.npz',allow_pickle=False) as a:
      ensure(np.array_equal(a['daily'],daily[offsets[fold-1]:offsets[fold],si,keys.index(key)]),'daily '+key)
     refs.append({'fold':fold,'seed':seed,'condition':cond,'arm':arm,'commit_sha256':sha(c),'account_sha256':v['sha256']})
 print('verified diagonal account byte hashes and daily equality:',len(refs),flush=True)
 # Positive control: same generator calls, year-block grouping and fixed fitted paths.
 a=np.stack([daily[:,:,keys.index(k)] for k in ('X1|A|p20','X1|N|p20','X2|A|p20','X2|N|p20')],axis=-1)
 def statistic(v,axis):
  s=np.sqrt(365)*np.mean(v,axis=axis)/np.std(v,axis=axis,ddof=1)
  return (s[...,3]-s[...,2]-s[...,1]+s[...,0]).mean(axis=-1)
 point=float(statistic(a,0));out=[]
 expected={7:(.05000148515053507,.4297207195524666),3:(.030255923256195687,.43221980934921456),14:(.0711238086649926,.4173399510374167)}
 for L in (7,3,14):
  rng=np.random.default_rng(20261219);groups=[]
  for _ in range(50):
   idx=[];off=0
   for n in (365,366,365):
    start=rng.integers(0,n-L+1,size=(100,(n+L-1)//L));idx.append(off+(start[...,None]+np.arange(L)).reshape(100,-1)[:,:n]);off+=n
   groups.append(statistic(a[np.concatenate(idx,axis=1)],1))
  v=np.concatenate(groups);ci=np.quantile(v,[.025,.975],method='linear')
  ensure(len(v)==5000 and np.isfinite(v).all() and abs(point-.23184751903258757)<1e-10 and np.max(np.abs(ci-expected[L]))<1e-10,'diagonal positive control '+str(L))
  out.append({'block_days':L,'estimate':point,'lower':float(ci[0]),'upper':float(ci[1]),'valid':len(v)})
  print('positive control',out[-1],flush=True)
 result={'status':'pass_partial_predecessor_authentication','scope':'archive, predecessor receipt files and 36 diagonal account hashes/daily values; full replay, model parity, temporal and source verification remain','archive_sha256':PINS[zp.name],'design_sha256':D,'code_files_verified':len(manifest),'account_refs':refs,'positive_control':out}
 dest=R/'receipts/predecessor_partial.json';tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(result,sort_keys=True)+'\n');os.replace(tmp,dest)
if __name__=='__main__':run()
