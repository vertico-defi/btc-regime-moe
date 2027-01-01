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
    check(len(creds) == 1 and creds[0][:2] == (pid, os.getuid()), "guard sender changed")
    return json.loads(raw)


def ticks(pid):
    return int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19])


class ResourceDrain(RuntimeError):
    """The existing resource drain and bounded recovery classification apply."""


class Parent:
    def __init__(self, sock, pid, start, session, gate):
        self.gate = gate
        self.sock, self.pid, self.start, self.session = sock, pid, start, session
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
        check(time.monotonic_ns() <= frame["expires"] and ticks(self.pid) == self.start and
              reply["request"] == frame and reply["state"] == verb and
              0 <= now - reply["slot"] < 1000 and
              reply["exchange"] <= reply["receive"] <= reply["slot"] and
              0 <= now - reply["exchange"] <= 2000, "stale or unbound admission acknowledgement")

        check(not select.select([self.sock], [], [], 0)[0], "duplicate guard acknowledgement")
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
            raise ResourceDrain("lifecycle or resource telemetry failed")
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
            raise ResourceDrain("resource policy requires drain")
        if pulse:
            self.event = event
            self.exchange("block", event)
        elif self.event:
            verb = "hold" if self.policy.probation else "release"
            self.exchange(verb, self.event)
            if verb == "release":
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

    def poll(self):
        value = self.read()
        if self.previous != value:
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
            check(frame == {"resume":self.release} and time.monotonic_ns() <= self.release["expires"],
                  "unbound release confirmation")
            self.event = self.release = None
            self.confirmed = False
            return
        check(isinstance(frame,dict) and set(frame)=={"verb","event","seq","worker","expires","nonce"}
              and type(frame["seq"]) is int and type(frame["expires"]) is int and
              isinstance(frame["nonce"],str) and re.fullmatch("[0-9a-f]{32}",frame["nonce"]),
              "malformed admission challenge")
        age = frame["expires"] - time.monotonic_ns()
        check(0 <= age <= TTL_NS and frame["worker"] == self.identity and
              frame["seq"] == self.seq+1 and frame["event"] == self.event and self.event and
              frame["verb"] in (("hold","release") if self.confirmed else ("block",)),
              "invalid admission request")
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
        try:
            if not self.failed:
                self.poll()
                self.incoming()
        except PeerClosed:
            self.failed = self.disconnected = True
        except (OSError, RuntimeError, ValueError, KeyError, TypeError):
            self.failed = True
        if self.event and (not quote or not 0 <= wall()-quote["exchange_ms"] <= 2000):
            self.failed = True
        blocked = publishing or self.failed or self.event is not None or self.startup or p.draining or bool(quote and quote.get('capture_entry_veto'))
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
                try:
                    self.poll()
                    self.incoming()
                except PeerClosed:
                    self.failed = self.disconnected = True
                except (OSError, RuntimeError, ValueError, KeyError, TypeError):
                    self.failed = True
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
            if action and hasattr(engine.clock,'origin'):
                action['continuity_policy']='bounded-causal-l1-v2'
                action['capture_entry_veto']=bool(quote and quote.get('capture_entry_veto'))
                action['feature_origin']=engine.clock.origin
                action['original_strict_eligible']=engine.clock.strict==18001
            flush = bool(self.request or action or events or cancels or t % 500 == 0)
            p.journal.record_cohort(t,quote,action,cancels+events,engine.snapshot() if flush else None,flush)
            check(not engine.faulted, "account processor fault")
        except BaseException:
            p.failed = True
            raise
        try:
            if any(e["event"] in ("entry","signal") for e in events):
                # If the physical counter changed during durable commit, ordering cannot
                # be proved. Preserve the committed transaction and refuse continuation.
                self.poll()
                if self.event:
                    self.failed = True
            if self.request and not self.failed:
                self.poll()
                r = self.request
                check(quote and quote["exchange_ms"] <= quote["receive_ms"] <= t and
                      0 <= wall()-quote["exchange_ms"] <= 2000 and time.monotonic_ns() <= r["expires"]
                      and not p.journal.db.in_transaction, "uncommitted, stale or missing veto")
                send_frame(self.sock, dict(request=r,state=r["verb"],slot=t,
                          exchange=quote["exchange_ms"],receive=quote["receive_ms"]))
                self.seen_at = time.monotonic()
                self.confirmed = True
                if r["verb"] == "release":
                    self.release = r
                self.request = None
        except (OSError, RuntimeError, KeyError, ValueError, TypeError):
            self.failed = True
        self.startup = False
        if self.failed:
            p.begin_drain()
        return action, cancels+events
