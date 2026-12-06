import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import numpy as np
from liquidity_eth_books import walk_bps,band_depth

def test_partial_level_and_missing_depth():
 p=np.array([[100.,101.,102.],[100.,101.,102.]])
 q=np.array([[1.,2.,3.],[.01,.01,.01]])
 got=walk_bps(p,q,150,'ask')
 assert np.isclose(got[0],10000*((150/(1+50/101))/100-1))
 assert np.isnan(got[1])

def test_band_coverage():
 p=np.array([[100.,100.04,100.06],[100.,100.02,100.04]])
 d,c=band_depth(p,np.ones_like(p),'ask')
 assert np.allclose(d,[200.04,300.06]) and c.tolist()==[True,False]
