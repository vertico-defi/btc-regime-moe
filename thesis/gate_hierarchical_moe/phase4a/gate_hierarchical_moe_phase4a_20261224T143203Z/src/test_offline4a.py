import json,os,shutil,subprocess,tempfile,unittest
from pathlib import Path
import numpy as np
from inputs4a import ROOT,EX
from registry4a import CONDITIONS,ARMS,SCREENS,canonical,contrasts
from inference4a import KEYS
from metrics4a import economics
from test_report4a import diagnostics_fixture,extra_fixture
from sensitivity4a import summarize

@unittest.skipUnless(os.environ.get('PHASE4A_OFFLINE_TEST')=='1','full isolated offline fixture is explicitly selected')
class OfflineFixture(unittest.TestCase):
 def test_synthetic_independent_reconstruction(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-offline-') as name:
   root=Path(name);(root/'numeric').mkdir();(root/'review/tables').mkdir(parents=True);(root/'review/diagnostics').mkdir();(root/'phase4a_runner').mkdir();shutil.copytree(ROOT/'phase4a_runner/src',root/'phase4a_runner/src');shutil.copy(ROOT/'phase4a_runner/src/offline_verify4a.py',root/'offline_verify4a.py')
   base=np.arange(1096,dtype=float);daily=np.stack([np.sin(base/5)*.001+(i+1)*.00005 for i in range(3)],axis=1)[:,:,None];daily=np.repeat(daily,22,axis=2);dates=(np.datetime64('2023-01-01')+np.arange(1096)).astype('datetime64[D]').astype(str)
   ex=[];offset=0
   for n in (365,366,365):
    wealth=np.cumprod(1+daily[offset:offset+n],axis=0);low=np.minimum(1,wealth.min(axis=0));high=np.maximum(1,wealth.max(axis=0));dd=(1-wealth/np.maximum(1,np.maximum.accumulate(wealth,axis=0))).max(axis=0);ex.append(np.stack((low,high,wealth[-1],dd,np.full((3,22),2.)),axis=-1));offset+=n
   ext=np.stack(ex);np.savez_compressed(root/'numeric/canonical.npz',daily=daily,extrema=ext,keys=np.array(['|'.join(k) for k in KEYS]),dates=dates,valid=np.ones(daily.shape,bool))
   policies=[(c,a,s) for c in CONDITIONS for a in ARMS for s in SCREENS];lookup={k:i for i,k in enumerate(KEYS)};annual=[];linked=[];slice_2425=[]
   for si,seed in enumerate((42,43,44)):
    parts=[];exts=[];off=0
    for yi,(year,n) in enumerate(zip((2023,2024,2025),(365,366,365))):
     x=daily[off:off+n,si,:].T;e=ext[yi,si];off+=n;parts.append(x);exts.append(e);m=economics([x],[e])
     for c,a,s in policies:
      j=lookup[canonical(c,a,s)];annual.append({'year':year,'seed':seed,'condition':c,'arm':a,'screen':s,**{k:float(m[k][j]) for k in ('gross_return','sharpe','max_drawdown','turnover')}})
    m=economics(parts,exts);short=economics(parts[1:],exts[1:])
    for c,a,s in policies:
     j=lookup[canonical(c,a,s)];linked.append({'seed':seed,'condition':c,'arm':a,'screen':s,**{k:float(m[k][j]) for k in ('gross_return','sharpe','max_drawdown','turnover')}})
     slice_2425.append({'seed':seed,'condition':c,'arm':a,'screen':s,**{k:float(short[k][j]) for k in ('gross_return','sharpe','max_drawdown','turnover')}})
   intervals=[{'screen':s,'contrast':k,'block_days':width,'estimate':0.,'lower':0.,'upper':0.,'valid':5000,'undefined':0} for s in SCREENS for k in contrasts(s) for width in (7,3,14)]
   for fn,obj in [('annual.json',annual),('linked.json',linked),('intervals.json',intervals),('sensitivity.json',summarize(daily)),('slice_2024_2025.json',slice_2425)]: (root/'review/tables'/fn).write_text(json.dumps(obj))
   extra_fixture(root)
   for fold in (1,2,3):
    for seed in (42,43,44):
     d=diagnostics_fixture(fold,seed);(root/f'review/diagnostics/fold{fold}_seed{seed}.json').write_text(json.dumps(d))
   (root/'review/standalone.tex').write_text('\\documentclass{article}\n\\usepackage{graphicx}\n\\begin{document}\n\\includegraphics[width=\\linewidth]{figures/coverage.pdf}\n\\end{document}\n')
   for p in ('_venv','_home','_tmp'):(root/p).mkdir()
   venv=EX/'macrohft_benchmark/.venv311';workspace=ROOT.parent.parent;parent=os.readlink('/proc/self/ns/net')
   args=['bwrap','--ro-bind','/','/','--bind',name,'/tmp','--ro-bind',str(venv),'/tmp/_venv','--tmpfs',str(workspace),'--unshare-net','--chdir','/tmp','--setenv','HOME','/tmp/_home','--setenv','TMPDIR','/tmp/_tmp','--setenv','MPLCONFIGDIR','/tmp/_tmp/mpl','--setenv','OPENBLAS_NUM_THREADS','1','--setenv','OMP_NUM_THREADS','1','--setenv','PHASE4A_PARENT_NETNS',parent,'--','/tmp/_venv/bin/python','-I','-B','/tmp/offline_verify4a.py']
   p=subprocess.run(args,capture_output=True,text=True,timeout=600)
   self.assertEqual(p.returncode,0,p.stderr[-3000:]);result=json.loads(p.stdout.strip().splitlines()[-1]);self.assertEqual((result['canonical_daily'],result['contrasts'],result['intervals']),(72336,44,132));self.assertTrue(result['network_isolated'])
