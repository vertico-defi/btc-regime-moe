"""Conservative candidate arithmetic; never changes the running pilot guard."""
GIB=1024**3
def calculate(configured_reserve,short,long,peak_wal,successor=GIB):
 for x in (configured_reserve,peak_wal,successor):
  if type(x) is not int or x<0:raise ValueError('invalid byte budget')
 for estimate in (short,long):
  for k in ('unexplained_24h_allowance_bytes','legacy_24h_allowance_bytes'):
   if type(estimate.get(k)) is not int or estimate[k]<0:raise ValueError('invalid measured allowance')
 reserve=max(20*GIB,configured_reserve+6*GIB)
 own=max(GIB,successor);legacy=max(256*1024**2,short['legacy_24h_allowance_bytes'],long['legacy_24h_allowance_bytes']);unexplained=max(GIB,short['unexplained_24h_allowance_bytes'],long['unexplained_24h_allowance_bytes']);drain=max(256*1024**2,2*peak_wal)
 return {'reserve_bytes':reserve,'successor_bytes':own,'legacy_bytes':legacy,'unexplained_bytes':unexplained,'temporary_wal_drain_bytes':drain,'required_bytes':reserve+own+legacy+unexplained+drain}
