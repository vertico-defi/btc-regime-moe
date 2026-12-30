"""Show disposable progress and its most recent host guard sample."""
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
import time

def utc(t):return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%H:%M:%S UTC')
def read(path):
    return json.loads(path.read_text()) if path.is_file() else {}
def last(path):
    if not path.is_file():return {}
    with path.open('rb') as f:
        f.seek(max(0,path.stat().st_size-4096))
        rows=f.read().splitlines()
    for row in reversed(rows):
        try:return json.loads(row)
        except (ValueError,TypeError):pass
    return {}

def show(root):
    cfg=read(root/'config.json')
    print('Driver',read(root/'private/status.json'))
    for name in cfg['arms']:
        folder=root/'private'/name
        run=read(folder/'run.json');done=read(folder/'outcome.json')
        if not run:
            print(name,done.get('status','waiting'));continue
        p=read(folder/'progress.json');guard=last(folder/'health.jsonl')
        status=done.get('status','scheduled' if time.time()*1000<run['start'] else 'running')
        print(name,status,utc(run['start']),'to',utc(run['end']),
              '| processed',done.get('processed',p.get('processed',0)),'of',cfg['duration_minutes']*60000//cfg['slot_ms'],
              '| last sampled eligible',p.get('eligible',0),'| last sampled warm-up streak',p.get('streak',0),'of',cfg['warmup_slots'])
        print('  guard',guard.get('alerts'), '| free GiB',round(guard.get('free',0)/1024**3,2),
              '| production heartbeat',utc(guard['production_slot']) if guard else 'unknown')
        if (folder/'failure.json').exists():print('  stop reason',read(folder/'failure.json').get('error'))
if __name__=='__main__':show(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent)
