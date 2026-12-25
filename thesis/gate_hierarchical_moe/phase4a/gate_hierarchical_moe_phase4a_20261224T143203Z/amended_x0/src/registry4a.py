"""Frozen treatment/key registry; contains no data or fitting side effects."""
from itertools import product
CONDITIONS=('X0','X1','X2','X3')
ARMS=('F','A','N')
SCREENS=('native','p20')
BANK={'X0':'B0','X1':'B1','X2':'B1','X3':'B3'}
CELLS=tuple(product((1,2,3),(42,43,44)))

def canonical(condition,arm,screen):
 if condition not in CONDITIONS or arm not in ARMS or screen not in SCREENS:raise ValueError('unknown policy')
 return ('X1' if condition=='X2' and arm=='F' else condition,arm,screen)

def terms(*parts):
 out={}
 for sign,key in parts:
  out[key]=out.get(key,0)+sign
 return {key:v for key,v in out.items() if v}

def contrasts(screen):
 if screen not in SCREENS:raise ValueError('unknown screen')
 out={}
 def key(c,a):return (c,a,screen)
 def delta(c):return [(1,key(c,'N')),(-1,key(c,'A'))]
 for c in CONDITIONS:
  out[f'D_{c}']=terms(*delta(c));out[f'NminusF_{c}']=terms((1,key(c,'N')),(-1,key(c,'F')))
 for low,high in [('X0','X1'),('X1','X2'),('X2','X3')]:
  for arm in ARMS:
   if (low,high,arm)==('X1','X2','F'):continue
   out[f'{arm}_{high}_minus_{low}']=terms((1,key(high,arm)),(-1,key(low,arm)))
  out[f'D_{high}_minus_{low}']=terms(*delta(high),*((-s,k) for s,k in delta(low)))
 for arm in ('N','A'):
  out[f'{arm}_X3_minus_X1']=terms((1,key('X3',arm)),(-1,key('X1',arm)))
 out['D_X3_minus_X1']=terms(*delta('X3'),*((-s,k) for s,k in delta('X1')))
 if len(out)!=22:raise AssertionError('contrast registry count')
 return out

def canonical_contrast(coefficients):
 return terms(*((v,canonical(*key)) for key,v in coefficients.items()))
