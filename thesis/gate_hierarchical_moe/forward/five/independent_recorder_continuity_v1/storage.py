"""Allocated persistent storage, scoped to the enrolled generation."""
import json,shutil,time
from pathlib import Path
out=Path(__file__).resolve().parent
base=out.parent
project=base.parents[1]
folder=project/'experiments/gate_moe_forward_five/production'
g=folder/json.loads((folder/'generation.json').read_text())['folder']
def allocated(path):
    s=path.stat()
    return s.st_blocks*512
def sample():
    sizes={}
    for p in (g,*g.rglob('*')):
        if p.is_symlink():raise RuntimeError('unexpected journal path alias')
        if not p.exists():continue
        k=p.name if p.parent==g and p.is_file() else 'panels_and_directories'
        sizes[k]=sizes.get(k,0)+allocated(p)
    return dict(utc_ns=time.time_ns(),free_bytes=shutil.disk_usage(g).free,allocated=sizes,
        trial_bytes=sum(allocated(p) for p in (out,*out.rglob('*')) if p.exists()))
if __name__=='__main__':print(json.dumps(sample()))
