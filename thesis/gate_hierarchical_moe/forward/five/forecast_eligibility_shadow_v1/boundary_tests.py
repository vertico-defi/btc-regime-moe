"""Peer isolation, guard faults and independent scorer replay on the accepted public input."""
from collections import Counter
import hashlib,json,math,os,queue,socket,sys,time,zlib
from unittest.mock import patch
from common import HERE,BASE,PRIOR,MIB,encoded,require,models
from compact import records
def replay_retained(work):
    from analysis import ro,db_path
    from runtime import launch_e
    from decimal import Decimal
    from contextlib import closing
    target=work/'accepted-replay';target.mkdir()
    folder=PRIOR/'private/shadow-public';meta=json.loads((folder/'run.json').read_bytes())
    with closing(ro(db_path(folder))) as db:
        session=db.execute('select id from sessions').fetchone()[0]
        ticks=list(db.execute('select t,at_ns,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size from ticks join captures using(t) where t%60000=0 order by t'))
        actions={t:json.loads(zlib.decompress(b)) for t,b in db.execute('select t,payload from decisions')}
    tx,p=launch_e(target)
    try:
        # Keep all exchange, receipt, origin and capture timestamps exact. Only replay dispatch is new.
        for t,cap,ex,rx,uid,b,bs,a,az in ticks:
            q=None if uid is None else dict(exchange_ms=ex,receive_ms=rx,id=int(uid),bid=b,bid_size=bs,ask=a,ask_size=az,mid=str((Decimal(b)+Decimal(a))/2))
            sent=time.time_ns();tx.sendall(encoded([session,t,cap,q,sent]));time.sleep(.012)
        tx.sendall(b'END');require(p.wait(10)==0,'isolated E replay failed')
    finally:
        if p.poll() is None:p.terminate();p.wait()
        tx.close()
    with (target/'forecasts.elz').open('rb') as f:forecasts=[json.loads(line) for line in records(f)]
    require(len(forecasts)==len(ticks)==120,'all public endpoints')
    timings=[]
    for e in forecasts:
        t=e['origin'];strict=actions.get(t)
        require(bool(e['predictions'])==bool(strict),'unexpected accepted interval divergence')
        if strict:
            require(all(encoded(e[key])==encoded(strict[field]) for key,field in [('state','state'),('predictions','predictions'),('features','features'),('reset','state_reset')]),'retained public HMM or prediction divergence')
            timings.append((e['finish']-e['enqueued'])/1e6)
    require(len(timings)==89,'retained decision coverage')
    timings.sort()
    return dict(raw_origins=120,post_warmup=90,strict_eligible=89,E_eligible=89,exact_features_and_five_predictions_and_state=89,
                redispatch_to_score_ms=dict(p50=timings[44],p99=timings[-1],maximum=timings[-1]),
                fresh_24h_deadlines_measured=False)
def guards():
    from guard import CombinedHealth,Health,QUAL_CAP,PUBLIC_CAP
    instance=object.__new__(CombinedHealth);instance.base_missed=100;instance.public=False
    def simulate(old,now,missed):
        with patch.object(Health,'read',return_value=dict(alerts=[],production_missed=missed)),patch('guard.allocated',side_effect=[old,now]):
            return instance.read()['alerts']
    require('qualification_workspace_budget' in simulate(QUAL_CAP,4096,100),'old artifacts not charged')
    require('production_missed' in simulate(0,0,101),'production gap did not trip')
    require(not simulate(0,0,100),'healthy guard failed')
    from host_health import Watch
    class Unsafe:
        def read(self):return dict(alerts=['swap'])
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory(dir=HERE/'private') as temp:
        try:Watch(Unsafe(),Path(temp)/'sample')
        except RuntimeError as err:require('swap' in str(err),'wrong guard reason')
        else:raise AssertionError('unsafe sample admitted')
    return dict(combined_budget=True,production_gap=True,host_swap_abort=True)
def full_socket():
    from runtime import pair
    from transport import FrameRouter
    class Ack:value=-1
    e,unread=pair();a,rx=pair();q=queue.Queue(1)
    try:
        # Fill with small packets to exhaust packet accounting as well as payload space.
        packets=0
        while True:
            try:e.send(b'x',socket.MSG_DONTWAIT);packets+=1
            except BlockingIOError:break
        frame=('stream',0,60000,60000*10**6,None)
        begin=time.monotonic_ns();FrameRouter(q,e,a,'session').offer(frame,0,Ack());elapsed=(time.monotonic_ns()-begin)/1e6
        require(q.get_nowait()==frame and len(rx.recv(32768))>0,'strict did not advance')
        route=json.loads(rx.recv(32768).split(b'\0')[1]);require(route[-1] is False and elapsed<100,'optional backpressure blocked strict')
        return dict(queued_packets=packets,strict_delivery_ms=elapsed,drop_accounted=True)
    finally:
        for fd in (e,unread,a,rx):fd.close()
