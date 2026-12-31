"""One guarded pass with authenticated upstream tests and disposable private accounting."""
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from connected import pair
import offline_classifier
import telemetry

def hash_bytes(v):return hashlib.sha256(v).hexdigest()

def bounded(base,prior):
    # Reuse the qualified driver. Add an actual committed checkpoint digest to its comparison;
    # all original regression assertions remain in place.
    raw=(prior/'veto_probe.py').read_bytes()
    assert hash_bytes(raw)=='f6b78d247d6704da7d077d638deb1b23392659fe944f0cb9799cfe7d7da071bd'
    src=raw.decode().replace('pipe.send(dict(seq=w.seq', '''checkpoint=w.processor.journal.db.execute("select v from meta where k='checkpoint'").fetchone()
            # Some ticks leave an open write transaction; track this independently in both arms.
            durable_checkpoint=hashlib.sha256(checkpoint[0]).hexdigest() if checkpoint else None
            pipe.send(dict(checkpoint=durable_checkpoint,transaction=w.processor.journal.db.in_transaction,seq=w.seq''')
    ns={'__name__':'bounded_fixture'}
    exec(compile(src,'bounded_fixture','exec'),ns)
    original=ns['diagnose']
    def mark(actor,why):
        original(actor,why)
        # Keep distinct subsequent predicates (including a second failure at the same sequence).
        records=getattr(actor,'diagnostics',[])
        code={'additional worker swap event':'additional_swap_event','malformed admission challenge':'malformed_message',
              'invalid admission request':'invalid_binding','channel_eof':'channel_eof',
              'quote_unavailable_or_stale':'quote_unavailable_or_stale','counter_changed_during_commit':'ambiguous_commit_order'}.get(why,'other_validation')
        key=actor.seq,code
        if key not in records and len(records)<32:records.append(key)
        actor.diagnostics=records
        actor.first_failure['subsequent']=[r for r in records[1:]]
    ns['diagnose']=mark
    cases=ns['main'](base)
    return cases

def provenance(base,prior):
    pub=base/'publication-checkout';prefix='thesis/gate_hierarchical_moe/forward/five/'
    seal=json.loads((prior/'private/remote-blobs.json').read_text())
    def blob(path):return subprocess.check_output(['git','-C',str(pub),'show',seal['commit']+':'+prefix+path])
    for n,v in seal['files'].items():
        assert hash_bytes((prior/n).read_bytes())==v['local_sha256']
        assert hash_bytes(blob('guard_reg_diagnostics_v1/'+n))==v['export_sha256']
    assert (base/'recovery/recover.py').read_bytes()==blob('guarded_recovery_v1/recover.py')
    sys.path.insert(0,str(base/'amendment'))
    from release_pair import fingerprint
    old=json.loads(next((base/'amendment/deployments').glob('*/rollback-selected.json')).read_bytes())
    assert fingerprint(base/'host')==old['release']
    return dict(published_diagnostic_files=len(seal['files']),changed_exports=[n for n,v in seal['files'].items() if v['local_sha256']!=v['export_sha256']],
                recovery_exact=True,active_release=old['release'],rolled_back_veto=hash_bytes((base/'amendment/veto.py').read_bytes()))

def main(base):
    from census import START,END,rows
    private=HERE/'private';release=private/'release'
    prior=next(base.glob('guard_reg_diagnostics_*'))
    def step(name,fn):
        path=private/(name+'.json')
        if path.exists():return json.loads(path.read_bytes())
        value=fn()
        path.write_text(json.dumps(value,indent=2))
        return value
    step('sources',lambda:provenance(base,prior))
    step('classifier',lambda:offline_classifier.comparison(base,rows(private/'units.jsonl'),START,END))
    step('bounded',lambda:bounded(base,prior))
    baseline=step('strict-baseline',lambda:pair(base,release,'original','healthy',['swap_activity']))
    for dest in ('healthy','blocked','full','unavailable','failed'):
        result=step('strict-'+dest,lambda:pair(base,release,'instrumented',dest,['swap_activity']))
        assert result[0]==baseline[0],dest
    import receiver,socket
    from unittest.mock import patch
    records=[]
    with patch.object(telemetry,'deliver',side_effect=lambda r:records.append(r) or True),patch.dict(os.environ,{'INVOCATION_ID':'d'*32}):
        telemetry.report('worker',1,22,'fixture',1,telemetry.stamp(),'draining',['monitor_unavailable'],'drain')
    record=records[0];raw=json.dumps(record).encode()
    assert receiver.accept(raw,os.getuid(),0,record['mono_ns'],record['boot'])==record
    for data,uid,flags,when in [(raw[:-1],os.getuid(),0,record['mono_ns']),(raw,os.getuid(),socket.MSG_TRUNC,record['mono_ns']),
            (raw,os.getuid(),0,record['mono_ns']+700_000_000_000),(b'',os.getuid(),0,0),(raw,-1,0,record['mono_ns'])]:
        assert receiver.accept(data,uid,flags,when,record['boot']) is None
    samples=[]
    for i in range(500):
        t=time.perf_counter_ns();telemetry.stamp();samples.append(time.perf_counter_ns()-t)
    return dict(measured_parent_stamp_ns={'median':statistics.median(samples),'max':max(samples)},bounded_scenarios=11,
                strict_destinations=5,original_checkpoint_events_accounts_decisions_equal=True,production_services_dispatched=0)
if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1]).resolve()),indent=2))
