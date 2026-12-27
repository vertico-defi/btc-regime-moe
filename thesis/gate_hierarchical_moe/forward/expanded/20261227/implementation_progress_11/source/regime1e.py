"""Frozen 1E/1F direction formulas; no calibration or model fitting."""
import csv,hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
from scipy.special import expit,logit
ROOT=Path(__file__).resolve().parents[1];D=ROOT.parent/'gate_hierarchical_moe_phase1d_20261219T175034Z';E=ROOT.parent/'gate_hierarchical_moe_phase1e_20261219T191902Z';F=ROOT.parent/'gate_hierarchical_moe_phase1f_20261220T173246Z'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def member(path,want,name):
 if sha(path)!=want:raise ValueError('review archive identity')
 with zipfile.ZipFile(path) as z:
  if z.testzip() is not None:raise ValueError('review archive CRC')
  records=json.loads(z.read('MANIFEST.json'));entry=[x for x in records if x['path']==name]
  if len(entry)!=1:raise ValueError('archive manifest entry')
  raw=z.read(name)
  if hashlib.sha256(raw).hexdigest()!=entry[0]['sha256'] or len(raw)!=entry[0]['bytes']:raise ValueError('archive member identity')
  return raw
class Models:
 def __init__(self):
  dz=D/'phase1d_diagnostic_review.zip';ez=E/'phase1e_trading_review_small.zip';fz=F/'phase1f_calibration_review_small.zip'
  if sha(fz)!='e0d751c822956757339ef8852282f0ca7daa625fc0edd1b544c938ddb2ff56ff':raise ValueError('1F archive identity')
  dsha='ff19e1e4fd78b9b089ec6e3d3ce82f103190b69bddaf8df0615705061e11231c';esha='5823dfe117d9104404107bef63a4d8fc87638bcab838ac1f27700e2919a106df';config=json.loads(member(dz,dsha,'CONFIG_FROZEN.json'));coeff=list(csv.DictReader(io.StringIO(member(dz,dsha,'results/coefficients.csv').decode())));self.median=float(config['thresholds']['3']);self.gains={r['model']:float(r['gain']) for r in coeff if r['fold']=='3' and r['gain']};self.cal=json.loads(member(ez,esha,'data/fold3_calibration.json'))['calibrators']
  names=('trend_all','trend_disagree','trend_agree','trend_disagree_low','trend_disagree_high','trend_agree_low','trend_agree_high','Q_displacement_continuation')
  if self.median<=1e-8 or any(n not in self.gains or not np.isfinite(self.gains[n]) for n in names) or any(float(self.cal[n]['slope'])<=0 or float(self.cal[n]['intercept'])!=0 for n in ('P0','P1','P2','Q')):raise ValueError('1E frozen parameters')
 def predict(self,f):
  T=float(f['T']);Z=float(f['Z']);vol=float(f['vol']);prod=T*Z;D=prod>0;S=prod<0;lo=vol<=self.median;g=self.gains
  raw={'P0':float(expit(g['trend_all']*T)),'P1':float(expit((g['trend_disagree'] if D else g['trend_agree'] if S else 0)*T)),'P2':float(expit((g['trend_disagree_low' if lo else 'trend_disagree_high'] if D else g['trend_agree_low' if lo else 'trend_agree_high'] if S else 0)*T)),'Q':float(expit(g['Q_displacement_continuation']*Z))};raw['QD']=raw['Q'] if D else .5;cal={}
  for n in ('P0','P1','P2','Q'):
   p=raw[n];cal[n]=.5 if p==.5 else float(expit(float(self.cal[n]['slope'])*logit(np.clip(p,1e-12,1-1e-12))))
  cal['QD']=cal['Q'] if D else .5
  return raw,cal
