import json
import telemetry
from continuity import Captures
from endpoint_clock import EndpointClock
from five_worker import (asyncio, os, time, shutil, Tape, LiveRisk, ActiveProcessor,
    append_event, collect, operational_monitor, now_ms, require, protected_reserve, panel, close_reader)
from veto import Worker, counters
def report_admission(ident,failure,sequence,checkpoint,header):
    change=failure["change"]
    telemetry.report("worker",ident["pid"],ident["start_ticks"],ident["session_id"],sequence,
        (failure["monotonic_ns"],failure["utc_ms"]),"admission",
        ["additional_swap_event" if failure["predicate"]=="additional worker swap event" else "other_validation"],
        "entries_prohibited",prior={"swap_pages":change[0]} if change else None,
        current={"swap_pages":change[1]} if change else None,checkpoint=checkpoint,prepared=header,details=failure)

async def _serve(journal, models, mean, std, probe, connect, stop, drain_bytes,
                 lifecycle, panel_dir, state, *, channel, gate, counter_reader=counters):
    """Cold public reader and guarded active loop based on upstream active_worker.py."""
    folder = journal.folder
    collector_stop, monitor_stop = asyncio.Event(), asyncio.Event()
    reader = monitor = processor = None
    tape, active, stats = Tape(), {}, {"accepted": 0, "reconnects": 0}
    risk = LiveRisk()
    health = dict(allow_new=False, draining=False, alerts=["initializing"],
                  updated_monotonic=time.monotonic())
    clean = False
    changes=telemetry.Changes();capture=None
    try:
        capture=Captures()
        processor = ActiveProcessor(journal, models, mean, std)
        processor.engine.clock=EndpointClock(mean,std,journal.db,journal.session_id)
        graceful_requested = False
        admission = Worker(channel, processor, gate, counter_reader)
        ident = dict(pid=os.getpid(), start_ticks=lifecycle.ticks, session_id=journal.session_id)
        try:failure_header=telemetry.envelope("worker",ident["pid"],ident["start_ticks"],ident["session_id"])
        except OSError:failure_header=None
        reported_failure=False
        append_event(folder, "process_events.jsonl", dict(
            utc_ms=now_ms(), event="start", scope="active", prior_state=state, **ident))
        monitor = asyncio.create_task(operational_monitor(
            probe, risk, health, monitor_stop, folder, lifecycle))
        target, next_disk, draining = (now_ms()//100+1)*100, 0., None
        require(target > journal.last, "clock moved backward across restart")
        while True:
            await asyncio.sleep(max(0, (target - now_ms())/1000))
            t = now_ms()//100*100
            require(t >= target-100, "clock regressed")
            if t < target:
                continue
            if monitor.done() or time.monotonic()-health["updated_monotonic"] > 4:
                health.update(allow_new=False, draining=True, alerts=["monitor_unavailable"])
                risk.draining = True
            if time.monotonic() >= next_disk:
                next_disk = time.monotonic()+1
                if shutil.disk_usage(folder).free < max(20*1024**3, protected_reserve())+drain_bytes:
                    health.update(allow_new=False, draining=True, alerts=["disk_drain_allowance_reached"])
                    risk.draining = True
            if (stop.is_set() or health["draining"]) and draining is None:
                draining = time.monotonic()
                processor.begin_drain()
            try:lease_ok=lifecycle.assert_owner() is True
            except Exception:
                changes.lease_error("writer_lease_check_raised",t)
                raise
            if not lease_ok:changes.lease_error("writer_lease_lost",t)
            require(lease_ok,"lost original writer lease")
            graceful_requested |= stop.is_set() and not admission.failed
            clock=processor.engine.clock
            frames=await capture.current(t,clock.last,now_ms)
            actual=frames.get(t)
            q=actual[1] if actual else None
            if actual:stats.update(accepted=actual[2],reconnects=actual[3])
            # Evidence may arrive too late for execution. Keep it feature-only.
            if q is not None and (now_ms()>=t+100 or now_ms()-q["exchange_ms"]>2000):q=None
            clock.frames=dict(frames)
            admission.tick(t,q,now_ms,allow_new=q is not None and admission.startup_ready(health) and health["allow_new"] and draining is None)
            if draining is not None:
                changes.note((['parent_stop'] if stop.is_set() else [])+list(health['alerts']),t,target,health,q)
            if admission.failed:
                stop.set()
                if not reported_failure and failure_header is not None:
                    reported_failure=True
                    report_admission(ident,admission.first_failure,999,None,failure_header)
            if t % 500 == 0:
                e = processor.engine
                panel(panel_dir, dict(scope="PAPER ACTIVE", writer_pid=os.getpid(), running=True,
                      last_slot_ms=t, cohorts={k: dict(t0=v["t0"], accounts=len(v["accounts"]))
                      for k,v in e.cohorts.items()}, missed=e.missed, decisions=e.decisions,
                      faulted=e.faulted, accepted_messages=stats["accepted"],
                      reconnects=stats["reconnects"], duplicates=tape.duplicates,
                      rejected=tape.rejected, risk=health))
            if draining is not None:
                if processor.flat():
                    processor.close_clean()
                    processor = None
                    clean = True
                    panel(panel_dir, dict(scope="PAPER ACTIVE", writer_pid=os.getpid(), running=False,
                          last_slot_ms=t, risk=health, normal_drain=True))
                    if admission.failed and not admission.disconnected and not graceful_requested:
                        raise RuntimeError("clean admission drain "+json.dumps(admission.first_failure,sort_keys=True,separators=(",",":")))
                    return dict(status="active_paper_clean_drain", last_timestamp_ms=t, feed=stats)
                require(time.monotonic()-draining <= 660, "drain incomplete, preserve for recovery")
            target = t+100
    finally:
        monitor_stop.set()
        if capture is not None:capture.db.close()
        try:
            if reader is not None:
                await close_reader(reader, collector_stop, active)
        finally:
            try:
                if monitor is not None:
                    await monitor
            finally:
                if processor is not None:
                    processor.abort()
                if "ident" in locals():
                    failure=admission.first_failure
                    if failure:
                        report_admission(ident,failure,1000,t if clean else None,failure_header)
                    append_event(folder, "process_events.jsonl", dict(
                        utc_ms=now_ms(), event="loop_exit", normal_drain=clean, first_admission_failure=failure,scope="active", **ident))
                    changes.finish(ident,clean,t if clean else None)
