"""Enumerate protocol-required labels; pending entries are never deployable."""
import itertools,json,os
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SEEDS=(42,43,44)
def catalog():
 rows=[]
 def add(phase,variant,screen='native',seed=None,gate=None,**extra):
  parts=[phase,variant,screen]
  if seed is not None:parts.append('e'+str(seed))
  if gate is not None:parts.append('g'+str(gate))
  key='.'.join(parts)
  rows.append({'key':key,'phase':phase,'variant':variant,'screen':screen,'fold':3,'upstream_seed':seed,'gate_seed':gate,'status':'pending','reason':'source lineage, live adapter and historical parity not yet verified',**extra})
 for arm,cal,e in itertools.product(('trend','reversion','fixed','constant','affine','neural','unrestricted'),('raw','calibrated'),SEEDS):add('1',arm,cal,e)
 for arm,head,budget,cal,e in itertools.product(('affine','nonlinear'),('real','neutral'),(50,300),('raw','calibrated'),SEEDS):add('1B',f'{arm}.{head}.budget{budget}',cal,e)
 for phase,variants,modes in [('1E',('P0','P1','P2','Q','QD'),('00','11')),('1F',('P2','Q','QD'),('00','10','01','11'))]:
  for v,mode,e in itertools.product(variants,modes,SEEDS):add(phase,v,mode,e,calibration_bits=mode)
 for phase,variants in [('2',('T','M','F','K','A','N','A0','N0','U')),('3A',('E1','E2','E3','E4','F','K','A','N','S','U')),('3B',('Ff','Af','Nf','Fj','Aj','Nj','Sf','Sj','U'))]:
  for v,e in itertools.product(variants,SEEDS):add(phase,v,seed=e)
 for v,screen,e in itertools.product(('F','A','N','S','Aj','Nj'),('native','p10','p15','p20','p30','p40','p50'),SEEDS):add('3C',v,screen,e)
 for v,e in itertools.product(('Aj_eq','Nj_eq'),SEEDS):add('3C',v,seed=e)
 for v,screen,e in itertools.product(('F','A','N'),('native','p20','value','matched'),SEEDS):add('3D',v,screen,e)
 for x,v,screen,e in itertools.product(('X0','X1','X2','X3'),('F','A','N'),('native','p20'),SEEDS):add('4A',x+'.'+v,screen,e)
 for phase,configs in [('4B',('X1','X2')),('5A',('X1','X1H'))]:
  for x,v,e,g in itertools.product(configs,('A','N'),SEEDS,SEEDS):add(phase,x+'.'+v,'p20',e,g)
 for phase,variants in [('5B',('E1','E2','E3','E4','E5','E6','F4','Z6','F6','K4','K6','ACT6','OP','OL','S')),('5C',('E1','K6','K6N')),('6A',('G','GC','H','S','P'))]:
  for v,e in itertools.product(variants,SEEDS):add(phase,v,'p20',e)
 counts=Counter(r['phase'] for r in rows);expected={'1':42,'1B':48,'1E':30,'1F':36,'2':27,'3A':30,'3B':27,'3C':132,'3D':36,'4A':72,'4B':36,'5A':36,'5B':45,'5C':9,'6A':15}
 if counts!=expected or len({r['key'] for r in rows})!=621:raise ValueError('inventory count or key mismatch')
 return {'schema':'phase-qualified-expected-labels-v1','scope':'protocol enumeration only; not authenticated deployment evidence','expected_counts':expected,'total_expected':621,'labels':rows,'additional_strategy_search':'pending','alias_assessments':'pending','fresh_reference_accounts':'pending','production_enrollment':'not authorized until all required checks pass'}
def main():
 path=ROOT/'MODEL_INVENTORY.json';data=(json.dumps(catalog(),sort_keys=True,indent=2)+'\n').encode();fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':'expected_labels_enumerated_only','count':621,'path':str(path)}))
if __name__=='__main__':main()
