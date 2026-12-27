"""Five-policy frozen inference core; no feed, persistence or launch authority."""
import sys
from pathlib import Path
import numpy as np
EX=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(EX/'gate_moe_forward_expanded/src'))
from thin_path import P5,P6,sha,readj,call
from frozen import Frozen
from regime import Filter,predict
import economic

ROSTER=('VOL','NET','FIX','GATE','REG')
def load():
    if sha(P6/'DESIGN_FROZEN.json')!='69979ccc9ae91a4be630d47a684d3fc8938a9b40966bc53d352271516e3e6706' or sha(P6/'review/accepted/phase6a_regime_specialization_review_small.zip')!='0b5642e0aa349db3042c7372962eebae5af96a21e75ee1f44aa621b9feb7c594' or readj(P6/'PHASE6A_COMPLETE.json').get('status')!='PHASE6A_COMPLETE':raise ValueError('Phase 6A acceptance mismatch')
    folder=P6/'fits/fold3'; commit=readj(folder/'COMMIT.json'); payload=folder/'payload.json'
    if sha(payload)!=commit['payload_sha256'] or sha(folder/'binding.json')!=commit['binding_sha256']:raise ValueError('Phase 6A fit binding')
    folder=P5/'hmm/fold3'; selection=readj(folder/'SELECTED.json'); path=folder/'selected.npz'
    if sha(path)!=selection['parameters_sha256']:raise ValueError('HMM parameter binding')
    with np.load(path,allow_pickle=False) as z: hmm=Filter(z['pi'],z['P'],z['mu'],z['var'],z['mean'],z['std'])
    return FiveModels(Frozen(EX.parent),readj(payload),hmm,economic.load())

class FiveModels:
    def __init__(self,reference,fit,hmm,econ):self.reference,self.fit,self.hmm,self.econ=reference,fit,hmm,econ
    def infer(self,row):
        q,reset=self.hmm.update(int(row['timestamp_ms']),row['hmm_emission'])
        p,heads=predict(row['signals'],self.fit['scale'],q,self.fit)
        economic_predictions,economic_heads=self.econ.predict(row['signals'])
        b,_,_,ref=self.reference.predict(row['original'],42)
        specs={'VOL':(economic_predictions['E4'],.20),'NET':(ref['S']['p'],.15),
               'FIX':(ref['F']['p'],.15),'GATE':(ref['N']['p'],.15),'REG':(float(p[2]),.20)}
        if set(specs)!=set(ROSTER):raise ValueError('invalid five-policy roster')
        result={}
        for key,(direction,threshold) in specs.items():
            signal,reason=call(b,direction,threshold)
            result[key]={'breakout':b,'threshold':threshold,'direction':direction,'joint':[b*direction,b*(1-direction),1-b], 'call':signal,'reason':reason}
        for name,reference in (('FIX','F'),('GATE','N')):
            result[name].update(weights=ref[reference].get('weights'),experts=ref[reference].get('experts'))
        if result['FIX']['experts'] is None or result['GATE']['experts'] is None or not np.array_equal(result['FIX']['experts'],result['GATE']['experts']):raise ValueError('shared expert bank mismatch')
        return {'scope':'unverified_five_policy_candidate_only','timestamp_ms':int(row['timestamp_ms']), 'state':q.tolist(),'state_reset':reset,'heads':heads.tolist(),'economic_heads':economic_heads.tolist(),'predictions':result}
