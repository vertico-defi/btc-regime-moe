from pathlib import Path
import hashlib,json,subprocess,sys

def sha(data):return hashlib.sha256(data).hexdigest()
def verify(base,prior):
    co=base/'publication-checkout';prefix='thesis/gate_hierarchical_moe/forward/five/'
    old='7e2b62c7db0aadf80b0a6e8e8c23a5dbadc375f5';new='f652c0a437b7ddbb145681091f0236ca25c9e634'
    def blob(commit,sub,name):
        return subprocess.check_output(['git','-C',str(co),'show',commit+':'+prefix+sub+'/'+name])
    def bounded(name):return blob(old,'bounded_swap_rehearsal_v1',name)
    exports=json.loads(bounded('EXPORT_MANIFEST.json'))['files']
    for n,v in exports.items():
        p=base/'amendment'/n
        if not p.exists():p=base/'recovery'/n
        assert sha(p.read_bytes())==v['source_sha256'] and sha(bounded(n))==v['export_sha256'],n
    def trial(n):return blob(new,'recorder_recovery_trial_v1',n)
    checked=json.loads(trial('checksums.json'))
    bindings=json.loads(trial('publication-bindings.json'))['sanitized_files_with_distinct_digests']
    for n,h in checked.items():
        assert sha((prior/n).read_bytes())==h
        assert sha(trial(n))==(bindings[n]['export_sha256'] if n in bindings else h)
    for n in ('results.json','REPORT.md','test-results.json'):
        assert (prior/n).read_bytes()==trial(n)
    audit=json.loads((prior/'private/D-evidence.json').read_text())
    for arm in ('D','A'):
        for n,h in json.loads((prior/('private/'+arm+'-evidence.json')).read_text()).items():
            assert sha((prior/'private'/arm/n).read_bytes())==h
    current=json.loads(trial('test-results.json'))['authentication']
    import os
    qual=Path(os.environ['RECORDER_QUALIFICATION'])
    models=json.loads((qual/'versions.json').read_text())
    for n,h in models['source_sha256'].items():assert sha((Path.cwd()/n).read_bytes())==h
    plans=[p for p in base.glob('proposal-*.json') if 'frozen_parameters' in json.loads(p.read_bytes())]
    for p in plans:
        params=json.loads(p.read_bytes())['frozen_parameters']
        rel={str(Path(k).relative_to(Path.cwd())):h for k,h in params.items()}
        if sha(json.dumps(rel,sort_keys=True,separators=(',',':')).encode())==current['parameters_manifest_sha256']:break
    else:raise ValueError('no bound parameter manifest')
    assert all(sha(Path(n).read_bytes())==h for n,h in params.items())
    dep=next((base/'amendment/deployments').iterdir())
    period=json.loads((dep/'candidate-period.json').read_bytes())
    original=json.loads((dep/'rollback-selected.json').read_bytes())
    plan=json.loads((base/'amendment/proposals'/dep.name/'proposal.json').read_bytes())
    assert period['checkpoint']==original['checkpoint'] and original['release']==plan['previous_tree']
    sys.path.insert(0,str(base/'amendment'))
    from release_pair import fingerprint
    assert fingerprint(base/'host')==original['release']
    assert sha((base/'amendment/qualified.json').read_bytes())==plan['rehearsal']
    versions=json.loads(blob('0de1c666012e12425a3318e53b088e44aa147cb0','recorder_qualification_v1','versions.json'))
    assert versions['source_sha256']==models['source_sha256']
    assert versions['executable_sha256']==sha(Path(sys.executable).read_bytes())
    assert sha(json.dumps(plan['files'],sort_keys=True,separators=(',',':')).encode())=='75db26a0e70a83b2f74b6be8aa03cfd70bcb79706dac02bb9cc6d751f6cf9c08'
    rollback=blob(new,'bounded_swap_rehearsal_v1','PRODUCTION_PERIOD.md')
    assert b'Both amended workers drained accounting cleanly' in rollback
    return dict(prior_commit=new,guard_commit=old,guard_files=len(exports),trial_files=len(checked),trial_prefix_seals=2,
                differing_exports=sorted(bindings),frozen_parameters=len(params),rollback_report_sha256=sha(rollback))
if __name__=='__main__':print(json.dumps(verify(*(Path(k).resolve() for k in sys.argv[1:]))))
