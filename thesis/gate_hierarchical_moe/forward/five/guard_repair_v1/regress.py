from pathlib import Path
import subprocess,sys
d=Path(__file__).resolve().parent
subprocess.run([sys.executable,'-IB',str(d/'test_observer_patch.py')],check=True,timeout=25)
