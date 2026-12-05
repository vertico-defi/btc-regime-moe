"""Reload best neural-expert checkpoint and exercise the latest optimizer state."""
import sys
sys.path.insert(0,'src')
import json,random
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features
from neural_experts import model

def main():
 root=Path('runs/neural_experts');prefix='2025-07-01_11_two';sel=json.loads((root/f'{prefix}_selection.json').read_text());best=torch.load(root/f"{prefix}_{sel['lr']}_best.pt",map_location='cpu',weights_only=False);latest=torch.load(root/f"{prefix}_{sel['lr']}_latest.pt",map_location='cpu',weights_only=False);d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));flow=pd.concat([pd.read_parquet(Path('runs/trade_direction')/p[0].name) for p in paths]);d=d.merge(flow,on='t',how='left',validate='one_to_one',sort=False);x,_=features(d,336);z=np.column_stack([x[:,:8],d.gate_direction,x[:,8:],d.okx_direction]);f=pd.read_parquet(root/f'{prefix}_forecasts.parquet');t=d.t.to_numpy('int64');p=np.searchsorted(t,f.t.to_numpy('int64'));p=p[np.linspace(50,len(p)-50,12,dtype=int)];batch=torch.tensor(np.clip((z[p]-best['mean'])/best['std'],-20,20).astype('float32'));net=model('two');net.load_state_dict(best['model']);net.eval()
 with torch.no_grad():pred=net(batch).reshape(-1).numpy()
 np.testing.assert_allclose(pred,f.set_index('t').loc[t[p],'current_prediction'].to_numpy(),rtol=1e-5,atol=2e-5);net.load_state_dict(latest['model']);optimizer=torch.optim.Adam(net.parameters(),lr=sel['lr']);optimizer.load_state_dict(latest['optimizer']);np.random.set_state(latest['numpy_rng']);random.setstate(latest['python_rng']);torch.set_rng_state(latest['torch_rng']);optimizer.zero_grad();loss=net(batch).square().mean();loss.backward();optimizer.step();assert torch.isfinite(loss) and latest['epoch']>0;print('12 forecast reloads match; latest optimizer and random state restored and training step succeeded')
if __name__=='__main__':main()
