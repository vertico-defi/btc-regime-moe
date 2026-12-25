import hashlib,json,os,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];P=R.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';S=P/'phase4a_runner/src'
if int(os.environ.get('PHASE4A_GUARD_PID','0'))!=os.getppid():raise RuntimeError('guard identity')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((P/'CODE_MANIFEST.json').read_text())
if sha(P/'CODE_MANIFEST.json')!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('manifest')
for n in ('x0_adopt4a.py','adoption_core.py','x0_seal4a.py','amendment_validation.py'):
 if sha(S/n)!=m['src/'+n]:raise ValueError('source '+n)
sys.path.insert(0,str(S))
import x0_adopt4a,x0_seal4a
if x0_seal4a.verify_active(P)!='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37':raise ValueError('seal')
x=x0_adopt4a.verify_all_adoptions(P)
if x!={'adopted':18,'adopted_experts':12,'adopted_gates':6}:raise ValueError('adoption inventory')
p=R/'receipts/adoption_lineage.json';payload={'status':'pass_adoption_lineage','counts':x,'parent_design_sha256':'4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37'};tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(payload,sort_keys=True)+'\n');os.replace(tmp,p);print(json.dumps(payload))
