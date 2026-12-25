"""Receipt-bound connected synthetic rehearsal stage."""
import receipt4b,rehearsal4b
OPS=frozenset({'rehearsal'})
class Rehearsal:
 def __init__(self,root,context):self.root=root;self.context=context
 def _check(self,step,payload,root):
  proof=rehearsal4b.verify(root)
  if payload['metadata']!={'sha256':proof['sha256'],'scope':'synthetic-only'}:raise ValueError('rehearsal stage metadata')
 def rehearsal(self,step,prior):
  proof=rehearsal4b.run(self.root,self.context)
  receipt4b.commit(self.root,step,prior,artifacts=[proof['path']],metadata={'sha256':proof['sha256'],'scope':'synthetic-only'},scientific_check=self._check)
 def check(self,step,prior):return receipt4b.read_verified(self.root,step,prior,scientific_check=self._check)
def build(root,context,core):
 h=Rehearsal(root,context);return {'rehearsal':h.rehearsal},h.check
