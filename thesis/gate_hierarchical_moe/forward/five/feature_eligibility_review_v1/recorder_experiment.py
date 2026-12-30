"""Virtual-time FIFO recorder experiment with specified stalls and frozen inference."""
import argparse
from collections import deque
import copy
from decimal import Decimal
import json
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare import MIN, ROSTER, endpoint_row, identical, summary

STEP=100
ORIGIN=60_000
COUNT=110*600


def simulate(capacity, *, recorder_stall=False, source_outage=False):
    """The producer owns its tick. A missed capture never enters either queue."""
    endpoints={}
    fifo=deque()
    times=list(range(ORIGIN,ORIGIN+COUNT*STEP,MIN))
    blocked={39*600+i for i in (0,1,2)} | {68*600+i for i in (11,12,13)}
    stats={"overflow":0,"captured":0,"rows":0,"invalid":0,"late":0}
    streak=0
    resets=[]
    eligible=set()
    last=None
    for i in range(COUNT):
        t=ORIGIN+i*STEP
        sleeping=i in blocked
        capture=(capacity!=0 or not sleeping) and not (recorder_stall and i in (48*600+8,48*600+9))
        # Source is a generated immutable event, only delivered before this grid slot.
        valid=not (source_outage and 47*600<=i<47*600+24)
        if capture:
            bid=Decimal(50000)+Decimal(str(round(75*math.sin(i/502)+18*math.cos(i/137),2)))
            ask=bid+Decimal('0.2')
            payload=(float((bid+ask)/2),(str(bid),str(2+i%7),str(ask),str(1+i%11)))
            record=(t,t-35,t-20,payload if valid else None)
            stats['captured']+=1
            if capacity and len(fifo)>=capacity:
                stats['overflow']+=1
            else:
                fifo.append(record)
        if sleeping:continue
        while fifo:
            origin,exchange,receive,payload=fifo.popleft()
            assert exchange<=receive<=origin<=t and origin-exchange<=2000
            good=payload is not None
            if streak and (not good or origin!=last+STEP):
                resets.append(last+STEP if origin!=last+STEP else origin)
                streak=0
            stats['rows']+=1
            stats['invalid']+=int(not good)
            last=origin
            if not good:continue
            streak+=1
            if origin%MIN:continue
            endpoints[origin]=payload
            if streak>=18001:
                eligible.add(origin)
                # Synthetic completion budget, no broker or trading/account simulation.
                if t+5>=origin+100:stats['late']+=1
    stats["missing_endpoint_window"]=sum(any(t-i*MIN not in endpoints for i in range(31)) for t in times)
    assert not fifo
    return times,endpoints,eligible,resets,stats


def score(ep,times,model):
    scorer=copy.copy(model)
    scorer.hmm=copy.deepcopy(model.hmm)
    result={}
    for t in sorted(times):
        row=endpoint_row(t,[ep[t-i*MIN][0] for i in range(30,-1,-1)],[ep[t][1],ep[t-MIN][1]],scorer)
        result[t]=scorer.infer(row)
    return result


def main(experiments):
    sys.path.insert(0,str(experiments.resolve()/'gate_moe_forward_five/src'))
    from five_models import load
    model=load()
    comparators={}
    for name,size,stall,outage in [('coupled',0,False,False),('recorder_8',8,False,False),
                                  ('recorder_2',2,False,False),('recorder_stalls',8,True,False),
                                  ('source_unavailable',8,False,True)]:
        times,ep,eligible,resets,stats=simulate(size,recorder_stall=stall,source_outage=outage)
        scores=score(ep,eligible,model)
        if name=='coupled':baseline=scores
        common=sorted(baseline.keys() & scores.keys())
        comparators[name]=dict(**stats,**summary(times,eligible,resets,baseline),
                              common=len(common),q_exact=sum(identical(scores[t]['state'],baseline[t]['state']) for t in common),
                              forecast_exact={k:sum(identical(scores[t]['predictions'][k],baseline[t]['predictions'][k]) for t in common) for k in ROSTER},
                              calls_equal={k:sum(scores[t]['predictions'][k]['call']==baseline[t]['predictions'][k]['call'] for t in common) for k in ROSTER})
    print(json.dumps(comparators,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("experiments",type=Path)
    main(p.parse_args().experiments)
