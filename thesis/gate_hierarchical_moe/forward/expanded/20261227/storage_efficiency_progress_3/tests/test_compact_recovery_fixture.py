import json,os,select,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from cohort_engine import CohortEngine
from compact_recovery_fixture import CompactFixture,encode
from synthetic_crash_fixture import Models,quote
ROOT=Path(__file__).resolve().parents[1]
class CompactRecoveryFixtureTest(unittest.TestCase):
 def test_corrupted_identity_dictionary_is_rejected(self):
  import sqlite3
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d)/'journal';e=CohortEngine(Models(),[0]*3,[1]*3);e.arm('fixture',['fixture']);j=CompactFixture(folder,['fixture'],initial=e.snapshot());j.close()
   db=sqlite3.connect(folder/'compact.sqlite3');db.execute("UPDATE models SET identity='wrong' WHERE id=1");db.commit();db.close()
   with self.assertRaisesRegex(ValueError,'identity dictionary'):CompactFixture(folder,['fixture'])
 def test_null_quotes_remain_explicit_and_lossless(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d)/'journal';e=CohortEngine(Models(),[0]*3,[1]*3);e.arm('fixture',['fixture']);j=CompactFixture(folder,['fixture'],initial=e.snapshot())
   try:
    for t in range(0,500,100):
     action,events=e.tick(t,None,lambda:t);j.record(t,None,action,events,e.snapshot())
    expected=e.snapshot();self.assertEqual(j.db.execute('SELECT count(*) FROM open_ticks WHERE bid IS NULL').fetchone()[0],5)
   finally:j.close()
   j=CompactFixture(folder,['fixture'])
   try:self.assertEqual(encode(j.recover()),encode(expected))
   finally:j.close()
 def test_abrupt_kill_replays_compact_records_and_preserves_gap_exit(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d)/'journal';p=subprocess.Popen([sys.executable,'-I','-B',str(ROOT/'src/compact_crash_child.py'),str(folder)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','NUMEXPR_NUM_THREADS':'1'})
   try:
    ready,_,_=select.select([p.stdout],[],[],60);self.assertTrue(ready,'synthetic compact child timed out');line=p.stdout.readline()
    if not line:self.fail('synthetic compact child failed: '+p.stderr.read().decode(errors='replace')[-1000:])
    info=json.loads(line);self.assertEqual(info['status'],'synthetic_compact_ready');p.kill();self.assertEqual(p.wait(timeout=10),-9);j=CompactFixture(folder,['fixture'])
    try:
     self.assertLess(j.last,info['uncommitted_ms']);restored=j.recover();self.assertEqual(encode(restored),(folder/'expected.json').read_bytes());self.assertGreater(j.db.execute('SELECT count(*) FROM market_segments').fetchone()[0],0)
     with self.assertRaises(BlockingIOError):CompactFixture(folder,['fixture'])
     e=CohortEngine(Models(),[0]*3,[1]*3,restored=restored);start=e.last+500;first=[]
     for t in range(start,start+500,100):
      q=quote(t);action,events=e.tick(t,q,lambda:t,allow_new=False);j.record(t,q,action,events,e.snapshot())
      if t==start:first=events
     self.assertEqual([x['event'] for x in first],['gap_start','exit']);self.assertEqual(first[-1]['reason'],'gap');self.assertEqual(j.db.execute('SELECT missing_slots FROM gaps').fetchone()[0],4);expected=e.snapshot()
    finally:j.close()
    j=CompactFixture(folder,['fixture'])
    try:self.assertEqual(encode(j.recover()),encode(expected))
    finally:j.close()
   finally:
    if p.poll() is None:p.kill();p.wait(timeout=10)
    p.stdout.close();p.stderr.close()
