"""Guarded isolated validation of the candidate compiled HMM kernel."""
import hashlib,itertools,json,os,subprocess
from pathlib import Path
import numpy as np
import hmm5a

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('kernel validation requires resource guard')
 source=root/'phase5a_runner/src/hmm_kernel5a.c';out=root/'tmp/hmm_kernel5a_test.so'
 if out.is_symlink():raise ValueError('unsafe kernel output')
 subprocess.run(['cc','-std=c11','-O2','-fPIC','-shared','-fno-fast-math','-ffp-contract=off',str(source),'-o',str(out),'-lm'],check=True)
 protocol=(root/'PROTOCOL.md').read_text();appendix=protocol.split('## Appendix A.',1)[1].split('```python',1)[1].split('```',1)[0];ref={};exec(compile(appendix,'authenticated protocol Appendix A','exec'),ref)
 rng=np.random.default_rng(128);t=np.r_[np.arange(80),np.arange(83,137)].astype(np.int64)*60000;z=rng.normal(size=(len(t),2));summary=[]
 for start in range(3):
  theta=hmm5a.initial(start);expected=ref['init'](start)
  for a,b in zip(theta,expected):np.testing.assert_array_equal(a,b)
  q,s,res=hmm5a.forward(t,z,theta,out);qr,sr,rr=ref['forward'](t,z,theta)
  np.testing.assert_array_equal(res,rr);np.testing.assert_allclose(q,qr,rtol=0,atol=1e-10);np.testing.assert_allclose(s,sr,rtol=0,atol=1e-10)
  # Enumerate every latent path on an independent four-row contiguous prefix.
  pi,P,mu,var=theta;zt=z[:4];em=np.exp(-.5*(np.log(2*np.pi*var)[None,:,:]+(zt[:,None,:]-mu[None,:,:])**2/var[None,:,:]).sum(axis=2));exact=[];density=[]
  for length in range(1,5):
   mass=np.zeros(6)
   for path in itertools.product(range(6),repeat=length):
    weight=pi[path[0]]*em[0,path[0]]
    for j in range(1,length):weight*=P[path[j-1],path[j]]*em[j,path[j]]
    mass[path[-1]]+=weight
   density.append(float(mass.sum()));exact.append(mass/mass.sum())
  np.testing.assert_allclose(q[:4],np.asarray(exact),rtol=0,atol=1e-12);np.testing.assert_allclose(np.cumsum(s[:4]),np.log(density),rtol=0,atol=1e-12)
  q1,s1,r1=hmm5a.forward(t[:47],z[:47],theta,out);q2,s2,r2=hmm5a.forward(t[47:],z[47:],theta,out,previous=q1[-1],last_timestamp=int(t[46]));np.testing.assert_array_equal(np.r_[q1,q2],q);np.testing.assert_array_equal(np.r_[s1,s2],s);np.testing.assert_array_equal(np.r_[r1,r2],res)
  a=hmm5a.em_step(t,z,theta,out);b=ref['em_step'](t,z,theta)
  for x,y in zip(a,b):np.testing.assert_allclose(x,y,rtol=0,atol=1e-10)
  if hmm5a.objective(t,z,a,out)<hmm5a.objective(t,z,theta,out)-1e-9:raise AssertionError('EM objective decreased')
  changed=z.copy();changed[80:]+=100.;q2,_,_=hmm5a.forward(t,changed,theta,out);np.testing.assert_array_equal(q[:80],q2[:80])
  perm=np.array([5,2,1,4,0,3]);pi,P,mu,var=theta;qp,sp,_=hmm5a.forward(t,z,(pi[perm],P[np.ix_(perm,perm)],mu[perm],var[perm]),out);np.testing.assert_allclose(qp,q[:,perm],rtol=0,atol=1e-12);np.testing.assert_allclose(sp,s,rtol=0,atol=1e-12)
  summary.append({'start':start,'max_q_error':float(np.max(np.abs(q-qr))),'max_score_error':float(np.max(np.abs(s-sr)))})
 for bad in (np.array([0,0],dtype=np.int64),np.array([1,60000],dtype=np.int64)):
  try:hmm5a.forward(bad,np.zeros((2,2)),hmm5a.initial(0),out)
  except ValueError:pass
  else:raise AssertionError('bad clock accepted')
 result={'status':'pass_kernel_fixture_only','source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'test_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'exact_path_enumeration':True,'build_flags':['-std=c11','-O2','-fPIC','-shared','-fno-fast-math','-ffp-contract=off'],'cases':summary,'limitations':'not a complete rehearsal, no real-data or recovery verification'}
 path=root/'receipts/kernel_fixture.json';payload=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
 if path.exists() and path.read_bytes()!=payload:raise ValueError('existing kernel fixture receipt differs')
 if not path.exists():
  fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,'wb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
 print(json.dumps(result,sort_keys=True),flush=True)
