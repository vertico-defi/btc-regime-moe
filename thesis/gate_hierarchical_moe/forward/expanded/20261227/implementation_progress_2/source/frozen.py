"""Private, read-only adapters. Cash simulation is enabled only after a 2025 parity check."""
from pathlib import Path
import math, json, hashlib, zipfile
import numpy as np
from experts import Experts, SHA_3A, SHA_3B

P3A="gate_hierarchical_moe_phase3a_20261221T222741Z"
P3B="gate_hierarchical_moe_phase3b_20261222T220651Z"
P2="gate_hierarchical_moe_phase2_20261221T095433Z"
FEATS="a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff"
# Source: Phase 1E frozen config. Verify before deserialisation.
HEAD={
 42:("26301197e63d40bee25025f2ff5f834ac23a988b935d976ff522b81de38505a2","47de35722b2b16409e80228e8af2fe029da3530025a31bdee6ba934214a197a4"),
 43:("f78a21c0c340c8a3f80fcf937e983a9bc06d14779d6ba47db8c28595b87012d2","5b16ee6da6fc708cdf4078e516d695a35fd502b0d1c0304171134b06aa7acca1"),
 44:("48f47c7199b1e9519427cdb9908a6a12cf4b0cceddf022c1d4667fbb4fe63ce0","15b61e3b3b79ed61b5d2ad85dcb7d16d00123bc6e9bb9e9cb437660d3bb344de")}
def require(ok, msg):
    if not ok:
        raise ValueError(msg)
def verify(path,h):
    with open(path,"rb") as stream:
        require(hashlib.file_digest(stream,"sha256").hexdigest()==h,f"Unexpected hash: {path}")
def features(prices):
    """Minute endpoints with their history validity checked by the grid."""
    a=np.asarray(prices,dtype=np.float64)
    require(a.shape==(31,) and np.all(np.isfinite(a)) and np.all(a>0),"bad lookback")
    x=np.log(a)
    r=np.diff(x)
    v=max(float(r.std(ddof=0)),1e-8)
    mu=x[:-1].mean()
    s=max(x[:-1].std(ddof=0),1e-8)
    T=(x[-1]-x[-6])/(np.sqrt(5)*v)
    Z=(x[-1]-mu)/s
    prev=(x[-2]-mu)/s
    I=int(abs(prev)>=1 and prev*Z>0 and abs(Z)<abs(prev))
    return dict(log_v=float(np.log(v)),T=float(T),Z=float(Z),J=float(r[-1]/v),
                R=float(-Z if I else 0.),I=I,D=int(T*Z>0))

def historical_features(path,t):
    """Unbuffered bounded reads. Never read a tick at or beyond 2026."""
    origin=1625097600000
    require(type(t) is int and t%60000==0 and 1735689600000<=t<1767225600000,"expected 2025 UTC minute")
    offset=((t-origin)//100-18000)*8
    n=18001*8
    require(0<=offset and offset+n<=(1767225600000-origin)//100*8,"lookback outside development")
    with path.open('rb',buffering=0) as fh:
        fh.seek(offset)
        buf=fh.read(n)
    require(len(buf)==n,"incomplete development lookback")
    ticks=np.frombuffer(buf,dtype='<f8')
    require(np.isfinite(ticks).all() and (ticks>0).all(),"ineligible historical window")
    return features(ticks[::600])

def call(b,p,cut):
    if not (0<=b<=1 and 0<=p<=1 and 0<cut<1):
        raise ValueError("Invalid probability or cutoff")
    if b<cut:
        return 0,"BREAKOUT"
    if p>=.55:
        return 1,"LONG"
    if p<=.45:
        return -1,"SHORT"
    return 0,"DIRECTION"

class Frozen:
    def __init__(self,root,with_joint=True):
        self.base=Path(root).expanduser()/"experiments"
        pa=self.base/P3A/"phase3a_four_expert_review_small.zip"
        pb=self.base/P3B/"phase3b_joint_moe_review_small.zip" if with_joint else None
        self.archives=[(pa,P3A,("F","A","N","S"))]
        if pb is not None:
            self.archives.append((pb,P3B,("Nj","Aj")))
        self.models=Experts(pa,pb)
        self.arms=tuple(a for _,_,lst in self.archives for a in lst)
        self.seeds=(42,43,44)
        self.ids=dict(phase3a=SHA_3A,phase3b=SHA_3B if with_joint else None,heads=HEAD,feature_hash=FEATS,fold=3)
        self.head={}
        import torch
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        self.torch=torch
        for seed,(ht,hw) in HEAD.items():
            folder=self.base/"gate_hierarchical_moe"/"runs"/"phase1"/f"fold3_seed{seed}"
            tf=folder/"transforms.json"
            pt=folder/"breakout_best.pt"
            verify(tf,ht)
            verify(pt,hw)
            tr=json.loads(tf.read_text())
            m=np.asarray(tr["mean"],dtype=float)
            s=np.asarray(tr["std"],dtype=float)
            cal=tr["breakout_calibration"]
            require(m.shape==s.shape==(3,) and np.isfinite(m).all() and np.isfinite(s).all()
                    and (s>0).all() and cal["slope"]>0,"invalid frozen transform")
            state=torch.load(pt,map_location="cpu",weights_only=True)["model"]
            w=state["linear.weight"].detach().float()
            a=state["linear.bias"].detach().float()
            require(tuple(w.shape)==(1,3) and tuple(a.shape)==(1,),"bad head shapes")
            cut=float(tr["training_hit_prevalence"])
            require(abs(cut-.07648871093988419)<1e-11,"unexpected fold/cutoff")
            self.head[seed]=m,s,cal,w,a,cut
    def predict(self,f,seed):
        from scipy.special import expit,logit
        v=np.asarray([f["log_v"],abs(f["T"]),abs(f["Z"])],dtype=float)
        m,s,cal,w,a,cut=self.head[seed]
        cm,cs=self.head[42][:2]
        h=list(map(float,(v-cm)/np.maximum(cs,1e-8)))+[f["I"],f["D"]]
        raw=[f[k] for k in ("T","Z","J","R")]
        pred=self.models.predict(raw,h,seed)
        t=self.torch
        with t.no_grad():
            c=t.as_tensor((v-m)/s,dtype=t.float32).reshape(1,3)
            raw_b=t.sigmoid(t.nn.functional.linear(c,w,a)).numpy().ravel()
        b=float(expit(cal["slope"]*logit(np.clip(raw_b,1e-12,1-1e-12))+cal["intercept"])[0])
        require(math.isfinite(b) and 0<=b<=1,"bad breakout probability")
        return b,cut,h,{k:pred[k] for k in self.arms}

    def check(self):
        """Check held development outputs without using labels, reserved data or re-fitting."""
        source=self.base/P2/"data/development_features.npz"
        verify(source,FEATS)
        with np.load(source,allow_pickle=False) as data:
            feat={k:data[k] for k in ("timestamp","log_v","T","Z","J","R","I","D")}
        ft=feat["timestamp"]
        require(ft[-1]<1767225600000 and np.all(np.diff(ft)>0),"feature clock")
        grid=self.base.parent/"studies/gate_midpoint_05pct/cache/midpoint_100ms.dat"
        cache={}
        checks=[]
        for archive,run,arms in self.archives:
            with zipfile.ZipFile(archive) as z:
                hashes=json.loads(z.read("CONFIG_FROZEN.json"))["artifact_sha256"]
            for seed in self.seeds:
                key=f"data/fold3_seed{seed}_E.npz"
                p=self.base/run/key
                verify(p,hashes[key])
                with np.load(p,allow_pickle=False) as d:
                    stamp=d["timestamp"]
                    B=d["B"]
                    ctx=d["h"]
                    R={k:d["p_"+k] for k in arms}
                require(len(stamp)==522725 and stamp[0]>=1735689600000 and stamp[-1]<1767225600000
                        and np.all(np.diff(stamp)>0),"unexpected E clock")
                cut=self.head[seed][-1]
                ix=np.unique(np.r_[np.linspace(0,len(B)-1,96,dtype=int),
                                   np.argsort(abs(B-cut))[:10],
                                   *[np.argsort(abs(rr-bound))[:3] for bound in (.45,.55) for rr in R.values()]])
                positions=ft.searchsorted(stamp[ix])
                require(np.array_equal(ft[positions],stamp[ix]),"feature join failed")
                err_b=err_p=err_f=err_h=0.
                for i,j in zip(ix,positions):
                    saved={k:float(v[j]) for k,v in feat.items() if k!="timestamp"}
                    ts=int(stamp[i])
                    if ts not in cache:
                        cache[ts]=historical_features(grid,ts)
                    f=cache[ts]
                    err_f=max(err_f,max(abs(f[k]-v) for k,v in saved.items()))
                    require(all(math.isclose(f[k],v,rel_tol=1e-10,abs_tol=1e-10) for k,v in saved.items()),
                            f"grid feature mismatch at {ts}")
                    b,th,h,res=self.predict(f,seed)
                    require(len(ctx[i])==5 and np.allclose(ctx[i],h,rtol=1e-10,atol=1e-10),"gate input mismatch")
                    err_h=max(err_h,float(np.max(abs(h-ctx[i]))))
                    err_b=max(err_b,abs(float(B[i])-b))
                    for arm in arms:
                        actual=res[arm]["p"]
                        err_p=max(err_p,abs(float(R[arm][i])-actual))
                        require(call(b,actual,th)==call(float(B[i]),float(R[arm][i]),th),
                                f"policy mismatch {arm} seed {seed} {stamp[i]}")
                require(err_p<=1e-12 and err_b<=1e-6,f"numeric mismatch {run} seed {seed}: {err_p} {err_b}")
                checks.append(dict(run=run,seed=seed,arms=arms,rows=len(ix),max_abs_p=err_p,max_abs_b=err_b,
                                   max_abs_h=err_h,max_abs_features=err_f))
        return checks

