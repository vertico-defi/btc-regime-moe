"""Per-minute convex-mixture action reachability, not a P&L bound."""
import numpy as np

def calculate(P,w0,wh,b):
 P,w0,wh,b=map(np.asarray,(P,w0,wh,b));n=len(b)
 if any(a.dtype!=np.float64 for a in (P,w0,wh,b)) or P.shape!=(n,4) or w0.shape!=(n,4) or wh.shape!=(n,4) or b.shape!=(n,) or not n or not all(np.isfinite(a).all() for a in (P,w0,wh,b)):raise ValueError('invalid reachability inputs')
 if any(np.any((a<0)|(a>1)) for a in (P,w0,wh,b)) or np.max(abs(w0.sum(1)-1))>1e-12 or np.max(abs(wh.sum(1)-1))>1e-12:raise ValueError('invalid probability or weights')
 p0=np.sum(P*w0,axis=1);ph=np.sum(P*wh,axis=1);lo=P.min(1);hi=P.max(1);spread=hi-lo;tv=.5*np.abs(wh-w0).sum(1);bound=spread*tv
 if np.any(np.abs(ph-p0)>bound+1e-12):raise ArithmeticError('mixture leverage bound')
 screen=b>=.2;reachable=screen&(((lo<=.45)&(hi>.45))|((lo<.55)&(hi>=.55)))
 both=screen&(lo<=.45)&(hi>=.55)
 def side(p):return np.where(screen,np.where(p<=.45,-1,np.where(p>=.55,1,0)),0)
 changed=side(p0)!=side(ph)
 if np.any(changed&~reachable):raise ArithmeticError('changed action outside reachable hull')
 threshold_only=reachable&(((lo==.45)&(hi<=.55))|((hi==.55)&(lo>=.45)))
 return {'spread':spread,'tv':tv,'bound':bound,'absolute_change':np.abs(ph-p0),'screen':screen,'reachable':reachable,'both_sides':both,'threshold_only':threshold_only,'changed':changed,'p0':p0,'ph':ph}
