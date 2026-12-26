import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import acceptance_guard as g

class InspectionAcceptance(unittest.TestCase):
    def test_missing_inspector_rejected_even_with_other_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);ins=p/'inspect.py';ins.write_text('fixture only');(p/'manifest.json').write_text(json.dumps({'src/inspect5b.py':g.sha(ins)}));(p/'evidence.json').write_text('{}');(p/'approval.json').write_text(json.dumps({'status':'accepted_operational_deviation','evidence_sha256':g.sha(p/'evidence.json')}))
            self.assertTrue(g.check_inspector(p/'manifest.json',ins,p/'approval.json',p/'evidence.json'))
            ins.unlink()
            with self.assertRaisesRegex(ValueError,'inspector module missing'):g.check_inspector(p/'manifest.json',ins,p/'approval.json',p/'evidence.json')
    def test_missing_approval_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);ins=p/'inspect.py';ins.write_text('fixture only');(p/'manifest.json').write_text(json.dumps({'src/inspect5b.py':g.sha(ins)}));(p/'evidence.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'has not been accepted'):g.check_inspector(p/'manifest.json',ins,p/'approval.json',p/'evidence.json')
if __name__=='__main__':unittest.main()
