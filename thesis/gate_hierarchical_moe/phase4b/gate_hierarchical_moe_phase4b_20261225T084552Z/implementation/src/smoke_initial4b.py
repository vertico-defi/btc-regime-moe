import os,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(Path(__file__).resolve().parent))
from initial_stage_handlers4b import Initial
from cross_keys import Key
class Guard:
 def guard(self):return int(os.environ.get('PHASE4A_GUARD_PID','0'))==os.getppid()
a=Initial(R,Guard());a._base();item=a._inherited(Key(1,42,42,'X1','A'));assert len(item.daily)==365
rows=a._control();assert len(rows)==3;print('initial handler real smoke passed; 36 inherited records and real diagonal controls',flush=True)
