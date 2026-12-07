import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import numpy as np
from okx_trade_timing_extract import bins,STEP

def test_boundaries_and_signs():
 lo=1_000_000_000_000;ns=lo+np.array([-1,0,24_999_999_999,25_000_000_000,29_999_999_999,30_000_000_000]);q=np.ones(6);side=np.array(['buy','buy','sell','buy','sell','buy']);b,late,qty,signed,bad=bins(ns,q,side,lo,1);assert b.tolist()==[0,0,0,0] and late.tolist()==[False,False,True,True] and signed.tolist()==[1,-1,1,-1] and not bad.any()
