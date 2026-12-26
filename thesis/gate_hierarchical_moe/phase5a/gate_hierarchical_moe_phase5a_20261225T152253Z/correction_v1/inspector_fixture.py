import subprocess,sys
from pathlib import Path
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p.parent/'phase5a_runner/src'))
from worker5a import Context
ctx=Context()
if not ctx.guard():raise RuntimeError('lost guard')
subprocess.run([sys.executable,'-I','-B',str(p/'test_inspector_hash.py')],check=True,timeout=60)
