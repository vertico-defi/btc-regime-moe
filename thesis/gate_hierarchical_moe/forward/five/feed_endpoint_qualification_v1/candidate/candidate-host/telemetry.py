"""Loss-tolerant private diagnostic transport. No service decisions consume these packets."""
import json
import os
import re
import socket
import time

VERSION=2
CAP=8192
MAX_CHANGES=32
DEST=f'/run/user/{os.getuid()}/gate-five-observe.sock'
# Only locally defined predicate identifiers can be emitted.
CODES=set("""swap_activity memory_pressure io_pressure memory_headroom disk_headroom
paper_process_unconfirmed missing_or_stale_panel_stat successor_heartbeat_unconfirmed
handover_authorization_unverified external_lifecycle_unconfirmed system_clock_step
clock_synchronization_unconfirmed successor_bootstrap_pending memory_psi io_psi swap
monitor_unavailable disk_drain_allowance_reached initializing parent_stop resource_drain
writer_lease_lost writer_lease_check_raised
lifecycle_failure operational_warning unknown_predicate clean_checkpoint worker_exception
additional_swap_event malformed_message invalid_binding channel_eof quote_unavailable_or_stale
ambiguous_commit_order other_validation swap_out repeat_within_10s stale_acknowledgement
resource_policy eligible cooldown unmatched""".split())

def stamp():
    return time.monotonic_ns(), time.time_ns()//1000000

def codes(values):
    return [s if s in CODES else 'unknown_predicate' for s in values[:24]]

def deliver(record):
    """Atomic nonblocking datagram. No filesystem destination is opened for output."""
    try:
        raw=json.dumps(record,separators=(',',':'),allow_nan=False).encode()
        if len(raw)>CAP:return False
        with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM|socket.SOCK_NONBLOCK) as sock:
            return sock.sendto(raw,socket.MSG_DONTWAIT,DEST)==len(raw)
    except (OSError,ValueError,TypeError,OverflowError):
        return False

def envelope(actor,pid,ticks,session):
    # Boot read and formatting occur only after the drain action or outside the worker.
    with open('/proc/sys/kernel/random/boot_id') as f:boot=f.read(40).strip().replace('-','')
    return dict(schema=VERSION,boot=boot,invocation=os.environ.get('INVOCATION_ID'),pid=pid,
                start_ticks=ticks,actor=actor,session=session)

def report(actor,pid,ticks,session,seq,when,phase,predicates,action,prior=None,current=None,
           prior_time=None,checkpoint=None,lag=None,heartbeat=None,quote=None,ack=None,overflow=0,prepared=None,details=None):
    try:
        row=envelope(actor,pid,ticks,session) if prepared is None else dict(prepared)
        if details is not None:row["first_failure"]=details
        sample=current or {}
        left=(prior or {}).get('swap_pages')
        right=sample.get('swap_pages')
        page=os.sysconf('SC_PAGE_SIZE')
        delta=[(b-a)*page for a,b in zip(left,right)] if left is not None and right is not None else None
        row.update(sequence=seq,phase=phase,mono_ns=when[0],utc_ms=when[1],predicate=codes(predicates),
                   action=action,prior_mono_ns=prior_time[0] if prior_time else None,
                   previous_pages=left,current_pages=right,page_size=page,delta_bytes=delta,
                   available_kib=sample.get('mem_available_kib'),memory_psi=sample.get('memory_psi'),
                   io_psi=sample.get('io_psi'),free_bytes=sample.get('free_bytes'),lag_ms=lag,
                   heartbeat_age_ms=heartbeat,quote_age_ms=quote,ack_age_ms=ack,checkpoint=checkpoint,
                   overflow=overflow)
        return deliver(row)
    except (OSError,ValueError,TypeError,OverflowError,KeyError):
        return False

def parent(record,pid,ticks):
    if record:
        previous,previous_time,sample,when,seq,fatal=record
        report('parent',pid,ticks,None,seq,when,'guard',list(sample['alerts'])+list(sample['warnings'])+list(fatal),
               'drain',previous,sample,previous_time)

class Changes:
    """Single worker-owned buffer. Keep the first observation plus distinct transitions in order."""
    def __init__(self):
        self.items=[]
        self.omitted=0
        self.last=None
        self.terminal_lease=None

    def lease_error(self, reason, slot_ms):
        # A dedicated slot survives saturation of the transition history.
        # This runs only on the failure path, before any quote is required.
        if self.terminal_lease is None:
            try:
                when=stamp()
                self.terminal_lease=(when,reason,when[1]-slot_ms)
            except Exception:
                # The original failure and traceback have priority.
                pass

    def note(self,reasons,t,target,health,quote):
        key=tuple(reasons)
        if key==self.last:return
        self.last=key
        if len(self.items)>=MAX_CHANGES:
            self.omitted+=1
            return
        clock=stamp()
        self.items.append((clock,key,clock[1]-target if target else None,
                           (clock[0]/1e9-health['updated_monotonic'])*1000,
                           clock[1]-quote['exchange_ms'] if quote else None))
    def finish(self,ident,clean,checkpoint):
        if not ident:return
        try:
            self._send_buffer(ident,clean,checkpoint)
        except Exception:
            # No diagnostics can turn a cleanup into a service error.
            return

    def _send_buffer(self,ident,clean,checkpoint):
        exit_sequence=len(self.items)+1
        if self.terminal_lease is not None:
            # Send the failure first if queue space is scarce. Sequence denotes
            # detection order, not transport order. The worker is already exiting.
            when,code,lag=self.terminal_lease
            report('worker',ident['pid'],ident['start_ticks'],ident['session_id'],
                   exit_sequence,when,'ownership',[code],'entries_prohibited',lag=lag)
            exit_sequence+=1
        for seq,(when,values,lag,age,quote) in enumerate(self.items,1):
            report('worker',ident['pid'],ident['start_ticks'],ident['session_id'],seq,when,'draining',
                   list(values),'entries_prohibited',lag=lag,heartbeat=age,quote=quote)
        report('worker',ident['pid'],ident['start_ticks'],ident['session_id'],exit_sequence,stamp(),'exit',
               ['clean_checkpoint' if clean else 'worker_exception'],'clean' if clean else 'unclean',
               checkpoint=checkpoint if clean else None,overflow=self.omitted)
