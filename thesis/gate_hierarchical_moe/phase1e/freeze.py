"""Freeze Phase 1E scientific design and dependency fingerprints before E scoring."""
from pathlib import Path
import hashlib,json,os,zipfile,datetime,platform,sys
P=Path(__file__).resolve().parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';B=ROOT/'experiments/gate_hierarchical_moe_phase1b_20261219';D=ROOT/'experiments/gate_hierarchical_moe_phase1d_20261219T175034Z'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
assert sha(A/'gate_hierarchical_moe_phase1_review.zip')=='80798dfcb0abbb631dfd750dfbe7f72ae50bf65b95368dc2351c5a99a4b9887a'
assert sha(B/'phase1b_review.zip')=='9b68f8881d8e7319124c1fcebaf7985b9b3ab2273fca43b16c84a5002d975922'
with zipfile.ZipFile(A/'gate_hierarchical_moe_phase1_review.zip') as z:am={x['path']:x['sha256'] for x in json.loads(z.read('MANIFEST.json'))}
with zipfile.ZipFile(B/'phase1b_review.zip') as z:bm={x['path']:x['sha256'] for x in json.loads(z.read('MANIFEST.json'))}
old=json.loads((B/'RUN_MANIFEST.json').read_text());source={}
for fold in (1,2,3):
 for seed in (42,43,44):
  p=A/f'runs/phase1/fold{fold}_seed{seed}';q=B/f'runs/fold{fold}_seed{seed}/budget50/shared_predictions.npz'
  for name in ('breakout_best.pt','transforms.json'):
   x=p/name;h=sha(x);assert h==old['files'][str(x)];source[str(x)]=h
  x=p/'predictions_e.npz';h=sha(x);assert h==am[str(x.relative_to(A))];source[str(x)]=h
  h=sha(q);assert h==bm[str(q.relative_to(B))];source[str(q)]=h
for p in (P/'PROTOCOL.md',P/'prepare.py',P/'simulator.py',P/'replay_stage.py',P/'pilot.py',P/'pilot_worker.py',P/'report.py',P/'finalize.py',P/'production.py',P/'grid_verify.py',P/'freeze.py',P/'test_phase1e.py',P/'test_simulator.py',P/'test_simulator_real.py',P/'test_simulator_reference.py',D/'phase1d_diagnostic_review.zip'):
 source[str(p)]=sha(p)
assert source[str(D/'phase1d_diagnostic_review.zip')]=='ff19e1e4fd78b9b089ec6e3d3ce82f103190b69bddaf8df0615705061e11231c'
record={'run_id':P.name,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'primary':'calibrated linked Sharpe P2-Q','folds':[1,2,3],'seeds':[42,43,44],'arms':['P0','P1','P2','Q','QD'],'modes':['raw','calibrated'],'expected_paths':90,'bootstrap_draws':5000,'bootstrap_seed':20261219,'bootstrap_blocks_days':[3,7,14],'fees':0,'entry_delay_ms':100,'exit_delay_ms':100,'horizon_ms':600000,'barrier_fraction':.005,'position_constraints':'short/flat/long; no reversal; one open position','calibration':'Phase1 C-only positive-slope BFGS, penalty 1e-4; QD inherits Q in D','source_hashes':source,'phase1_split_manifest':json.loads((A/'split_manifest.json').read_text()),'phase1d_cutoffs_and_thresholds':{'splits':json.loads((D/'CONFIG_FROZEN.json').read_text())['splits'],'thresholds':json.loads((D/'CONFIG_FROZEN.json').read_text())['thresholds']},'python':sys.version,'platform':platform.platform()};target=P/'CONFIG_FROZEN.json'
if target.exists():
 old=json.loads(target.read_text());assert old['source_hashes']==source,'frozen source mismatch';print('FROZEN_MANIFEST_REUSED',flush=True)
else:
 tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(record,indent=2));os.replace(tmp,target);print('DESIGN_FROZEN',len(source),'inputs',flush=True)
