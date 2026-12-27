"""Exercise dashboard isolation with a copied synthetic DB and fake heartbeat."""
import json,os,sqlite3,subprocess,sys,threading,time,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
class Tests(unittest.TestCase):
 def test_viewer_does_not_stop_synthetic_heartbeat(self):
  receipt=json.loads((ROOT/'five_realtime_receipt.json').read_text());source=Path(receipt['folder'])
  if receipt['status']!='pass_synthetic_realtime_only' or source.parent!=ROOT/'tmp/synthetic':raise ValueError('invalid fixture')
  folder=ROOT/'tmp/synthetic'/('five_dashboard_test_'+uuid.uuid4().hex);folder.mkdir();old=sqlite3.connect((source/'paper.sqlite3').as_uri()+'?mode=ro',uri=True);new=sqlite3.connect(folder/'paper.sqlite3')
  try:old.backup(new)
  finally:old.close();new.close()
  stop=threading.Event()
  def heartbeat():
   n=0
   while not stop.is_set():
    n+=1;p=folder/'panel.tmp';p.write_text(json.dumps({'running':True,'writer_pid':os.getpid(),'last_slot_ms':100*n,'accepted_messages':n}));os.replace(p,folder/'panel.json');time.sleep(.1)
  worker=threading.Thread(target=heartbeat);worker.start()
  try:
   deadline=time.monotonic()+3
   while not (folder/'panel.json').exists() and time.monotonic()<deadline:time.sleep(.01)
   run=subprocess.run([sys.executable,'-I','-B',str(HERE/'audit_pilot_dashboard.py'),str(folder),'--synthetic'],capture_output=True,text=True,cwd=ROOT,timeout=20)
   self.assertEqual(run.returncode,0,run.stderr);self.assertEqual(json.loads(run.stdout)['status'],'pass_synthetic_dashboard_isolation_only')
  finally:stop.set();worker.join()
if __name__=='__main__':unittest.main()
