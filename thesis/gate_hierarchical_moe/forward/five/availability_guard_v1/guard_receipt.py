"""First terminal observation for the restored strict parent. No admission or unit-control API."""
import ast
import json
import math
import re
import os
import time

SCHEMA = 'five.strict_parent.failure.v1'
METRICS = ('swap_pages', 'mem_available_kib', 'free_bytes', 'memory_psi', 'io_psi')


def evidence(sample, end_ns):
    return {'sample_end_ns': end_ns, **{key: sample.get(key) for key in METRICS}}


class StrictParent:
    def __init__(self, pid, start_ticks, panel_key, emit=print, clock=time.monotonic_ns):
        self.pid, self.start_ticks, self.panel_key = pid, start_ticks, panel_key
        self.emit, self.clock = emit, clock
        self.sequence = 0
        self.previous = None

    def observe(self, sample, fatal):
        self.sequence += 1
        current = evidence(sample, self.clock())
        if fatal or sample['warnings'] or any(a != 'successor_bootstrap_pending' for a in sample['alerts']):
            failure = dict(schema=SCHEMA, invocation=os.environ.get('INVOCATION_ID'), supervisor=os.getpid(),
                           worker=self.pid, worker_start_ticks=self.start_ticks, panel_key=self.panel_key,
                           sequence=self.sequence, fatal=fatal, warnings=sample['warnings'], alerts=sample['alerts'],
                           previous=self.previous, current=current)
            try:
                self.emit(json.dumps(failure, allow_nan=False, separators=(',', ':')), flush=True)
            finally:
                # The existing drain still begins if encoding or logging failed.
                raise RuntimeError('supervisor requested a guarded drain: '+str(sample['alerts']))
        self.previous = current


def metrics_valid(sample):
    if not isinstance(sample, dict) or set(sample) != set(METRICS) | {'sample_end_ns'}:
        return False
    ints = [sample[k] for k in ('sample_end_ns', 'mem_available_kib', 'free_bytes')]
    if not all(type(v) is int and v >= 0 for v in ints):
        return False
    for key in ('swap_pages', 'memory_psi', 'io_psi'):
        pair = sample[key]
        if not isinstance(pair, list) or len(pair) != 2:
            return False
        if key == 'swap_pages':
            if not all(type(v) is int and v >= 0 for v in pair):
                return False
        elif not all(type(v) in (float, int) and math.isfinite(v) and 0 <= v <= 100 for v in pair):
            return False
    return True


def classify(rows, invocation, now_us, legacy, unit):
    """Narrow the existing classifier to a single corroborated terminal chain."""
    reject = legacy.Assessment('incident evidence unmatched')
    try:
        selected = [(r, r['MESSAGE']) for r in rows if r.get('_SYSTEMD_USER_UNIT') == unit
                    and r.get('_SYSTEMD_INVOCATION_ID') == invocation]
        parsed = [(r,json.loads(msg)) for r,msg in selected if msg.startswith('{')]
        failures = [(r,data) for r,data in parsed if data.get('schema') == SCHEMA]
        clean = [(r,data) for r,data in parsed if data.get('status') == 'active_paper_clean_drain']
        errors = [(r,msg) for r,msg in selected if msg.startswith(legacy.GUARD_PREFIX)]
        denials = [r for r in rows if r.get('_COMM')=='systemd' and r.get('USER_UNIT')==unit and
                   r.get('USER_INVOCATION_ID')==invocation and r['MESSAGE']==unit+': Start request repeated too quickly.']
        if not all(len(group)==1 for group in (failures, clean, errors, denials)):
            return reject
        (parent, failure), (child, checkpoint), (terminal, msg) = failures[0], clean[0], errors[0]
        chain = (parent, child, terminal, denials[0])
        stamps = [int(r['__MONOTONIC_TIMESTAMP']) for r in chain]
        if not (stamps[0]<=stamps[1]<=stamps[2]<stamps[3]<=now_us):
            return reject
        if re.fullmatch('[a-f0-9]{32}', invocation) is None or not chain[0].get('_BOOT_ID') or len({r.get('_BOOT_ID') for r in chain}) != 1:
            return reject
        alerts = ast.literal_eval(msg[len(legacy.GUARD_PREFIX):])
        if (failure['invocation']!=invocation or failure['warnings']!=[] or alerts!=failure['alerts']
            or not isinstance(alerts,list) or not alerts or not all(isinstance(a,str) for a in alerts)
            or not (set(alerts)<=legacy.RESOURCE or set(alerts)==legacy.HEARTBEAT)
            or not isinstance(failure['fatal'],list) or bool(failure['fatal']) and
               (set(alerts)!=legacy.HEARTBEAT or set(failure['fatal'])!={'successor_heartbeat_unconfirmed'})):
            return reject
        if (not all(type(failure[k]) is int and failure[k]>0 for k in ('worker','worker_start_ticks','supervisor','sequence'))
            or failure['worker']==failure['supervisor'] or not isinstance(failure['panel_key'],str) or not failure['panel_key']
            or not parent['_PID']==terminal['_PID']==str(failure['supervisor'])
            or child['_PID']!=str(failure['worker']) or type(checkpoint['last_timestamp_ms']) is not int):
            return reject
        previous, current = failure['previous'], failure['current']
        if not all(metrics_valid(sample) for sample in (previous, current)):
            return reject
        if not previous['sample_end_ns'] < current['sample_end_ns'] <= stamps[0]*1000+999:
            return reject
        if 'swap_activity' in alerts and previous['swap_pages']==current['swap_pages']:
            return reject
        for r,msg in selected:
            if msg.startswith(('RuntimeError:', 'ValueError:', 'OSError:', 'AssertionError:')) and r is not terminal:
                return reject
        return legacy.assess_incident(rows, invocation, now_us)
    except (ValueError, KeyError, TypeError, SyntaxError, AttributeError):
        return reject
