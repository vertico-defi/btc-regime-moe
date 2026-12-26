import hashlib,json,sqlite3,tempfile,unittest
from pathlib import Path
from archive.collector import ACCOUNT,AUTHORITY,GENESIS,PROGRAM,collect,setup,unbase58
from codec import ARMS,encode

def base58(b):
 a='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';n=int.from_bytes(b,'big');s=''
 while n:n,r=divmod(n,58);s=a[r]+s
 return '1'*(len(b)-len(b.lstrip(b'\0')))+s

class CollectorTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.db=sqlite3.connect(':memory:');setup(self.db)
  accounts={};rows=[]
  for arm in ARMS:
   for seed in (42,43,44):
    key=f'{arm}.{seed}';accounts[key]=dict(start=100.,cash=110.,position=0,qty=0.,entry=0.,halted=False,last_ms=1000,max_drawdown=.01,trades=1,turnover=2)
    rows.append(dict(model_id=key,seed=seed,position=0,status='available',equity=110.,initial_equity=100.,realized_pnl=10.,unrealized_pnl=0.,cumulative_return=.1,max_drawdown=.01,trades=1,turnover=2,last_inference_ms=999))
  self.snapshot=dict(experiment_id='gate-moe-forward',source_timestamp_ms=1000,snapshot_timestamp_ms=1001,last_inference_ms=999,portfolios=rows)
  self.source=dict(checkpoint=dict(t=1000,accounts=accounts),grid=dict(t=1000,bid='99',ask='101'),signature=dict(start=100.),inference_ms=999)
  self.payload=encode(self.snapshot);self.digest=hashlib.sha256(self.payload).hexdigest();self.seq=1;self.commit='commit';self.begin='begin'
  self.receipt=dict(sequence='1',hash=self.digest,account=ACCOUNT,begin={'signature':self.begin},commit={'signature':self.commit,'slot':'10'})
  self.item=dict(sequence='1',hash=self.digest,snapshot=self.snapshot,source=self.source,commit_signature=self.commit,finalized_slot='10')
  self.hp=self.root/'history';self.rp=self.root/'receipts';self.hp.write_text(json.dumps(self.item)+'\n');self.rp.write_text(json.dumps(self.receipt)+'\n')
 def tearDown(self):self.db.close();self.tmp.cleanup()
 def query(self,method,params):
  if method=='getGenesisHash':return GENESIS
  if method=='getAccountInfo':
   import base64
   raw=bytearray(2640);raw[:8]=b'VRSNAP01';raw[8:40]=unbase58(AUTHORITY);raw[40:48]=(1).to_bytes(8,'little');raw[48:80]=bytes.fromhex(self.digest);raw[124:128]=(1256).to_bytes(4,'little');raw[128:1384]=self.payload
   return {'value':{'owner':PROGRAM,'data':[base64.b64encode(raw).decode(),'base64']}}
  if method=='getTransaction':
   is_begin=params[0]==self.begin;data=bytes([1 if is_begin else 3])+(1).to_bytes(8,'little')+(bytes.fromhex(self.digest) if is_begin else b'')
   return {'slot':9 if is_begin else 10,'blockTime':1000,'meta':{'err':None},'transaction':{'message':{'accountKeys':[AUTHORITY,ACCOUNT,PROGRAM],'instructions':[{'programIdIndex':2,'accounts':[0,1],'data':base58(data)}]}}}
  raise AssertionError(method)
 def run_collect(self,query=None):return collect(self.db,self.hp,self.rp,query=query or self.query)
 def test_valid_and_duplicate_idempotence(self):
  self.assertEqual(self.run_collect(),1);self.db.execute("UPDATE cursors SET offset=0 WHERE name='history'");self.db.commit();self.assertEqual(self.run_collect(),0);self.assertEqual(self.db.execute('select count(*) from observations').fetchone()[0],1)
 def test_conflicting_receipt_fails_closed(self):
  self.run_collect();r=dict(self.receipt,hash='0'*64);self.rp.write_text(self.rp.read_text()+json.dumps(r)+'\n')
  with self.assertRaisesRegex(ValueError,'conflicting receipt'):self.run_collect()
 def test_missing_receipt_never_fabricated(self):
  self.rp.write_text('')
  with self.assertRaisesRegex(ValueError,'receipt'):self.run_collect()
  self.assertEqual(self.db.execute('select count(*) from observations').fetchone()[0],0)
 def test_interruption_then_retry(self):
  def interrupted(method,params):
   if method=='getTransaction':raise TimeoutError('simulated RPC timeout')
   return self.query(method,params)
  with self.assertRaises(TimeoutError):self.run_collect(interrupted)
  self.assertEqual(self.db.execute('select count(*) from observations').fetchone()[0],0);self.assertEqual(self.run_collect(),1)
 def test_unavailable_rpc_and_bad_source(self):
  def fail(method,params):raise TimeoutError('unavailable')
  with self.assertRaises(TimeoutError):self.run_collect(fail)
  self.item['source']['checkpoint']['accounts']['F.42']['cash']=999;self.hp.write_text(json.dumps(self.item)+'\n')
  with self.assertRaises(ValueError):self.run_collect()
 def test_append_only(self):
  self.run_collect()
  with self.assertRaises(sqlite3.IntegrityError):self.db.execute('DELETE FROM observations')
if __name__=='__main__':unittest.main()
