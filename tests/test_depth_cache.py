import sys
sys.path.insert(0,'src')
import numpy as np
from depth_cache import bands

def test_band_boundaries():
 b=np.ones((1,20));a=np.ones((1,20));b[0,1:5]=3;b[0,5:10]=2;b[0,10:20]=4;np.testing.assert_allclose(bands(b,a),[[.5,1/3,.6]],atol=1e-12)
if __name__=='__main__':test_band_boundaries();print('depth band boundaries passed')
