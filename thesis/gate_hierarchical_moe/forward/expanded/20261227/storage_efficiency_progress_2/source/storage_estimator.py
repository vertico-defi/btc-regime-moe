"""Non-authorizing storage-budget preview; does not alter any launch guard.

Samples must cover the expansion's own durable files and temporary allocations
at the same instants as filesystem free space. Unexplained depletion is a net
residual, not proof of which process wrote it.
"""
import math
DAY=86400

def preview(samples,reserve_bytes,drain_bytes,synthetic_own_bytes_per_day,temporary_peak_bytes,safety_factor=2.0):
 if len(samples)<2 or type(reserve_bytes) is not int or reserve_bytes<0 or type(drain_bytes) is not int or drain_bytes<0 or type(temporary_peak_bytes) is not int or temporary_peak_bytes<0 or not math.isfinite(synthetic_own_bytes_per_day) or synthetic_own_bytes_per_day<0 or not math.isfinite(safety_factor) or safety_factor<1:raise ValueError('invalid storage estimator inputs')
 required=('seconds','free_bytes','durable_bytes','temporary_bytes')
 for i,row in enumerate(samples):
  if any(k not in row or type(row[k]) not in (int,float) or not math.isfinite(row[k]) or row[k]<0 for k in required):raise ValueError('invalid sample')
  if i and (row['seconds']<=samples[i-1]['seconds'] or row['seconds']-samples[i-1]['seconds']>60):raise ValueError('nonmonotone or sparse samples')
 if samples[-1]['seconds']-samples[0]['seconds']<1800:raise ValueError('need at least 30 minutes')
 sustained=[];bursts=[]
 for i,a in enumerate(samples):
  for b in samples[i+1:]:
   dt=b['seconds']-a['seconds'];own_delta=(b['durable_bytes']+b['temporary_bytes'])-(a['durable_bytes']+a['temporary_bytes']);residual=(a['free_bytes']-b['free_bytes'])-own_delta
   if 300<=dt<=360:bursts.append(max(0,residual))
   if 1800<=dt<=1860:sustained.append((max(0,(b['durable_bytes']-a['durable_bytes'])/dt*DAY),max(0,residual/dt*DAY)))
 if not bursts or not sustained:raise ValueError('insufficient complete windows')
 own=max(synthetic_own_bytes_per_day,max(x[0] for x in sustained))*safety_factor;unexplained=max(x[1] for x in sustained)*safety_factor;burst=max(bursts);temp=max(temporary_peak_bytes,max(int(x['temporary_bytes']) for x in samples));buffer=max(drain_bytes,2*temp,256*1024**2);required=reserve_bytes+own+unexplained+burst+buffer;free=samples[-1]['free_bytes']
 return {'status':'non_authorizing_storage_preview_only','free_bytes':free,'reserve_bytes':reserve_bytes,'own_sustained_bytes_per_day':own,'unexplained_net_depletion_bytes_per_day':unexplained,'unexplained_five_minute_burst_bytes':burst,'temporary_peak_sampled_bytes':temp,'drain_and_temporary_buffer_bytes':buffer,'required_bytes_for_24h':math.ceil(required),'shortfall_bytes':max(0,math.ceil(required-free)),'limitations':['Net unexplained depletion is not direct attribution to unrelated processes and can miss offsetting writes and deletions.','A 30-minute sample and synthetic own-rate floor do not establish a reliable 24-hour or long-term upper bound.','Temporary and WAL peaks sampled at intervals may miss short spikes.','This is a non-authorizing preview; the original resource and launch guards are unchanged.']}
