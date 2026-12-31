"""Generate disposable, reviewable copies of exact release sources. Never writes to the input tree."""
import hashlib
from pathlib import Path
import shutil
import sys

def replace(s,a,b):
    if s.count(a)!=1:raise ValueError('source anchor mismatch: '+a[:45])
    return s.replace(a,b)

def instrument_lease(loop):
    # Retain exactly one original check. On failure, buffer only a fixed code.
    line = '            require(lifecycle.assert_owner() is True, "lost original writer lease")'
    replacement = """            try:
                _lease_ok = lifecycle.assert_owner() is True
            except Exception:
                changes.lease_error("writer_lease_check_raised", t)
                raise
            if not _lease_ok:
                changes.lease_error("writer_lease_lost", t)
            require(_lease_ok, "lost original writer lease")"""
    return replace(loop, line, replacement)

def build(base,out):
    here=Path(__file__).resolve().parent
    if out.resolve().is_relative_to(base/'host') or out.exists():raise ValueError('fresh disposable destination required')
    out.mkdir(mode=0o700)
    def source(name,digest):
        raw=(base/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('release input changed')
        return raw.decode()
    s=source('host/successor.py','50789704318f1908465e6a718caf11ab04fa6b3f229161899f10c0dd5622301e')
    s=replace(s,'import uuid','import uuid\nimport telemetry')
    s=replace(s,'        child.close()','        child.close()\n        diagnostic=None')
    s=replace(s,'            while proc.poll()', '            previous=previous_time=None\n            seq=0\n            while proc.poll()')
    s=replace(s,"                if fatal or sample", "                when=telemetry.stamp()\n                seq+=1\n                if fatal or sample")
    s=replace(s,"                    raise RuntimeError('supervisor requested", "                    diagnostic=(previous,previous_time,sample,when,seq,fatal)\n                    raise RuntimeError('supervisor requested")
    s=replace(s,'                host.frozen()', '                previous,previous_time=sample,when\n                host.frozen()')
    s=replace(s,'            proc.wait(timeout=680)','            try:\n                proc.wait(timeout=680)\n            finally:\n                if diagnostic is not None:\n                    telemetry.parent(diagnostic,pid,identity["ticks"])')
    (out/'successor.py').write_text(s)
    cold=source('host/cold_start.py','d09e5bcf296a44b0c86fc89429f55d03c0fc234b13d714cc423ae88749cd6ffb')
    cold=replace(cold,'_space, _serve, stable_binding','_space, stable_binding\nfrom observed_loop import _serve')
    (out/'cold_start.py').write_text(cold)
    worker=source('package/five_worker.py','57cd1250f1e4971037e98dac63a5787d25a7516caf87c5cd25967fa7c38226a7')
    imports=worker[worker.index('import asyncio'):worker.index('def _private_folder')]
    loop=worker[worker.index('async def _serve('):]
    loop=replace(loop,'    clean = False','    changes=telemetry.Changes()\n    clean = False')
    loop=instrument_lease(loop)
    loop=replace(loop,'            processor.tick(t, tape.at(t),', '            quote=tape.at(t)\n            processor.tick(t, quote,')
    loop=replace(loop,'            if t % 500 == 0:', '''            if draining is not None:
                changes.note((['parent_stop'] if stop.is_set() else []) + list(health['alerts']),t,target,health,quote)
            if t % 500 == 0:''')
    # Preserve new terminal errors and use only already-committed checkpoint facts.
    loop+='\n'
    anchor='utc_ms=now_ms(), event="loop_exit", normal_drain=clean, scope="active", **ident))'
    loop=replace(loop,anchor,anchor+'\n                    changes.finish(ident,clean,t if clean else None)')
    (out/'observed_loop.py').write_text('import telemetry\n'+imports+loop)
    shutil.copyfile(here/'telemetry.py',out/'telemetry.py')
    for p in out.glob('*.py'):compile(p.read_bytes(),str(p),'exec')
if __name__=='__main__':build(*(Path(s).resolve() for s in sys.argv[1:]))
