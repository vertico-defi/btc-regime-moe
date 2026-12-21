import tempfile,numpy as np,pandas as pd,torch
from integration_training import run_fold
torch.set_num_threads(1);rng=np.random.default_rng(42);n=1000;ts=np.arange(n)*60000
frame=pd.DataFrame({'decision_utc_ms':ts,'eligible_at_t':1,'label_observed':1,'outcome':rng.integers(0,3,n)})
split={'P':(0,100*60000),'A':(100*60000,450*60000),'B':(450*60000,700*60000),'C':(700*60000,850*60000),'E':(850*60000,1000*60000)}
with tempfile.TemporaryDirectory() as d:
 result=run_fold(frame,rng.normal(size=(n,3)),rng.normal(size=n),rng.normal(size=n),split,42,d,epochs=1)
 q=np.load(d+'/predictions_e.npz');assert q['directions'].shape==(150,7);assert len(result['heads'])==4 and len(result['gates'])==3
print('PASS synthetic fold integration')
