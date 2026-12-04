import sys,tempfile
from pathlib import Path
sys.path.insert(0,'src')
from forward_ledger import Ledger

def test_restart():
 with tempfile.TemporaryDirectory() as d:
  path=Path(d)/'ledger.sqlite';a=Ledger(path);t=1_000_000_000_000;f={'v1':100.2,'persistence':100.,'linear':100.1};assert a.forecast(t,f,t+1);a.close()
  b=Ledger(path);assert not b.forecast(t,f,t+2);assert b.outcome(t,{'midpoint':101},t+60_000_000_001);b.close();c=Ledger(path);assert not c.outcome(t,{'midpoint':101},t+60_000_000_002);assert c.db.execute('select count(*) from forecasts').fetchone()[0]==1;assert c.db.execute('select count(*) from outcomes').fetchone()[0]==1
  try:c.forecast(t,{'v1':9},t+3);assert False
  except ValueError:pass
  c.close()
if __name__=='__main__':test_restart();print('durable forecast and outcome restart idempotency passed')
