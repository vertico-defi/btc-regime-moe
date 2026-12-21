"""Bounded Phase 2 provenance checks; never read market bytes from 2026."""
import datetime as dt, hashlib, json, os, sys, time, zipfile
from pathlib import Path
P=Path(__file__).resolve().parent.parent; ROOT=P.parents[1]; A=ROOT/'experiments/gate_hierarchical_moe'; E=ROOT/'experiments/gate_hierarchical_moe_phase1e_20261219T191902Z'; F=ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z'
BASE=1625097600000; STOP=1767225600000; STEP=60000; NROW=(STOP-BASE)//STEP
EXPECTED={'features.csv':'9e0c21e07731e04d7cce35d684557920f71a6e4dc5c4609434004449d639580d','phase0_corrected.csv':'8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4'}
REFS={A/'RUN_MANIFEST.json':'f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf',A/'split_manifest.json':'cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f',E/'phase1e_trading_review_small.zip':'5823dfe117d9104404107bef63a4d8fc87638bcab838ac1f27700e2919a106df',F/'phase1f_calibration_review_small.zip':'e0d751c822956757339ef8852282f0ca7daa625fc0edd1b544c938ddb2ff56ff'}
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def event(phase,**kw):
 d={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'phase':phase,**kw};tmp=P/'status.tmp';tmp.write_text(json.dumps(d,indent=2)+'\n');os.replace(tmp,P/'status.json')
 with (P/'events.jsonl').open('a') as f:f.write(json.dumps(d)+'\n')
 print(json.dumps(d),flush=True)
def verify_zip(p):
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None; rows=json.loads(z.read('MANIFEST.json')); names=z.namelist();assert len(names)==len(set(names))==len(rows)+1 and set(names)-{'MANIFEST.json'}=={x['path'] for x in rows}
  for x in rows:
   b=z.read(x['path']);assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
  return len(rows)
def prefix(p):
 # A source read can contain no more bytes than remaining newline delimiters;
 # thus it cannot pass the required physical line boundary even on appended data.
 h=hashlib.sha256();left=NROW+1;pending=b'';count=0;first=last=None;header=None;nbytes=0
 with p.open('rb',buffering=0) as f:
  while left:
   b=f.read(min(262144,left));assert b,'unexpected EOF';h.update(b);nbytes+=len(b);left-=b.count(b'\n');assert left>=0
   lines=(pending+b).split(b'\n');pending=lines.pop()
   for line in lines:
    if count==0:
     header=line.split(b',');assert b'decision_utc_ms' in header;col=header.index(b'decision_utc_ms')
    else:
     value=int(line.split(b',',col+1)[col]);expected=BASE+(count-1)*STEP
     assert value==expected,(p.name,count,value,expected)
     if first is None:first=value
     last=value
    count+=1
 assert not pending and count==NROW+1 and first==BASE and last==STOP-STEP
 actual=h.hexdigest();assert actual==EXPECTED[p.name],(p.name,actual)
 return {'sha256':actual,'bytes':nbytes,'rows':count-1,'first_ms':first,'last_ms':last,'exclusive_stop_ms':STOP}
def grid():
 manifest_path=A/'data/midpoint_hashes.json'; manifest=json.loads((A/'RUN_MANIFEST.json').read_text()); assert digest(manifest_path)==manifest['files']['data/midpoint_hashes.json']; meta=json.loads(manifest_path.read_text()); path=ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat';rows=[];offset=0
 with path.open('rb',buffering=0) as f:
  for month,item in meta['months'].items():
   size=item['bytes']
   if '2021-12'<=month<='2025-12':
    f.seek(offset);h=hashlib.sha256();left=size
    while left:
     b=f.read(min(4*1024*1024,left));assert b;left-=len(b);h.update(b)
    assert h.hexdigest()==item['sha256'],month
    rows.append({'month':month,'bytes':size,'sha256':h.hexdigest()});event('grid_verification',completed=len(rows),month=month,expected=49)
   offset+=size
 assert len(rows)==49 and rows[0]['month']=='2021-12' and rows[-1]['month']=='2025-12'
 return rows
def main():
 start=time.monotonic();event('reference_verification')
 for p,h in REFS.items():assert digest(p)==h,p
 zipcounts={p.name:verify_zip(p) for p in (E/'phase1e_trading_review_small.zip',F/'phase1f_calibration_review_small.zip')}
 event('bounded_csv_verification',file='features.csv');c={}
 for name in EXPECTED:
  c[name]=prefix(A/'data'/name);event('bounded_csv_verified',file=name,rows=c[name]['rows'])
 g=grid();out={'status':'pass','protocol_sha256':digest(P/'PROTOCOL.md'),'references':{p.name:h for p,h in REFS.items()},'zip_manifest_members':zipcounts,'csv_prefixes':c,'grid_months':g,'grid_2026_bytes_read':False,'elapsed_seconds':time.monotonic()-start};(P/'review/input_verification.json').write_text(json.dumps(out,indent=2)+'\n');event('input_verification_complete',grid_months=len(g),elapsed_seconds=out['elapsed_seconds'])
if __name__=='__main__':
 try:main()
 except Exception as e:event('input_verification_blocked',error=type(e).__name__,detail=str(e));raise
