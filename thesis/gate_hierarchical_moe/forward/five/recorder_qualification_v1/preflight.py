"""Verify sources, host capacity, deterministic comparison and failure cases."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from host_health import Health,Watch

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(cmd,watch):
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as proc:
        while True:
            try:out,err=proc.communicate(timeout=.5);break
            except subprocess.TimeoutExpired:
                try:watch.check()
                except Exception:
                    proc.terminate();proc.communicate();raise
        if proc.returncode:raise ValueError((out+err)[-3500:])
        return out,err

def main(project):
    base=HERE.parent
    review=base/'eligibility_review'
    co=base/'publication-checkout'
    commit='17aedd55fe9e2c4d17a5306882779884fd995575'
    prefix='thesis/gate_hierarchical_moe/forward/five/feature_eligibility_review_v1/'
    files=subprocess.check_output(['git','-C',str(co),'ls-tree','-r','--name-only',commit,'--',prefix],text=True).splitlines()
    for name in files:
        p=co/name
        expected=subprocess.check_output(['git','-C',str(co),'show',commit+':'+name])
        assert p.read_bytes()==expected==(review/p.name).read_bytes()
    source=json.loads((review/'source_manifest.json').read_text())['source_sha256']
    assert all(sha(project/k)==h for k,h in source.items())
    plan=json.loads((Path(os.environ['FROZEN_PLAN'])).read_text())
    for name,h in plan['frozen_parameters'].items():
        p=Path(name)
        assert p.is_relative_to(project/'experiments') and p.name in {'SELECTED.json','selected.npz','COMMIT.json','binding.json','payload.json'} and sha(p)==h
    sys.path.insert(0,str(project/'experiments/gate_moe_forward_five/src'))
    from five_pilot_plan import evaluate
    budget=evaluate()
    assert budget['status']=='pilot_preflight_pass_pending_independent_review'
    minimum=budget['required_free_bytes'];additional=128*1024**2
    private=HERE/'private'
    tests=private/('test-'+str(time.time_ns()))
    tests.mkdir()
    cfg=dict(review_commit=commit,required_free_bytes=minimum,additional_budget_bytes=additional,
             duration_minutes=45,slot_ms=100,warmup_slots=18001,seed=42,source_lead_ms=55,
             source_formula='message(i, actual_exchange_ms)',arms=['A','D'],fifo_slots=8,
             stall_after_slot_index=[20455,23999],stall_ms=245,half_open=True,policy='single attempt per arm; retain interruptions',
             enrollment='matched five synthetic flat accounts at aligned start',python=sys.version,interpreter_sha256=sha(Path(sys.executable)),
             source_sha256={k:sha(HERE/k) for k in ('arm.py','host_health.py','qualify_tests.py','PROTOCOL.md')})
    health=Health(project,minimum+additional)
    watch=Watch(health,tests/'guard.jsonl')
    try:
        for i in range(3):time.sleep(2);watch.check()
        cmd=[sys.executable,'-I','-B']
        _,dep=run(cmd+[str(review/'test_dependencies.py')],watch)
        out,_=run(cmd+[str(review/'recorder_experiment.py'),str(project/'experiments')],watch)
        expected=json.loads((review/'results.json').read_text())['virtual_synthetic']
        assert json.loads(out)==expected
        out,_=run(cmd+[str(HERE/'qualify_tests.py'),str(project),str(tests)],watch)
        watch.check()
        result=dict(dependency_tests=dep.strip(),virtual_all_counts_exact=True,review_files=len(files),
                    checked_sources=len(source),checked_parameters=len(plan['frozen_parameters']),tests=json.loads(out))
        (private/'preflight.json').write_text(json.dumps(result,indent=2))
        with (HERE/'config.json').open('x') as out:json.dump(cfg,out,indent=2)
        print(json.dumps(result),flush=True)
    finally:watch.close()
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
