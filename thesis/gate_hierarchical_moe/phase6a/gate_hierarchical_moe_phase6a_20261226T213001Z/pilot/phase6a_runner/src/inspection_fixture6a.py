"""Commit a tiny, clearly synthetic P-versus-G inspection fixture."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import core6a,guard_identity6a
if not guard_identity6a.guarded():raise RuntimeError('verified resource guard required')
x=np.repeat(np.array([[.4],[.4],[-.4],[-.2]]),6,axis=1);q=np.zeros((4,6));q[0,0]=q[1,1]=q[2,0]=q[3,0]=1;g=np.ones((6,6))*2;g[:,1]=0;heads,p=core6a.predict(x,q,g);_,base=core6a.global_heads(x,np.ones(6),np.ones(6));call=lambda z:np.where(z>=.55,1,np.where(z<=.45,-1,0));left=call(p);right=call(base);available=np.array([True,True,False,True]);rows=[]
for i in range(len(x)):
 events=['all'];
 if left[i]!=right[i]:events.append('changed-call')
 if left[i]==0 and right[i]!=0:events.append('veto')
 if left[i]!=0 and not available[i]:events.append('blocked')
 if left[i]!=0 and available[i]:events.append('entry')
 if left[i]==0:events.append('abstention')
 rows.append({'timestamp_ms':1704067200000+i*60000,'events':events,'signal':x[i].tolist(),'state_probability':q[i].tolist(),'P_probability':float(p[i]),'G_probability':float(base[i]),'P_call':int(left[i]),'G_call':int(right[i]),'available':bool(available[i]),'scope':'synthetic_only'})
basepath=ROOT/'tmp/synthetic_inspection';basepath.mkdir(mode=0o700,parents=True,exist_ok=True);data=(json.dumps({'scope':'synthetic_only','rows':rows},sort_keys=True,separators=(',',':'))+'\n').encode();target=basepath/'case.json'
for path,content in ((target,data),(basepath/'COMMIT.json',(json.dumps({'scope':'synthetic_only','sha256':hashlib.sha256(data).hexdigest()},sort_keys=True)+'\n').encode())):
 if path.exists():
  if path.read_bytes()!=content:raise ValueError('synthetic fixture changed')
 else:
  fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
  with os.fdopen(fd,'wb') as f:f.write(content);f.flush();os.fsync(f.fileno())
print(json.dumps({'status':'synthetic_inspection_fixture_committed','rows':len(rows),'sha256':hashlib.sha256(data).hexdigest()}),flush=True)
