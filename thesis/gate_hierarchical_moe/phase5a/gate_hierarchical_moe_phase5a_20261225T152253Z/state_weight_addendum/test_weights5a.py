"""Synthetic checks for state-weighted gate allocation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import weights5a

def main():
 q=np.array([.2,.3,.5],dtype=np.float64);w=np.array([.1,.4,.7],dtype=np.float64);m=np.array([True,False,True])
 value,mass=weights5a.weighted_mean(q,w,m)
 assert abs(mass-.7)<1e-14 and abs(value-(.2*.1+.5*.7)/.7)<1e-14
 assert weights5a.weighted_mean(q,w,np.zeros(3,dtype=bool))==(None,0.)
 try:weights5a.weighted_mean(q,np.array([.1,1.1,.7]),m)
 except ValueError:pass
 else:raise AssertionError('invalid gate weight accepted')
 print('state-weighted allocation synthetic checks PASS')
if __name__=='__main__':main()
