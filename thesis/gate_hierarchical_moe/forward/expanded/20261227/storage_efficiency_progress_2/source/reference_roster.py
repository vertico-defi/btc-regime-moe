"""Synthetic independent reference-account expansion; no ledger aliasing."""

REFERENCE_SOURCE={f'REFERENCE.{arm}.e{seed}':f'{phase}.{arm}.native.e{seed}'
                  for phase,arms in (('3A',('F','A','N','S')),('3B',('Aj','Nj')))
                  for arm in arms for seed in (42,43,44)}

class ReferenceRoster:
 def __init__(self,models):self.models=models
 def infer(self,row):
  result=self.models.infer(row);pred=result['predictions']
  if set(REFERENCE_SOURCE)&set(pred) or not set(REFERENCE_SOURCE.values())<=set(pred):raise ValueError('invalid synthetic reference mapping')
  return {**result,'predictions':{**pred,**{key:dict(pred[src]) for key,src in REFERENCE_SOURCE.items()}}}
