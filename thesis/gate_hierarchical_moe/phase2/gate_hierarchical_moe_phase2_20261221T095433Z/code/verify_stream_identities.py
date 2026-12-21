"""Verify neutral-head algebra on frozen streams, without outcomes or returns."""
import json,hashlib
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent.parent

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 meta=json.loads((P/'review/E_stream_verification.json').read_text());assert meta['status']=='pass' and meta['config_sha256']==sha(P/'E_STREAM_CONFIG.json');out=[]
 for row in meta['records']:
  f,s=row['fold'],row['seed'];p=P/f'data/fold{f}_seed{s}_streams.npz';assert sha(p)==row['stream_sha256']
  with np.load(p,allow_pickle=False) as z:
   m=z['p_M'];t=z['p_T'];n=z['p_N'];n0=z['p_N0'];a=z['p_A'];a0=z['p_A0'];w=z['N_weight'];assert np.all(m==.5) and np.array_equal(n,n0) and np.array_equal(a,a0);assert np.all((n-.5)*(t-.5)>=0) and np.allclose(n,.5+w*(t-.5),atol=2e-16,rtol=0);assert np.isin(z['group'],[0,3]).all()
  out.append({'fold':f,'seed':s,'rows':row['rows'],'neutral_head_exact':True,'N_equals_N0':True,'A_equals_A0':True,'no_opposite_direction':True})
 assert len(out)==9;(P/'review/stream_identity_verification.json').write_text(json.dumps({'status':'pass','E_outcomes_accessed':False,'performance_inspected':False,'records':out},indent=2)+'\n');print('STREAM_IDENTITIES_VERIFIED',len(out),flush=True)
if __name__=='__main__':main()
