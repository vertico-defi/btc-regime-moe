"""Version 1 canonical on-chain layout. Amounts/ratios use 10^-6 fixed point."""
import hashlib
import math
import struct
ARMS=('F','A','N','S','Nj','Aj')
SIZE=1256
NULL=-(1<<63)

def fixed(x):
    if x is None: return NULL
    if not isinstance(x,(int,float)) or not math.isfinite(x): raise ValueError('non-finite value')
    n=round(x*1_000_000)
    if not NULL<n<(1<<63): raise ValueError('out of range')
    return n

def encode(snapshot):
    accounts={p['model_id']:p for p in snapshot['portfolios']}
    expected=[f'{a}.{s}' for a in ARMS for s in (42,43,44)]
    if snapshot['experiment_id']!='gate-moe-forward' or len(snapshot['portfolios'])!=18 or set(accounts)!=set(expected): raise ValueError('wrong experiment or account matrix')
    source=snapshot['source_timestamp_ms']; captured=snapshot['snapshot_timestamp_ms']; inference=snapshot['last_inference_ms'] or 0
    if source<=0 or captured<source or inference>captured: raise ValueError('invalid timestamps')
    result=bytearray(struct.pack('<BB6xqqq',1,18,source,captured,inference))
    for i,key in enumerate(expected):
        p=accounts[key]
        if p['position'] not in (-1,0,1) or p['seed']!=42+i%3: raise ValueError('invalid identity or position')
        status={'available':0,'stale':1,'unavailable':2}[p['status']]
        values=[fixed(p[k]) for k in ('equity','initial_equity','realized_pnl','unrealized_pnl','cumulative_return','max_drawdown')]
        result.extend(struct.pack('<BBbB6qIIq',i//3,p['seed'],p['position'],status,*values,p['trades'],p['turnover'],p['last_inference_ms'] or 0))
    if len(result)!=SIZE: raise AssertionError('layout length')
    return bytes(result)

def digest(snapshot_bytes): return hashlib.sha256(snapshot_bytes).digest()

def decode(blob):
    if len(blob)!=SIZE: raise ValueError('length')
    version,count,source,captured,inference=struct.unpack_from('<BB6xqqq',blob)
    if version!=1 or count!=18 or blob[2:8]!=bytes(6) or source<=0 or captured<source or inference>captured: raise ValueError('header')
    rows=[]
    for i in range(18):
        arm,seed,pos,status,*v=struct.unpack_from('<BBbB6qIIq',blob,32+i*68)
        if arm!=i//3 or seed!=42+i%3 or pos not in (-1,0,1) or status>2: raise ValueError('row')
        nums=[None if n==NULL else n/1_000_000 for n in v[:6]]
        rows.append(dict(model_id=f'{ARMS[arm]}.{seed}',seed=seed,position=pos,status=('available','stale','unavailable')[status],**dict(zip(('equity','initial_equity','realized_pnl','unrealized_pnl','cumulative_return','max_drawdown'),nums)),trades=v[6],turnover=v[7],last_inference_ms=v[8] or None))
    return dict(source_timestamp_ms=source,snapshot_timestamp_ms=captured,last_inference_ms=inference or None,portfolios=rows)
