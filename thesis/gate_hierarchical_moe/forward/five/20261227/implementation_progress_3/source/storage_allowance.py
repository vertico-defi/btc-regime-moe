"""Conservative, non-authorizing allocation estimate from repeated metadata."""
import math
GIB=1024**3
def estimate(rows):
 if len(rows)<50:raise ValueError('at least 50 measurements required')
 times=[x['elapsed_seconds'] for x in rows]
 if times[-1]-times[0]<1800 or any(b<=a for a,b in zip(times,times[1:])):raise ValueError('invalid or short baseline clock')
 def legacy(x):return sum(x['legacy_journal_allocated_bytes'].values())
 def rates(a,b):
  dt=b['elapsed_seconds']-a['elapsed_seconds']; own=b['five_workspace_allocated_bytes']-a['five_workspace_allocated_bytes'];old=legacy(b)-legacy(a);free=a['free_bytes']-b['free_bytes'];return (free-own-old)/dt,old/dt
 overall,old=rates(rows[0],rows[-1]);windows=[]
 for i,a in enumerate(rows):
  j=i+1
  while j<len(rows) and times[j]-times[i]<300:j+=1
  if j<len(rows):windows.append(max(0.,rates(a,rows[j])[0]))
 if len(windows)<20:raise ValueError('insufficient five-minute windows')
 windows.sort();q90=windows[math.ceil(.9*len(windows))-1]
 other=max(GIB,math.ceil(2*max(0.,overall,q90)*86400));legacy_allowance=max(256*1024**2,math.ceil(2*max(0.,old)*86400))
 return {'unexplained_24h_allowance_bytes':other,'legacy_24h_allowance_bytes':legacy_allowance,'unexplained_mean_bytes_per_second':overall,'unexplained_rolling_p90_bytes_per_second':q90,'legacy_mean_bytes_per_second':old,'rolling_window_count':len(windows),'limitations':['The five-minute p90 and doubled observed rates are engineering allowances, not guaranteed upper bounds.','Net releases can offset allocations; short spikes and future changes may be missed.']}
