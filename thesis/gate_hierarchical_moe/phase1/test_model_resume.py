import tempfile,torch
from pathlib import Path
from phase1_models import Head,fit_resumable

def loss(m,c,t,z,y):return torch.nn.functional.binary_cross_entropy_with_logits(m(c,t,z),y)
torch.set_num_threads(1);torch.manual_seed(7);c=torch.randn(64,3);t=torch.randn(64,1);z=torch.randn(64,1);y=(t>0).float();data=(c,t,z,y)
torch.manual_seed(5);a=Head('breakout');init={k:v.clone() for k,v in a.state_dict().items()};b=Head('breakout');b.load_state_dict(init)
with tempfile.TemporaryDirectory() as d:
 p=Path(d);fit_resumable(a,data,data,loss,p/'a.pt',fingerprint='x',epochs=4,patience=10,batch=16)
 fit_resumable(b,data,data,loss,p/'b.pt',fingerprint='x',epochs=2,patience=10,batch=16);fit_resumable(b,data,data,loss,p/'b.pt',fingerprint='x',epochs=4,patience=10,batch=16)
 assert all(torch.equal(a.state_dict()[k],b.state_dict()[k]) for k in a.state_dict())
 try:fit_resumable(b,data,data,loss,p/'b.pt',fingerprint='wrong',epochs=4)
 except ValueError:pass
 else:raise AssertionError('fingerprint unchecked')
 print('PASS epoch-boundary resume exact; mismatch rejected')
