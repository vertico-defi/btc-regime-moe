import asyncio,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import public_client as c

class Socket:
 def __init__(self):self.sent=[];self.entered=asyncio.Event();self.closed=False
 async def __aenter__(self):self.entered.set();return self
 async def __aexit__(self,*args):self.closed=True
 async def send(self,value):self.sent.append(json.loads(value))
 async def recv(self):await asyncio.Event().wait()

class Tape:
 def __init__(self):self.invalidated=0
 def accept(self,msg,t):return False
 def invalidate(self,t):self.invalidated+=1

class PublicClientTest(unittest.IsolatedAsyncioTestCase):
 async def test_subscription_and_shutdown(self):
  sock=Socket();stop=asyncio.Event();active={};stats={'accepted':0,'reconnects':0};urls=[]
  def connect(url,**kw):urls.append(url);return sock
  task=asyncio.create_task(c.collect(Tape(),connect,stop,active,stats))
  await asyncio.wait_for(sock.entered.wait(),1)
  while not sock.sent:await asyncio.sleep(0)
  self.assertEqual(urls,[c.URL]);self.assertEqual({k:v for k,v in sock.sent[0].items() if k!='time'},c.SUB)
  await c.close_reader(task,stop,active,grace=1)
  self.assertTrue(sock.closed);self.assertEqual(active,{});self.assertEqual(stats['reconnects'],0)

 async def test_stop_during_reconnect_delay(self):
  stop=asyncio.Event();active={};tape=Tape();stats={'accepted':0,'reconnects':0};calls=[]
  def connect(url,**kw):calls.append(url);raise OSError('synthetic')
  task=asyncio.create_task(c.collect(tape,connect,stop,active,stats))
  while not stats['reconnects']:await asyncio.sleep(0)
  await c.close_reader(task,stop,active,grace=1)
  self.assertEqual(len(calls),1);self.assertEqual(tape.invalidated,1)
 async def test_event_log_failure_fails_closed(self):
  sock=Socket();stop=asyncio.Event();active={};stats={'accepted':0,'reconnects':0}
  def fail(event):raise OSError('synthetic log failure')
  task=asyncio.create_task(c.collect(Tape(),lambda *a,**kw:sock,stop,active,stats,fail))
  with self.assertRaises(c.EventLogError):await asyncio.wait_for(task,1)
  self.assertTrue(sock.closed);self.assertEqual(stats['reconnects'],0)

if __name__=='__main__':unittest.main()
