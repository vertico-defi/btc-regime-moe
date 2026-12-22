"""Independent slow first-hit reference for the bounded training-label audit."""
import numpy as np

def first_hit(prices):
    p=np.asarray(prices,dtype=np.float64)
    if len(p)<6002 or not np.isfinite(p[1]) or p[1]<=0:return None
    a=p[1]
    for i in range(2,6002):
        x=p[i]
        if not np.isfinite(x) or x<=0:return None
        # Precision-sensitive comparisons require the separately verified decimal resolver.
        if min(abs(x-1.005*a),abs(x-.995*a))<=1e-10*max(1.,abs(a)):
            raise ArithmeticError('decimal resolution required')
        if x>=1.005*a:return 1
        if x<=.995*a:return 2
    return 0
