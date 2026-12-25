import os,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(Path(__file__).resolve().parent))
from cross_keys import Key
from context4b import Parent
import torch
torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
p=Parent(R,lambda:int(os.environ.get('PHASE4A_GUARD_PID','0'))==os.getppid())
k=Key(1,42,43,'X1','A');tr,d,b=p.training(k);E=p.evaluation(k)
print('verified real context',k.name,'fit',len(tr['B_fit'].t),'validation',len(tr['B_validation'].t),'C',len(tr['C'].t),'E',len(E.t),'upstream_sha256',d,flush=True)
