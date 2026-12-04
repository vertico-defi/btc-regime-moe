"""Causal, gap-aware index and target alignment helpers."""
import numpy as np
import pandas as pd

STEP_US=30_000_000

def align_targets(frame, horizon_steps=2):
 """Align 60s midpoint by exact timestamp; require known book and trade targets.

Input must contain decision_us, midpoint, gate_valid, previous_price,
previous_ambiguous, next_price, next_us and next_ambiguous. All timestamps
are integer UTC microseconds. The calling code must separately validate inputs.
"""
 if frame.decision_us.duplicated().any():raise ValueError('duplicate decision time')
 if not frame.decision_us.is_monotonic_increasing:raise ValueError('unsorted decision times')
 a=frame.copy(); future=a[['decision_us','midpoint','gate_valid']].copy();future.decision_us-=horizon_steps*STEP_US; future=future.rename(columns={'midpoint':'midpoint_target','gate_valid':'target_book_valid'}); a=a.merge(future,on='decision_us',how='left',validate='one_to_one',sort=False)
 a['execution_valid']=a.previous_price.notna()&a.next_price.notna()&a.next_us.notna()&(~a.previous_ambiguous)&(~a.next_ambiguous)&(a.next_us>a.decision_us)
 a['midpoint_valid']=a.gate_valid&a.target_book_valid.fillna(False)&a.midpoint.notna()&a.midpoint_target.notna()
 return a

def valid_windows(times,valid,lookback):
 """True only when all lookback rows are valid on an uninterrupted 30s grid."""
 if lookback<1:raise ValueError('lookback must be positive')
 times=np.asarray(times,dtype=np.int64); valid=np.asarray(valid,dtype=bool)
 if len(times)!=len(valid):raise ValueError('length mismatch')
 bad=(~valid).astype(np.int64); bad[1:] |= (np.diff(times)!=STEP_US).astype(np.int64); cs=np.r_[0,np.cumsum(bad)]
 result=np.zeros(len(times),dtype=bool)
 # The first row of a window may start a new contiguous stretch.
 for i in range(lookback-1,len(times)):
  start=i-lookback+1
  result[i]=valid[start] and cs[i+1]-cs[start+1]==0
 return result

def split_masks(frame,validation_start,test_start,target_time_column):
 """Purged chronological split: training/validation target must end before cutoff."""
 t=frame.decision_us.to_numpy(dtype='int64'); target=frame[target_time_column].to_numpy(dtype='float64')
 v=int(pd.Timestamp(validation_start,tz='UTC').value//1000); q=int(pd.Timestamp(test_start,tz='UTC').value//1000)
 if v>=q:raise ValueError('validation must precede test')
 return (t<v)&(target<v),(t>=v)&(t<q)&(target<q),t>=q
