import importlib,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
class Imports(unittest.TestCase):
 def test_stage_modules_import_without_scientific_execution(self):
  for name in ('parent5b','stageplan5b','receipt5b','scheduler5b','fit_stage5b','rank_stage5b','forecast_stage5b','account_stage5b','annual_lock5b','score_stage5b','canonical5b','diagnostic_stage5b','analysis_stage5b','report5b','inspect5b','pilot5b','recovery5b','recovery_worker5b','config5b','initial5b','science5b','archive5b','offline_verify5b','publish5b','verify5b','publication_stage5b','core_stage5b'):
   with self.subTest(module=name):self.assertIsNotNone(importlib.import_module(name))
if __name__=='__main__':unittest.main()
