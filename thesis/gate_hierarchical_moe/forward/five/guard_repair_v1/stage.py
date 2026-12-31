"""Authenticate the prior export and packet, stage only in a new private sibling."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
D=Path(__file__).resolve().parent
B=Path(sys.argv[1]).resolve();P=D/'private/package';OLD=B/'guard_20261231T090904Z'
bind=json.loads((P/'bindings.json').read_bytes());co=B/'publication-checkout'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(co),*args])
prefix='thesis/gate_hierarchical_moe/forward/five/availability_guard_protocol_v2/'
files=git('ls-tree','-r','--name-only',bind['base'],prefix).decode().splitlines()
assert len(files)==17
for name in files:assert git('show',bind['base']+':'+name)==(OLD/Path(name).name).read_bytes()
subprocess.run([sys.executable,'-IB',str(OLD/'verify_saved.py')],check=True)
for line in (P/'SHA256SUMS').read_text().splitlines():
    sha,name=line.split();assert Path(name).name==name and digest(P/name)==sha
for name in ['connected.py','fixture_child.py',*bind['files']]:
    if name in bind['files']:assert digest(OLD/name)==bind['files'][name]['before']
    out=D/name
    assert not out.exists()
    shutil.copyfile(OLD/name,out)
for dry in (True,False):
    subprocess.run(['patch',*(['--dry-run'] if dry else []),'--batch','--forward','--fuzz=0','-p1'],input=(P/'diagnostics.patch').read_bytes(),cwd=D,check=True)
for name,h in bind['files'].items():assert digest(D/name)==h['after']
shutil.copyfile(P/'test_observer_patch.py',D/'test_observer_patch.py')
subprocess.run([sys.executable,'-IB',str(D/'build.py'),str(B),str(D/'private/release')],check=True)
# Supplementary endpoint lookup only, against the saved minute subset. No new census.
sys.path.insert(0,str(B/'dashboard'));import vqr_five as obs,sqlite3
prod=B.parents[1]/'experiments/gate_moe_forward_five/production'
dbpath,identity=obs._locate_journal(prod)
from contextlib import closing
from collections import Counter
out=Counter()
with closing(sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=.2,isolation_level=None)) as db:
    db.execute('pragma query_only=ON');obs._verify_generation(db.execute("select v from meta where k='signature'").fetchone()[0],identity[0])
    for l in (OLD/'private/minutes.jsonl').read_text().splitlines():
        r=json.loads(l)
        if r['category'] not in ('broken_observation_window','initial_session_warmup'):continue
        row=db.execute('select book_id is not null from ticks where t=?',(r['t'],)).fetchone()
        out[r['category']+' / '+('absent' if row is None else 'valid' if row[0] else 'invalid')]+=1
assert obs._locate_journal(prod)[1]==identity
(D/'endpoint.json').write_text(json.dumps(out,indent=2))
