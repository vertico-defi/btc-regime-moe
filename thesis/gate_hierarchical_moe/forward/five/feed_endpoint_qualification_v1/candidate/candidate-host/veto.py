"""Authenticated local admission fence for an already-enrolled paper worker."""
import fcntl
import json
import os
import re
from pathlib import Path
import secrets
import select
import socket
import struct
import time

from shadow_swap import Observation, ShadowGuard

TTL_NS = 450_000_000
UCRED = struct.Struct("3i")


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def counters():
    with open("/proc/vmstat", "rb") as stream:
        values = {k: int(v) for line in stream for k, v in [line.split()]
                  if k in (b"pswpin", b"pswpout")}
    return (values[b"pswpin"], values[b"pswpout"])


def send_frame(sock, packet):
    raw = json.dumps(packet, separators=(",", ":"), allow_nan=False).encode()
    check(len(raw) < 4096 and sock.send(raw) == len(raw), "incomplete guard frame")


class PeerClosed(RuntimeError):
    pass


def authenticated(sock, pid):
    raw, ancillary, flags, _ = sock.recvmsg(4096, socket.CMSG_SPACE(UCRED.size))
    if not raw:
        raise PeerClosed("guard channel closed")
    check(not flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC), "lost private guard channel")
    creds = [UCRED.unpack(data) for level, kind, data in ancillary
             if (level, kind) == (socket.SOL_SOCKET, socket.SCM_CREDENTIALS)]
    check(len(creds)==1,"missing or duplicate peer credentials")
    check(creds[0][0]==pid,"guard peer PID changed")
    check(creds[0][1]==os.getuid(),"guard peer UID changed")
    return json.loads(raw)


def ticks(pid):
    return int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19])


class ResourceDrain(RuntimeError):
    """The existing resource drain and bounded recovery classification apply."""


class Parent:
    def __init__(self, sock, pid, start, session, gate, committed_veto):
        self.gate = gate
        self.sock, self.pid, self.start, self.session = sock, pid, start, session
        self.committed_veto = committed_veto
        self.policy = ShadowGuard()
        self.previous = self.event = self.receipt = None
        self.seq = 0
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)

    def exchange(self, verb, event):
        check(not select.select([self.sock], [], [], 0)[0], "unsolicited guard acknowledgement")
        sid = self.session()
        before = time.monotonic_ns()
        self.seq += 1
        frame = dict(verb=verb, event=event, worker=[self.pid, self.start, sid],
                     seq=self.seq, nonce=secrets.token_hex(16), expires=before + TTL_NS)
        # A nonblocking process lock orders event publication against entry commits.
        # An occupied fence makes the ordering ambiguous and forbids the exception.
        fcntl.lockf(self.gate, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            send_frame(self.sock, frame)
        finally:
            fcntl.lockf(self.gate, fcntl.LOCK_UN)
        check(select.select([self.sock], [], [], TTL_NS / 1e9)[0], "guard acknowledgement timeout")
        reply = authenticated(self.sock, self.pid)
        now = time.time_ns() // 1_000_000
        check(time.monotonic_ns() <= frame["expires"], "expired guard acknowledgement")
        check(ticks(self.pid) == self.start, "guard worker start identity")
        check(isinstance(reply,dict) and set(reply)=={"request","state","slot","exchange","receive"}
              and reply["request"] == frame, "unbound guard acknowledgement")
        check(type(reply["slot"]) is int and 0 <= now-reply["slot"] < 1000, "stale acknowledgement slot")
        deferred=verb=="release" and reply["state"]=="hold"
        check(reply["state"]==verb or deferred, "unexpected acknowledgement state")
        if reply["exchange"] is None and reply["receive"] is None:
            check(reply["state"] in ("hold","block"), "release requires fresh quote")
        else:
            check(type(reply["exchange"]) is int and type(reply["receive"]) is int
                  and reply["exchange"]<=reply["receive"]<=reply["slot"]
                  and 0<=now-reply["exchange"]<=2000, "invalid acknowledgement quote")
        check(not select.select([self.sock], [], [], 0)[0], "duplicate guard acknowledgement")
        check(self.committed_veto(sid,reply["slot"]), "durable entry veto unconfirmed")
        check(time.monotonic_ns()<=frame["expires"], "late durable veto confirmation")
        self.receipt = reply

    def recorded(self):
        if self.receipt["state"] == "release":
            frame = self.receipt["request"]
            check(time.monotonic_ns() <= frame["expires"] and
                  not select.select([self.sock], [], [], 0)[0], "late or duplicate release")
            send_frame(self.sock, dict(resume=frame))

    def observe(self, sample, fatal, seconds, established):
        self.receipt = None
        if fatal or sample["warnings"]:
            raise ResourceDrain("fatal="+str(fatal)+" warnings="+str(sample["warnings"]))
        pages = sample["swap_pages"]
        check(isinstance(pages, (tuple,list)) and len(pages)==2 and
              all(type(x) is int and x >= 0 for x in pages), "invalid swap counters")
        pages = tuple(pages)
        old, self.previous = self.previous, pages
        alerts = tuple(sample["alerts"])
        if not established:
            if self.policy.probation or alerts not in ((), ("successor_bootstrap_pending",)):
                raise ResourceDrain("resource alert during bootstrap")
            return
        scale = os.sysconf("SC_PAGE_SIZE")
        delta = (0,0) if old is None else tuple((b-a)*scale for a,b in zip(old,pages))
        pulse = bool(alerts or any(delta))
        event = [list(old), list(pages)] if old else None
        obs = Observation(seconds, *delta, sample["mem_available_kib"], tuple(sample["memory_psi"]),
                          tuple(sample["io_psi"]), alerts, tuple(sample["warnings"]), True, pulse)
        result = self.policy.observe(obs)
        if result == "drain":
            raise ResourceDrain(self.policy.reason)
        if pulse:
            self.event = event
            self.exchange("block", event)
        elif self.event:
            verb = "hold" if self.policy.probation else "release"
            self.exchange(verb, self.event)
            if verb == "release" and self.receipt["state"] == "release":
                self.event = None
        else:
            check(not select.select([self.sock], [], [], 0)[0], "unexpected worker frame")


class Worker:
    def __init__(self, sock, processor, gate, read=counters):
        self.gate = gate
        self.sock, self.processor, self.read = sock, processor, read
        self.pid = os.getppid()
        self.identity = [os.getpid(), ticks(os.getpid()), processor.journal.session_id]
        self.previous = read()
        self.event = self.request = self.release = None
        self.seq = 0
        self.seen_at = None
        self.confirmed = self.failed = self.disconnected = False
        self.first_clean = self.last_clean = None
        self.clean_count = 0
        self.requalified = False
        self.startup = True
        self.first_failure = None
        self.counter_change = None
        self.observed_slot=self.quote_exchange=None
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)

    def startup_ready(self, health):
        """A new process cannot inherit a prior worker's quiet-period credit."""
        if self.requalified:
            return True
        stamp = health["updated_monotonic"]
        if health["alerts"] or health["draining"] or not 0 <= time.monotonic()-stamp <= 4:
            self.clean_count = 0
            self.first_clean = self.last_clean = None
        elif stamp != self.last_clean:
            if self.last_clean is None or not 0 < stamp-self.last_clean <= 4:
                self.first_clean = stamp
                self.clean_count = 0
            self.last_clean = stamp
            self.clean_count += 1
            self.requalified = self.clean_count >= 3 and stamp-self.first_clean >= 6
        return self.requalified

    def fail(self, stage, error):
        # Latch before begin_drain. No output, hashing, database or syscall to a destination here.
        self.failed=True
        if self.first_failure is None:
            self.first_failure=dict(stage=stage,predicate=str(error)[:160],error=type(error).__name__,
                monotonic_ns=time.monotonic_ns(),utc_ms=time.time_ns()//1_000_000,
                worker=self.identity,seq=self.seq,change=self.counter_change,event=self.event,
                slot=self.observed_slot,quote_exchange=self.quote_exchange)

    def inputs(self, stage):
        try:
            self.poll()
            self.incoming()
        except PeerClosed as error:
            self.disconnected=True
            self.fail(stage,error)
        except (OSError,RuntimeError,ValueError,KeyError,TypeError) as error:
            self.fail(stage,error)

    def poll(self):
        value = self.read()
        check(isinstance(value,(tuple,list)) and len(value)==2 and all(type(n) is int and n>=0 for n in value),"invalid worker swap counters")
        value=tuple(value)
        if self.previous != value:
            check(all(after>=before for before,after in zip(self.previous,value)),"regressing worker swap counters")
            self.counter_change=[list(self.previous),list(value)]
            check(self.event is None, "additional worker swap event")
            self.event = [list(self.previous), list(value)]
            self.seen_at = time.monotonic()
            self.previous = value
        if self.event and not self.confirmed:
            check(time.monotonic()-self.seen_at <= 4, "unconfirmed swap event")
        if self.release:
            check(time.monotonic_ns() <= self.release["expires"], "release confirmation expired")
        if self.confirmed:
            check(time.monotonic()-self.seen_at <= 4, "guard renewal expired")

    def incoming(self):
        if not select.select([self.sock], [], [], 0)[0]:
            return
        frame = authenticated(self.sock, self.pid)
        if self.release is not None:
            check(frame=={"resume":self.release},"unbound release confirmation")
            check(time.monotonic_ns()<=self.release["expires"],"expired release confirmation")
            self.event = self.release = None
            self.confirmed = False
            return
        check(isinstance(frame,dict),"challenge is not an object")
        check(set(frame)=={"verb","event","seq","worker","expires","nonce"},"challenge field set")
        check(type(frame["seq"]) is int,"challenge sequence type")
        check(type(frame["expires"]) is int,"challenge expiration type")
        check(isinstance(frame["nonce"],str) and re.fullmatch("[0-9a-f]{32}",frame["nonce"]),"challenge nonce")
        age = frame["expires"] - time.monotonic_ns()
        check(0<=age<=TTL_NS,"expired admission challenge")
        check(frame["worker"]==self.identity,"challenge worker identity")
        check(frame["seq"]==self.seq+1,"challenge sequence")
        check(self.event and frame["event"]==self.event,"challenge event identity")
        check(frame["verb"] in (("hold","release") if self.confirmed else ("block",)),"challenge verb")
        self.request = frame
        self.seq = frame["seq"]

    def tick(self, t, quote, wall, allow_new):
        p = self.processor
        sensitive = t % 60000 == 0 or any(a.pending_side for c in p.engine.cohorts.values()
                                          for a in c["accounts"].values())
        if not sensitive:
            return self._tick(t,quote,wall,allow_new,False)
        try:
            fcntl.lockf(self.gate, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return self._tick(t,quote,wall,False,True)
        try:
            return self._tick(t,quote,wall,allow_new,False)
        finally:
            fcntl.lockf(self.gate, fcntl.LOCK_UN)

    def _tick(self, t, quote, wall, allow_new, publishing):
        p = self.processor
        self.observed_slot=t
        self.quote_exchange=quote.get("exchange_ms") if quote else None
        if not self.failed:self.inputs("pre_step")
        if quote is not None and not 0<=wall()-quote["exchange_ms"]<=2000:
            quote=None
        allow_new=allow_new and quote is not None
        late=t>wall() or wall()>=t+100
        blocked = late or not allow_new or publishing or self.failed or self.event is not None or self.startup or p.draining or bool(quote and quote.get('capture_entry_veto'))
        engine = p.engine
        check(not engine.pending, "amendment requires enrolled accounts")
        accounts = [(cid,k,a) for cid,c in engine.cohorts.items() for k,a in c["accounts"].items()]
        vulnerable = t % 60000 == 0 or any(a.pending_side for _,_,a in accounts)
        saved = [(c,k,a.to_dict()) for c,k,a in accounts] if vulnerable else []
        cancels = []
        def cancel():
            for cid,k,acct in accounts:
                if acct.pending_side:
                    cancels.append(dict(t=t,cohort=cid,account=k,event="cancel_entry",
                                        side=acct.pending_side,reason="resource_veto",
                                        worker_session=self.identity[2],swap_event=self.event))
                    acct.pending_side = 0
                    acct.last_action = "CANCEL"
        if blocked:
            cancel()
        try:
            action, events = engine.tick(t, quote, wall, allow_new=allow_new and not blocked)
            if saved and not blocked:
                self.inputs("pre_commit")
                if self.event or self.failed:
                    # Roll back only provisional account steps. Keep the one real model
                    # evaluation and its wall-clock measurement, and run all normal exits.
                    for (cid,k,acct),(_,_,before) in zip(accounts,saved):
                        engine.cohorts[cid]["accounts"][k] = type(acct).from_dict(before)
                    accounts = [(c,k,engine.cohorts[c]["accounts"][k]) for c,k,_ in saved]
                    cancel()
                    if action:
                        action.update(on_time=False, risk_allowed=False)
                    events = [dict(cohort=c,account=k,**item) for c,k,a in accounts if not a.halted
                              for item in a.step(t, quote["mid"] if quote else None, None)]
            if action:
                action['forecast_timely']=(set(action['predictions'])=={'VOL','NET','FIX','GATE','REG'}
                          and 0<=action['finished_ms']-t<100)
            if action and hasattr(engine.clock,'origin'):
                action['continuity_policy']='exact-endpoints-l1-v1'
                action['endpoint_provenance']=engine.clock.provenance
                action['capture_entry_veto']=bool(quote and quote.get('capture_entry_veto'))
                action['feature_origin']=engine.clock.origin
                action['original_strict_eligible']=engine.clock.strict==18001
            flush = bool(self.request or action or events or cancels or t % 500 == 0)
            p.journal.record_cohort(t,quote,action,cancels+events,engine.snapshot() if flush else None,flush)
            check(not engine.faulted, "account processor fault")
        except BaseException as error:
            self.fail("accounting_commit",error)
            p.failed = True
            raise
        try:
            if any(e["event"] in ("entry","signal") for e in events):
                # If the physical counter changed during durable commit, ordering cannot
                # be proved. Preserve the committed transaction and refuse continuation.
                self.poll()
                if self.event:
                    self.fail("post_commit",RuntimeError("ambiguous entry commit order"))
            if self.request and not self.failed:
                self.poll()
                r = self.request
                check(time.monotonic_ns()<=r["expires"],"expired acknowledgement request")
                check(not p.journal.db.in_transaction,"uncommitted veto")
                fresh=(quote is not None and quote["exchange_ms"]<=quote["receive_ms"]<=t
                       and 0<=wall()-quote["exchange_ms"]<=2000)
                state=r["verb"]
                if state=="release" and (not fresh or quote.get("capture_entry_veto") or p.draining):
                    state="hold"
                send_frame(self.sock,dict(request=r,state=state,slot=t,
                          exchange=quote["exchange_ms"] if fresh else None,receive=quote["receive_ms"] if fresh else None))
                self.seen_at = time.monotonic()
                self.confirmed = True
                if state == "release":
                    self.release = r
                self.request = None
        except (OSError, RuntimeError, KeyError, ValueError, TypeError) as error:
            self.fail("post_commit",error)
        self.startup = False
        if self.failed:
            p.begin_drain()
        return action, cancels+events
