"""Context-stratified within-bank diagnostics on common hit support."""
import itertools
import numpy as np

def context_rows(base,period,h,bank,weights,vol,edges,h_edges,keep,observed,outcomes):
 h=np.asarray(h);bank=np.asarray(bank);keep=np.asarray(keep,bool);observed=np.asarray(observed,bool);outcomes=np.asarray(outcomes)
 if h.shape!=(len(bank),5) or any(np.asarray(x).shape!=(len(bank),) for x in (vol,keep,observed,outcomes)):raise ValueError('context shape mismatch')
 dims=[('I',h[:,3],(0,1)),('D',h[:,4],(0,1)),('volatility_tertile',np.searchsorted(edges,vol,side='right'),(0,1,2))]
 for j in range(3):dims.append((f'h{j}_A_fit_tertile',np.searchsorted(h_edges[j],h[:,j],side='right'),(0,1,2)))
 out=[]
 for name,values,levels in dims:
  for level in levels:
   member=values==level;q=keep&observed&np.isin(outcomes,[1,2])&member;target=outcomes[q]==1;n=int(q.sum());p=bank[q]
   row=dict(base,period=period,context=name,level=level,origins=int(member.sum()),hit_support=n,vol_edge_1=float(edges[0]),vol_edge_2=float(edges[1]),side_disagreement=int(((bank[member].min(axis=1)<.5)&(bank[member].max(axis=1)>.5)).sum()))
   for j in range(3):row[f'h{j}_edge_1']=float(h_edges[j][0]);row[f'h{j}_edge_2']=float(h_edges[j][1])
   for j in range(5):row[f'mean_h{j}']=float(h[member,j].mean()) if member.any() else None
   for j in range(4):
    row[f'E{j+1}_log_loss']=float(-np.log(np.clip(np.where(target,p[:,j],1-p[:,j]),1e-12,1)).mean()) if n else None
    if weights is not None:
     w=np.broadcast_to(weights,bank.shape) if np.asarray(weights).shape==(4,) else np.asarray(weights);row[f'mean_weight_E{j+1}']=float(w[member,j].mean()) if member.any() else None
   if n:
    uniform=p.mean(axis=1);ul=-np.log(np.clip(np.where(target,uniform,1-uniform),1e-12,1));row['uniform_log_loss']=float(ul.mean());errors=target[:,None]-p
    for i,j in itertools.combinations(range(4),2):
     row[f'error_corr_E{i+1}_E{j+1}']=float(np.corrcoef(errors[:,i],errors[:,j])[0,1]) if np.std(errors[:,i])>0 and np.std(errors[:,j])>0 else None
    if weights is not None:
     w=np.broadcast_to(weights,bank.shape) if np.asarray(weights).shape==(4,) else np.asarray(weights);w=w[q];maxima=w==w.max(axis=1)[:,None];credit=maxima/maxima.sum(axis=1)[:,None];loss=-np.log(np.clip(np.where(target[:,None],p,1-p),1e-12,1));row['top_weight_loss']=float((loss*credit).sum(axis=1).mean());row['top_weight_beats_uniform_fraction']=float(((loss<ul[:,None])*credit).sum(axis=1).mean());row['top_weight_ties']=int((maxima.sum(axis=1)>1).sum())
   out.append(row)
 return out
