"""Serial Phase 4B dispatch under the local guard. Does not launch a process.

Keep the local stage implementations and strict receipt readers together in
a mapping. Stage digests here are pointers to verified artifacts. They are
never a substitute for re-reading those artifacts on every resume.
"""
from dataclasses import dataclass
import re
from types import MappingProxyType
from pathlib import Path
from cross_keys import Key, INHERITED, NEW_CELLS, KEYS, PILOT, cell_keys

@dataclass(frozen=True)
class Step:
    op: str
    key: Key | None = None

    @property
    def name(self):
        return self.op if self.key is None else self.op + '/' + self.key.name

def stages():
    yield Step('authenticate')
    for k in INHERITED:
        yield Step('inherit', k)
    for op in ('diagonal_control','rehearsal','freeze','queue_implementation'):
        yield Step(op)
    for index, cell in enumerate(NEW_CELLS):
        group = cell_keys(*cell)
        for k in group:
            yield Step('gate',k)
            yield Step('forecast',k)
        if index == 0:
            if group != PILOT:
                raise RuntimeError('wrong pilot')
            for op in ('pilot','recovery','config','queue_pilot'):
                yield Step(op)
        for k in group:
            yield Step('annual',k)
    yield Step('verify_all_annual')
    for k in KEYS:
        yield Step('score', k)
    for op in ('diagnostics','analysis','report','science','archive','verify_archive',
               'queue_final_results','verify_publication','verify_final'):
        yield Step(op)

PLAN = tuple(stages())
OPS = frozenset(s.op for s in PLAN)
if len(set(s.name for s in PLAN)) != len(PLAN):
    raise RuntimeError("step identifier collision")

def _digest(value):
    if not isinstance(value,str) or not re.fullmatch('[a-f0-9]{64}',value):
        raise ValueError('expected verified SHA-256 digest')
    return value

def _execute(plan, ops, *, handlers, check, guard, event):
    """Call from the supervised *worker*, under the production singleton.

    guard() must actively verify local run ownership/protection and return True.
    check(step, prior) must read and scientifically validate existing receipts,
    artifacts and dependencies. Return a hex digest or None ONLY for genuinely
    absent/uncommitted work. Any invalid committed state must raise.
    handlers[step.op](step, prior) must commit validated, resumable local work.
    queue_* stages persist reviewed snapshot requests. A network failure is
    handled separately from the durable queue, and never breaks a science stage.
    verify_publication must require independent remote verification of all
    milestones. If pending, raise and retain all preceding science.
    event(step, state) receives starting/reused/verified states. No status
    reported by this function is by itself a completion receipt.
    """
    if set(handlers) != ops or not all(callable(h) for h in handlers.values()):
        raise ValueError('integrate all local stage handlers before dispatch')
    if not all(callable(fn) for fn in (check,guard,event)):
        raise TypeError('missing local checks')
    completed = {}
    prior = MappingProxyType(completed)
    for step in plan:
        if guard() is not True:
            raise RuntimeError('unverified worker protection')
        digest = check(step, prior)
        if digest is not None:
            completed[step.name] = _digest(digest)
            event(step,'reused')
            continue
        if guard() is not True:
            raise RuntimeError('lost worker protection')
        event(step,'starting')
        handlers[step.op](step,prior)
        completed[step.name] = _digest(check(step,prior))
        event(step,'verified')
    return dict(completed)



def execute(*, handlers, check, guard, event):
    """Production always executes the full registered plan, including rehearsal."""
    return _execute(PLAN, OPS, handlers=handlers, check=check, guard=guard, event=event)


def execute_fixture(run_root, fixture_root, *, handlers, check, guard, event):
    """Exercise the shared dispatcher in a private explicitly marked fixture.

    Rehearsal is the only omitted step: including it here would recursively
    invoke another rehearsal. Production cannot supply a replacement plan.
    Fixture callbacks must keep their artifacts under `fixture_root` and must
    use synthetic-only receipts that production validators never accept.
    """
    root=Path(run_root).absolute();fixture=Path(fixture_root).absolute()
    if (not root.is_dir() or root.resolve()!=root or not fixture.is_dir() or
            fixture.resolve()!=fixture or root/'tmp' not in fixture.parents or
            (root/'tmp').resolve()!=root/'tmp'):
        raise ValueError('rehearsal must use a private, non-symlinked fixture under run tmp')
    marker=fixture/'SYNTHETIC_ONLY'
    if marker.is_symlink() or not marker.is_file() or marker.read_text()!='phase4b-synthetic-fixture-v1\n':
        raise ValueError('missing synthetic-only fixture marker')
    plan=tuple(step for step in PLAN if step.op!='rehearsal')
    ops=OPS-{'rehearsal'}
    return _execute(plan,ops,handlers=handlers,check=check,guard=guard,event=event)
