import fcntl,json,os,pty,select,struct,subprocess,sys,tempfile,termios,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from account import Account
from dashboard_fixture import open_database,sample
from journal import Journal
ROOT=Path(__file__).resolve().parents[1]

class DashboardTest(unittest.TestCase):
 def test_read_only_filter_and_scope(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d);j=Journal(folder,{'id':'viewer-test'},'synthetic');a=Account();a.step(100,'101');state={'timestamp_ms':100,'accounts':{'alpha':a.to_dict()},'decisions':0,'missed':0,'faulted':False};q={'bid':'100','ask':'102','bid_size':'1','ask_size':'1','exchange_ms':100,'receive_ms':100,'id':1};j.record(100,q,None,[],state,True)
   db=open_database(folder)
   try:
    self.assertEqual(sample(db,'alpha')['rows'][0]['equity'],10000.0);self.assertEqual(sample(db,'missing')['matched'],0)
    out=subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'src/dashboard_fixture.py'),str(folder),'--filter','alpha']);self.assertEqual(json.loads(out)['matched'],1)
    with self.assertRaises(Exception):db.execute('DELETE FROM ticks')
   finally:db.close();j.close()
  with self.assertRaises(ValueError):open_database(ROOT.parent/'gate_moe_forward/paper_state')
 def test_terminal_viewer_closes_without_closing_synthetic_writer(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d);j=Journal(folder,{'id':'tty-test'},'synthetic');a=Account();a.step(100,'101');state={'timestamp_ms':100,'accounts':{'alpha':a.to_dict()},'decisions':0,'missed':0,'faulted':False};q={'bid':'100','ask':'102','bid_size':'1','ask_size':'1','exchange_ms':100,'receive_ms':100,'id':1};j.record(100,q,None,[],state,True)
   master,slave=pty.openpty();fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack('HHHH',24,100,0,0));env={**os.environ,'TERM':'xterm'};proc=subprocess.Popen([sys.executable,'-I','-B',str(ROOT/'src/dashboard_tui.py'),d],stdin=slave,stdout=slave,stderr=slave,env=env);os.close(slave)
   try:
    ready,_,_=select.select([master],[],[],5);self.assertTrue(ready);os.read(master,65536);os.write(master,b'q');self.assertEqual(proc.wait(timeout=5),0)
    a.step(200,'101');state['timestamp_ms']=200;state['accounts']['alpha']=a.to_dict();q.update(exchange_ms=200,receive_ms=200,id=2);j.record(200,q,None,[],state,True);self.assertEqual(j.db.execute('SELECT count(*) FROM ticks').fetchone()[0],2)
   finally:
    if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
    os.close(master);j.close()

if __name__=='__main__':unittest.main()
