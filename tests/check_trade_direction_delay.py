"""Reload selected forecast and independently reconstruct one-bar stale inputs."""
import sys
sys.path.insert(0,'src')
import json
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,STEP
from historical_extensions import make_model

def main():
 root=Path('runs/trade_direction');fold='2025-07-01';seed=11;name='nonlinear';prefix=f'{fold}_{seed}_direction_{name}';sel=json.loads((root/f'{prefix}_selection.json').read_text());c=torch.load(root/f"{prefix}_{sel['lr']}_best.pt",map_location='cpu',weights_only=False);d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));flow=pd.concat([pd.read_parquet(root/p[0].name) for p in paths]);d=d.merge(flow,on='t',how='left',validate='one_to_one',sort=False);x,_=features(d,336);f=pd.read_parquet(root/f'{prefix}_forecasts.parquet');t=d.t.to_numpy('int64');ix=np.searchsorted(t,f.t.to_numpy('int64'));ix=ix[np.linspace(100,len(ix)-100,12,dtype=int)];assert (t[ix]-t[ix-1]==STEP).all();gate=d.gate_direction.to_numpy();okx=d.okx_direction.to_numpy();
 # Gate fields stay current; each OKX field, including direction, comes from the previous observation.
 z=np.column_stack([x[ix,:8],gate[ix],x[ix-1,8:],okx[ix-1]]).astype('float32');z[:,9]=d.omid.to_numpy()[ix-1]-d.mid.to_numpy()[ix];z[:,14]=(t[ix]-d.obook_us.to_numpy()[ix-1])/1e6;net=make_model(name,18,9);net.load_state_dict(c['model']);net.eval()
 with torch.no_grad():pred=net(torch.tensor(np.clip((z-c['mean'])/c['std'],-20,20))).reshape(-1).numpy()
 saved=f.set_index('t').loc[t[ix],'delayed_prediction'].to_numpy();np.testing.assert_allclose(pred,saved,rtol=1e-5,atol=2e-5);print('12 independently reconstructed one-bar-delay forecasts match saved checkpoint, including prior OKX direction and current Gate')
if __name__=='__main__':main()
