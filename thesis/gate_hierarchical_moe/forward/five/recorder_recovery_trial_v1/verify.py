"""Authenticate prior private and exported sources against the pinned Git object."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import sqlite3

HERE=Path(__file__).resolve().parent
def sha(data):return hashlib.sha256(data).hexdigest()
def settings():
    import numpy
    from threadpoolctl import threadpool_info
    pools=[(x['internal_api'],x['num_threads']) for x in threadpool_info()]
    nice=os.getpriority(os.PRIO_PROCESS,0)
    io=subprocess.check_output(['ionice','-p',str(os.getpid())],text=True).strip()
    assert sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:2]==(3,11)
    assert nice==19 and io=='idle' and pools and all(n==1 for _,n in pools)
    assert all(os.environ[k]=='1' for k in ('MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'))
    return dict(python=sys.version.split()[0],sqlite=sqlite3.sqlite_version,nice=nice,io=io,pools=pools)
def verify(project):
    old=Path(os.environ['RECORDER_BASELINE'])
    co=HERE.parent/'publication-checkout'
    cfg=json.loads((HERE/'config.json').read_text())
    prefix='thesis/gate_hierarchical_moe/forward/five/recorder_qualification_v1'
    def git(*args):return subprocess.check_output(['git','-C',str(co),*args])
    def blob(n):return git('show',cfg['prior_commit']+':'+prefix+'/'+n)
    exported={n.split('/')[-1]:sha(blob(n.split('/')[-1])) for n in git('ls-tree','-r','--name-only',cfg['prior_commit'],'--',prefix).decode().splitlines()}
    assert len(exported)==14
    prior=json.loads(blob('config.json'))
    assert sha((old/'PROTOCOL.md').read_bytes())==prior['source_sha256']['PROTOCOL.md']
    local_protocol=(old/'PROTOCOL.md').read_text()
    assert local_protocol.replace(('~/' + project.name),'the local project').encode()==blob('PROTOCOL.md') or sha(blob('PROTOCOL.md'))==json.loads((old/'private/implementation_export.json').read_text())['PROTOCOL.md']['export']
    for n in ('arm.py','host_health.py','process_faults.py','qualify_tests.py','reconcile.py','progress.py','REPORT.md','results.json','config.json','test-results.json'):
        assert sha((old/n).read_bytes())==exported[n]
    v=json.loads(blob('versions.json'))
    for k,h in v['source_sha256'].items():assert sha((project/k).read_bytes())==h
    assert sha(Path(sys.executable).read_bytes())==v['executable_sha256']
    params=json.loads(Path(os.environ['FROZEN_PLAN']).read_text())['frozen_parameters']
    relative={str(Path(k).relative_to(project)):h for k,h in params.items()}
    assert sha(json.dumps(relative,sort_keys=True,separators=(',',':')).encode())==v['frozen_relative_manifest_sha256']
    for k,h in relative.items():assert sha((project/k).read_bytes())==h
    return dict(source_count=len(v['source_sha256']),parameters=len(params),baseline_blobs=exported,
                private_protocol=prior['source_sha256']['PROTOCOL.md'],runtime=settings(),
                parameters_manifest_sha256=v['frozen_relative_manifest_sha256'],interpreter_sha256=v['executable_sha256'])
if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1]).resolve())))
