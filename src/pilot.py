"""Provisional single-venue midpoint training smoke test, not a final study."""
import argparse, hashlib, json, os, random, subprocess
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn

class MoE(nn.Module):
    def __init__(self):
        super().__init__()
        self.expert = nn.Linear(5, 2)
        self.gate = nn.Sequential(nn.Linear(5, 12), nn.Tanh(), nn.Linear(12, 3))
    def forward(self, x):
        experts = torch.cat((torch.zeros_like(x[:, :1]), self.expert(x)), dim=1)
        return (experts * self.gate(x).softmax(dim=1)).sum(dim=1)

def prepare(path):
    cols=['bar_close','book_timestamp','book_available_at','book_quality','book_age_ns','bid_price','ask_price','bid_qty','ask_qty','trade_count','volume_btc']
    d=pd.read_parquet(path, columns=cols)
    t=pd.to_datetime(d.bar_close,utc=True)
    def first(col):
        return np.array([v[0] if v is not None and len(v) else np.nan for v in d[col]], dtype=float)
    bid, ask, bq, aq = (first(c) for c in ['bid_price','ask_price','bid_qty','ask_qty'])
    mid=(bid+ask)/2
    valid=(d.book_quality.eq('valid').to_numpy() & (d.book_timestamp<t).to_numpy() & (d.book_available_at<t).to_numpy() & (d.book_age_ns.to_numpy()>0) & (d.book_age_ns.to_numpy()<=30e9) & np.isfinite(mid) & (bid<ask))
    ret=np.r_[np.nan,np.diff(mid)]
    feat=np.column_stack(((ask-bid), (bq-aq)/(bq+aq+1e-10), np.log1p(d.trade_count.to_numpy()), np.log1p(d.volume_btc.to_numpy()), ret))
    # bar i closes at decision t; target i+2 closes at t+60.
    idx=np.arange(1,len(d)-2)
    continuous=((t.diff().dt.total_seconds().to_numpy()==30))
    mask=valid[idx-1]&valid[idx]&valid[idx+1]&valid[idx+2]&continuous[idx]&continuous[idx+1]&continuous[idx+2]&np.isfinite(feat[idx]).all(axis=1)
    idx=idx[mask]
    return feat[idx].astype('float32'), (mid[idx+2]-mid[idx]).astype('float32'), t.iloc[idx].astype(str).to_numpy(), mid[idx]

def main():
    p=argparse.ArgumentParser(); p.add_argument('--gate-month',required=True); p.add_argument('--epochs',type=int,default=5); p.add_argument('--resume'); p.add_argument('--output',default='runs/pilot'); a=p.parse_args()
    torch.set_num_threads(2); random.seed(42); np.random.seed(42); torch.manual_seed(42)
    x,y,t,mid=prepare(a.gate_month)
    # Last 20% validation; purge targets whose horizon reaches validation.
    split=int(len(t)*.8); cutoff=pd.Timestamp(t[split]); train=np.array([pd.Timestamp(v)+pd.Timedelta(seconds=60)<cutoff for v in t]); val=np.arange(len(t))>=split
    if train.sum()==0 or val.sum()==0: raise ValueError('Insufficient eligible data')
    mean=x[train].mean(axis=0); scale=x[train].std(axis=0); scale[scale<1e-6]=1
    source=Path(a.gate_month); manifest={'name':source.name,'bytes':source.stat().st_size,'mtime_ns':source.stat().st_mtime_ns}; digest=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
    model=MoE(); optim=torch.optim.Adam(model.parameters(),lr=.001); start=0; best=float('inf')
    if a.resume:
        ck=torch.load(a.resume,map_location='cpu',weights_only=False)
        if ck['manifest_hash']!=digest: raise ValueError('Source manifest changed')
        model.load_state_dict(ck['model']); optim.load_state_dict(ck['optimizer']); mean=ck['mean']; scale=ck['scale']; start=ck['epoch']; best=ck['best']; torch.set_rng_state(ck['torch_rng']); np.random.set_state(ck['numpy_rng']); random.setstate(ck['python_rng'])
    x=torch.tensor((x-mean)/scale); y=torch.tensor(y); out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    try: commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
    except subprocess.CalledProcessError: commit='uncommitted'
    ti=torch.tensor(np.flatnonzero(train)); vi=torch.tensor(np.flatnonzero(val))
    for epoch in range(start,a.epochs):
        model.train(); order=ti[torch.randperm(len(ti))]
        for b in order.split(4096):
            optim.zero_grad(); loss=(model(x[b])-y[b]).abs().mean(); loss.backward(); optim.step()
        model.eval()
        with torch.no_grad(): pred=model(x[vi]); score=(pred-y[vi]).abs().mean().item(); persistence=y[vi].abs().mean().item()
        best=min(best,score)
        ck=dict(model=model.state_dict(),optimizer=optim.state_dict(),scheduler=None,epoch=epoch+1,best=best,mean=mean,scale=scale,config=vars(a),manifest=manifest,manifest_hash=digest,git_commit=commit,torch_rng=torch.get_rng_state(),numpy_rng=np.random.get_state(),python_rng=random.getstate())
        torch.save(ck,out/'latest.pt')
        if score<=best: torch.save(ck,out/'best.pt')
        print(json.dumps(dict(epoch=epoch+1,training_examples=int(train.sum()),validation_examples=int(val.sum()),validation_mae_usdt=score,persistence_mae_usdt=persistence)),flush=True)
        pd.DataFrame({'decision_utc':t[val], 'midpoint':mid[val], 'actual_change':y[vi].numpy(), 'predicted_change':pred.numpy()}).to_parquet(out/'validation_forecasts.parquet',index=False)
if __name__=='__main__': main()
