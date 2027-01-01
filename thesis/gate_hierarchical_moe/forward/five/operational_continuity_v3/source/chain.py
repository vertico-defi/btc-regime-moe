"""Recognize a bounded, single-boot systemd chain for a proven clean drain."""
import ast,json,re
from collections import defaultdict
UNIT='gate-five-local.service'
PREFIX='RuntimeError: supervisor requested a guarded drain: '
RESOURCE={'swap_activity','memory_pressure','io_pressure','memory_headroom','disk_headroom'}
BASE={'paper_process_unconfirmed','missing_or_stale_panel_stat'}
def classify(rows,invocation,now):
    starts=[];logs=defaultdict(list);denials=[];boots=set();last=0
    for r in rows:
        at=int(r['__MONOTONIC_TIMESTAMP'])
        if at<last:return
        last=at;boots.add(r.get('_BOOT_ID'))
        msg=r['MESSAGE']
        if r.get('_COMM')=='systemd' and r.get('USER_UNIT')==UNIT:
            key=r.get('USER_INVOCATION_ID')
            if msg.startswith('Started '+UNIT) and key:starts.append((key,at))
            if key==invocation and msg==UNIT+': Start request repeated too quickly.':denials.append(at)
        if r.get('_SYSTEMD_USER_UNIT')==UNIT:logs[r.get('_SYSTEMD_INVOCATION_ID')].append((at,msg))
    if len(boots)!=1 or None in boots or not starts or starts[-1][0]!=invocation or not denials:return
    denial=min(x for x in denials if x>=starts[-1][1]) if any(x>=starts[-1][1] for x in denials) else None
    if denial is None or denial>now:return
    end=denial
    for inv,begin in reversed(starts[-3:]):
        messages=logs[inv]
        if not messages or not all(begin<=ts<=end for ts,_ in messages):return
        clean=[];causes=[];exceptions=[]
        for ts,msg in messages:
            if msg.startswith('{'):
                try:d=json.loads(msg)
                except ValueError:return
                if d.get('status')=='active_paper_clean_drain':clean.append((ts,d.get('last_timestamp_ms')))
            if msg.startswith(PREFIX):
                try:alerts=ast.literal_eval(msg[len(PREFIX):])
                except (ValueError,SyntaxError):return
                if not isinstance(alerts,list) or not alerts or not all(isinstance(a,str) for a in alerts):return
                causes.append((ts,set(alerts)))
            if re.match(r'^\w*(Error|Exception):',msg):exceptions.append(msg)
        if clean or causes:
            if len(clean)!=1 or len(causes)!=1 or len(exceptions)!=1:return
            ts,cp=clean[0];gs,alerts=causes[0]
            accepted=(alerts<=RESOURCE or alerts==BASE|{'successor_heartbeat_unconfirmed'} or alerts==BASE|{'handover_authorization_unverified'})
            if type(cp) is int and cp>0 and ts<=gs<end and accepted:
                return dict(origin=inv,checkpoint=cp,alerts=sorted(alerts),denial=denial)
            return
        if not (len(exceptions)==1 and re.fullmatch(r"PermissionError: \[Errno 13\] Permission denied: '/proc/[1-9][0-9]*/cwd'",exceptions[0]) and
                any('matching_writers(PUBLISHER' in s for _,s in messages) and any('self.frozen()' in s for _,s in messages)):return
        end=begin

def dispatch(adapter,eligible,within_budget,checkpoint_receipt,invocation_receipt,invocation,checkpoint,grant):
    import time
    def same_failed():
        state=adapter.show(adapter.UNIT)
        adapter.require(eligible(state) and state["InvocationID"]==invocation,"failed invocation changed")
    same_failed()
    adapter.require(within_budget(),"bounded recovery budget exhausted")
    adapter.create(checkpoint_receipt,adapter.canonical(dict(time=time.time(),invocation=invocation,checkpoint=checkpoint)))
    adapter.create(invocation_receipt,adapter.canonical(dict(invocation=invocation,checkpoint_ms=checkpoint,plan=grant)))
    same_failed()
    adapter.ctl("reset-failed",adapter.UNIT)
    adapter.ctl("--job-mode=fail","start",adapter.UNIT)
