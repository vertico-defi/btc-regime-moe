from pathlib import Path
import sys,json,statistics,math
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from loop_cases import load,one
mods,tx,rx,fixture=load(Path(sys.argv[1]))
runs={0:[],1:[]};fail={0:[],1:[]};paired=[];known=None
for order in ((0,1),(1,0),(0,1),(1,0)):
    med={}
    for i in order:
        out,times=one(mods[i],tx,rx,fixture,122500,'false')
        if known is None:known=out['digest']
        assert known==out['digest'] and len(times)==625
        med[i]=statistics.median(times);runs[i]+=times;fail[i].append(out['abort_us'])
    paired.append((med[1]-med[0])/1000)
def summary(xs):
    a=sorted(xs);return dict(n=len(a),median=statistics.median(a),p95=a[math.ceil(.95*len(a))-1],p99=a[math.ceil(.99*len(a))-1],maximum=a[-1])
print(json.dumps(dict(tick_us={str(i):summary([n/1000 for n in values]) for i,values in runs.items()},
    paired_median_differences_us=paired,median_paired_difference_us=statistics.median(paired),
    detection_to_abort_us={str(i):summary(vals) for i,vals in fail.items()}),indent=2))
