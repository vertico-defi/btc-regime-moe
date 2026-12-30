"""Reproduce the six candidate files without editing the authorized predecessor."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
EXPECTED={
    'cold_start.py':'d09e5bcf296a44b0c86fc89429f55d03c0fc234b13d714cc423ae88749cd6ffb',
    'cutover.py':'70d9e89582c74896e765404e87cd326655cabade910fc9bd0d1fe49b7acb3323',
    'successor.py':'50789704318f1908465e6a718caf11ab04fa6b3f229161899f10c0dd5622301e',
    'guarded_loop.py':'7069cc665135d2dae5646720f9c8e37dd1aa4642320b889ce8a1bdbaa338a27a',
}


def build():
    source=(BASE/'package/five_worker.py').read_bytes()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        folder=Path(tmp)
        for name,expected in EXPECTED.items():
            raw=(source[source.index(b'async def _serve('):] if name=='guarded_loop.py'
                 else (BASE/'host'/name).read_bytes())
            if hashlib.sha256(raw).hexdigest()!=expected:
                raise RuntimeError('predecessor changed: '+name)
            (folder/name).write_bytes(raw)
        subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str(HERE/'enrolled.patch')],
                       cwd=folder,check=True)
        shutil.copyfile(BASE/'recovery/shadow_swap.py',folder/'shadow_swap.py')
        shutil.copyfile(HERE/'veto.py',folder/'veto.py')
        out=HERE/'staged'
        out.mkdir(mode=0o700,exist_ok=True)
        for name in (*EXPECTED,'shadow_swap.py','veto.py'):
            path=folder/name
            compile(path.read_bytes(),name,'exec')
            if not (out/name).exists() or (out/name).read_bytes()!=path.read_bytes():
                path.replace(out/name)


if __name__=='__main__':build()
