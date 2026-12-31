"""Refuse further delivery when the proposed shadow's FIFO is already full."""
import asyncio,json,queue,sys,threading
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
import qualification as q
q.arm.bind(q.BASE.parents[1])
from shadow_trial import LocalConnection
from shadow_adapter import record
folder=out/'private/terminal-overflow';folder.mkdir()
start=(q.arm.wall()//100+2)*100
fifo=queue.Queue(1)
fifo.put_nowait('prior frame')
try:
    asyncio.run(record(LocalConnection(),start,10,'disposable',fifo,threading.Event(),folder,stop_on_overflow=True))
except RuntimeError as exc:
    assert str(exc)=='shadow capture FIFO overflow'
else:
    raise AssertionError('shadow continued after overflow')
offers=[json.loads(line) for line in (folder/'offers.jsonl').read_text().splitlines()]
assert len(offers)==1 and offers[0][0]==0 and offers[0][2] is False and fifo.get_nowait()=='prior frame' and fifo.empty()
print(json.dumps(dict(terminal_overflow=True,attempts=1,overwritten=0)))
