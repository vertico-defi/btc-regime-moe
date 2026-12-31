"""Read-only proposal verification at the implementation and evidence roots."""
from pathlib import Path
import hashlib,json,sys
D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main(base):
    from reference import show
    import subprocess
    sys.path.insert(0,str(base/'amendment'))
    from release_pair import fingerprint
    p=json.loads((D/'proposal.json').read_bytes())
    assert p['purpose']=='review-only' and p['scope']=='instrumentation-only'
    assert all(sha(D/'private/review-host'/n)==v for n,v in p['release']['files'].items())
    assert fingerprint(D/'private/review-host')==p['release']['review_tree']
    assert fingerprint(base/'host')==p['release']['predecessor_tree']
    assert sha(base/'recovery/recover.py')==p['release']['unchanged_recovery']
    assert sha(D/'results.json')==p['results_sha256']
    assert sha(D/'PROPOSAL.md')==p['instructions_sha256']
    for n,h in p['bound_implementations'].items():assert Path(n).name==n and sha(D/n)==h
    show(base)
    print('Proposal and staged release verified; no authority or service operation invoked.')
    print('Plan SHA-256',sha(D/'proposal.json'))
if __name__=='__main__':
    sys.path.insert(0,str(D))
    main(Path(sys.argv[1]).resolve())
