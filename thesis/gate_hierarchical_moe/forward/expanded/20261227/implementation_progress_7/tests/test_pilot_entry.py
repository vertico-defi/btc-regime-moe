import asyncio,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import pilot_entry
ROOT=Path(__file__).resolve().parents[1]

class PilotEntryTest(unittest.IsolatedAsyncioTestCase):
 async def test_duplicate_launch_rejected_before_model_loading(self):
  base=ROOT/'pilot';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   started=asyncio.Event();release=asyncio.Event()
   async def stub(folder):started.set();await release.wait()
   with patch.object(pilot_entry,'execute_owned',stub):
    first=asyncio.create_task(pilot_entry.execute(d));await asyncio.wait_for(started.wait(),1)
    try:
     with self.assertRaises(BlockingIOError):await pilot_entry.execute(d)
    finally:release.set();await first
 async def test_legacy_and_arbitrary_paths_are_rejected(self):
  with self.assertRaises(ValueError):pilot_entry.safe_folder(ROOT.parent/'gate_moe_forward/paper_state')

if __name__=='__main__':unittest.main()
