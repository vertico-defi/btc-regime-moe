"""Guarded synthetic checks for statistical axes and action boundaries."""
import json
import numpy as np
import paired5a,reachability5a

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('math fixture requires resource guard')
 protocol=(root/'PROTOCOL.md').read_text();appendix=protocol.split('## Appendix A.',1)[1].split('```python',1)[1].split('```',1)[0];ref={};exec(compile(appendix,'authenticated protocol Appendix A','exec'),ref)
 rng=np.random.default_rng(312);s=rng.normal(size=(8,3,3,2,2));actual=paired5a.contrasts(s);expected=ref['contrasts'](s)
 for i,name in enumerate(paired5a.NAMES):np.testing.assert_allclose(actual[...,i],expected[name],atol=0,rtol=0)
 P=np.array([[.45,.46,.48,.49],[.51,.52,.54,.55],[.45,.49,.51,.55],[.46,.48,.51,.54],[.40,.45,.55,.60]],dtype=np.float64)
 w0=np.array([[1,0,0,0],[1,0,0,0],[0,1,0,0],[.25,.25,.25,.25],[0,1,0,0]],dtype=np.float64);wh=np.array([[0,1,0,0],[0,0,0,1],[0,0,0,1],[.25,.25,.25,.25],[0,0,1,0]],dtype=np.float64);b=np.array([.2,.2,.2,.2,.199],dtype=np.float64)
 x=reachability5a.calculate(P,w0,wh,b);r=ref['routing_room'](P,w0,wh,b)
 for name,value in zip(('spread','tv','bound','reachable','changed'),r):np.testing.assert_array_equal(x[name],value)
 np.testing.assert_array_equal(x['reachable'],[True,True,True,False,False]);np.testing.assert_array_equal(x['both_sides'],[False,False,True,False,False]);np.testing.assert_array_equal(x['threshold_only'],[True,True,True,False,False]);np.testing.assert_array_equal(x['changed'],[True,True,True,False,False])
 result={'status':'pass_synthetic_statistical_and_threshold_checks','registered_contrasts':len(paired5a.NAMES),'appendix_contrast_cases':8,'boundary_cases':5,'limitations':'not full bootstrap or connected rehearsal'}
 (root/'receipts/math_fixture.json').write_text(json.dumps(result,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True),flush=True)
