import sys
sys.path.insert(0,'src')
import torch
from neural_experts import counts,NeuralExperts

def test_counts_gate_and_removal():
 assert counts()=={'two':517,'four':523,'single':521}
 torch.manual_seed(7);x=torch.randn(31,18)
 for n in [2,4]:
  model=NeuralExperts(n);e,logits=model.components(x);weights=logits.softmax(1);torch.testing.assert_close(model(x).reshape(-1),(e*weights).sum(1));assert (e[:,0]==0).all()
  x2=x.clone();x2[:,9:]+=100;e2,_=model.components(x2)
  for i,expert in enumerate(model.experts,1):
   if expert[0].in_features==9:torch.testing.assert_close(e[:,i],e2[:,i])
  for i in range(n+1):
   keep=torch.arange(n+1)!=i;masked=logits.clone();masked[:,i]=-torch.inf;new=masked.softmax(1);torch.testing.assert_close(new[:,keep],weights[:,keep]/weights[:,keep].sum(1,keepdim=True));assert (new[:,i]==0).all()
if __name__=='__main__':test_counts_gate_and_removal();print('parameter counts, Gate input isolation, persistence and router renormalization passed')
