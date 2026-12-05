import sys
sys.path.insert(0,'src')
import numpy as np,pandas as pd
from stale_stress import make_delayed

def test_delayed_features():
 x=np.arange(48,dtype=np.float32).reshape(3,16);d=pd.DataFrame({'omid':[101.,102.,103.],'mid':[100.,100.5,101.],'obook_us':[99_000_000,129_000_000,159_000_000]});t=np.array([100_000_000,130_000_000,160_000_000]);z=make_delayed(x,d,t);assert np.array_equal(z[1:,:8],x[1:,:8]);assert np.isclose(z[1,8],.5) and np.isclose(z[2,8],1.);assert z[1,13]==31 and z[2,13]==31;assert np.array_equal(z[1,9:13],x[0,9:13]) and np.array_equal(z[2,14:16],x[1,14:16])
if __name__=='__main__':test_delayed_features();print('corrected delayed price difference and age test passed')
