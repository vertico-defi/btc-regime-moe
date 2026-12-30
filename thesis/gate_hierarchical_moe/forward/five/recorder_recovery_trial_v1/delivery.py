"""Stage scoped, sanitized text exports and invoke the established publisher."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import fcntl

HERE=Path(__file__).resolve().parent
PREFIX='thesis/gate_hierarchical_moe/forward/five/recorder_recovery_trial_v1'
SOURCES=['arm.py','comparison.py','deadline_tests.py','delivery.py','driver.py','host_health.py','process_faults.py',
         'progress.py','qualify_tests.py','reconcile.py','report.py','smoke.py','verify.py','PROTOCOL.md','config.json','checksums.json','test-results.json']
def deliver(stage):
    private=HERE/'private'
    co=HERE.parent/'publication-checkout'
    lock=(private/'publication.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX)
    path=private/f'published-{stage}.json'
    if path.exists():return json.loads(path.read_text())
    names=SOURCES if stage=='implementation' else ['REPORT.md','results.json']
    for n in names:assert (HERE/n).is_file()
    subprocess.run(['git','-C',str(co),'sparse-checkout','add',PREFIX],check=True)
    target=co/PREFIX;target.mkdir(exist_ok=True,parents=True)
    files={}
    for n in names:
        data=(HERE/n).read_text()
        if n=='PROTOCOL.md':
            import re
            data=re.sub(r'under `~[^`]*recorder_qualification_[^`]+`','in the private qualification workspace',data)
        if str(Path.home())+'/' in data or ('~'+'/TradingUni') in data:raise ValueError('unsanitized export '+n)
        (target/n).write_text(data)
        files[n]=hashlib.sha256(data.encode()).hexdigest()
    al=private/f'allowlist-{stage}.json';al.write_text(json.dumps([PREFIX+'/'+n for n in names]))
    cmd=[sys.executable,'-I','-B',str(co/'thesis/publication/publish.py'),'--checkout',str(co),'--allowlist',str(al)]
    subprocess.run(cmd+['--dry-run'],check=True,capture_output=True)
    receipt=json.loads(subprocess.check_output(cmd+['--message','Publish independent recorder recovery trial '+stage]))
    receipt['export_sha256']=files
    commit=receipt['commit']
    tip=subprocess.check_output(['git','-C',str(co),'rev-parse','FETCH_HEAD'],text=True).strip()
    assert tip==receipt['remote']
    subprocess.run(['git','-C',str(co),'merge-base','--is-ancestor',commit,tip],check=True)
    for n,h in files.items():
        raw=subprocess.check_output(['git','-C',str(co),'show',tip+':'+PREFIX+'/'+n])
        assert hashlib.sha256(raw).hexdigest()==h
    path.write_text(json.dumps(receipt,indent=2))
    return receipt
