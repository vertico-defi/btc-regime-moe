"""Bind frozen Phase 2 stream keys to verified original clocks and thresholds."""
import hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd
from decision_stream import ARMS,verify_joint
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';E=ROOT/'experiments/gate_hierarchical_moe_phase1e_20261219T191902Z';STOP=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()

def load_stream(fold,seed,arm,*,hi=None):
 if fold not in (1,2,3) or seed not in (42,43,44) or arm not in ARMS:raise ValueError('invalid phase 2 key')
 meta=json.loads((P/'review/E_stream_verification.json').read_text());config=P/'E_STREAM_CONFIG.json'
 if meta['status']!='pass' or sha(config)!=meta['config_sha256']:raise ValueError('stream configuration integrity')
 spec=json.loads(config.read_text());records=[r for r in meta['records'] if (r['fold'],r['seed'])==(fold,seed)]
 if len(records)!=1:raise ValueError('stream receipt key')
 stream_path=P/f'data/fold{fold}_seed{seed}_streams.npz'
 if sha(stream_path)!=records[0]['stream_sha256']:raise ValueError('stream checksum')
 split=A/'split_manifest.json';head=json.loads((P/'HEAD_FIT_CONFIG.json').read_text())
 if sha(split)!=head['dependencies']['split_sha256']:raise ValueError('split checksum')
 year=json.loads(split.read_text())['folds'][fold-1]['E'];lo,end=[int(pd.Timestamp(x).timestamp()*1000) for x in year]
 if not (lo<end<=STOP) or (hi is not None and not(lo<hi<=end)):raise ValueError('stream time bound')
 until=end if hi is None else int(hi);bp=E/f'data/fold{fold}_seed{seed}_breakout.npz'
 if sha(bp)!=spec['breakout_files'][f'{fold}_{seed}']:raise ValueError('original breakout checksum')
 trans=A/f'runs/phase1/fold{fold}_seed{seed}/transforms.json'
 if sha(trans)!=head['dependencies']['transform_hashes'][f'fold{fold}_seed{seed}']:raise ValueError('transform checksum')
 cutoff=float(json.loads(trans.read_text())['training_hit_prevalence'])
 if not (0<cutoff<1):raise ValueError('invalid frozen threshold')
 with np.load(stream_path,allow_pickle=False) as z,np.load(bp,allow_pickle=False) as b:
  keys={'timestamp','B','group','I','D','N_weight'}|{f'p_{a}' for a in ARMS}
  if set(z.files)!=keys or not np.array_equal(z['timestamp'],b['timestamp']) or not np.array_equal(z['B'],b['calibrated'].astype(np.float64)):raise ValueError('stream identity mismatch')
  t=z['timestamp'];n=int(np.searchsorted(t,until));t=t[:n];B=z['B'][:n];p=z[f'p_{arm}'][:n];groups=z['group'][:n]
  if not len(t) or t.dtype!=np.int64 or t[0]<lo or t[-1]>=until or not np.all(np.diff(t)>0) or not np.isin(groups,range(5)).all():raise ValueError('invalid stream clock')
  verify_joint(B,p)
  return {'timestamp':t.copy(),'B':B.copy(),'direction':p.copy(),'group':groups.copy(),'cutoff':cutoff,'lo':lo,'hi':until,'guard_end':end,'stream_sha256':records[0]['stream_sha256']}
