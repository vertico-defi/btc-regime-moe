"""Independent scalar arithmetic for the five policies at a fresh HMM start."""
import math
import numpy as np
def sigmoid(x):return math.exp(-math.logaddexp(0.,-x)) if hasattr(math,'logaddexp') else (1/(1+math.exp(-x)) if x>=0 else math.exp(x)/(1+math.exp(x)))
def forward(layers,x):
 for i,(w,b) in enumerate(layers):
  x=[math.fsum(float(w[j,k])*float(x[k]) for k in range(len(x)))+float(b[j]) for j in range(len(b))]
  if i<len(layers)-1:x=[math.tanh(v) for v in x]
 return x
def predict(model,row):
 f=row['original'];ref=model.reference;mean,std,cal,w,bias,_=ref.head[42];v=np.asarray([f['log_v'],abs(f['T']),abs(f['Z'])],dtype=np.float64);ctx=list((v-mean)/np.maximum(std,1e-8))+[f['I'],f['D']];m=ref.models;bank,single,routers,_=m._models[42];raw=[f[k] for k in ('T','Z','J','R')]+ctx;x=(np.asarray(raw)-m._mean)/m._scale;x[m._constant]=0
 experts=[sigmoid(forward(net,x)[0]) for net in bank];single_p=sigmoid(forward(single,x)[0]);logits=forward(routers['N'],ctx);peak=max(logits);z=[math.exp(v-peak) for v in logits];weights=[v/math.fsum(z) for v in z];fixed=math.fsum(experts)/4;gate=math.fsum(a*b for a,b in zip(experts,weights))
 c=np.asarray((v-mean)/std,dtype=np.float32);ww=w.detach().cpu().numpy().reshape(3);bb=float(bias.detach().cpu().numpy().reshape(-1)[0]);raw_logit=float(np.dot(ww,c)+np.float32(bb));p0=float(np.float32(1)/(np.float32(1)+np.exp(np.float32(-raw_logit))));p0=min(max(p0,1e-12),1-1e-12);breakout=sigmoid(float(cal['slope'])*math.log(p0/(1-p0))+float(cal['intercept']))
 h=model.hmm;em=np.asarray(row['hmm_emission'],dtype=float);normalized=(em-h.mean)/h.std;logp=[]
 for state in range(6):
  loge=-.5*math.fsum(math.log(2*math.pi*float(h.var[state,k]))+(float(normalized[k])-float(h.mu[state,k]))**2/float(h.var[state,k]) for k in range(2));logp.append(math.log(float(h.pi[state]))+loge if h.pi[state]>0 else -math.inf)
 peak=max(logp);z=[math.exp(x-peak) for x in logp];posterior=[x/math.fsum(z) for x in z];signals=list(map(float,row['signals']));scale=model.fit['scale'];hard=model.fit['hard'];reg_heads=[]
 for j,s in enumerate(signals):
  standardized=max(-3.,min(3.,s/float(scale[j])));reg_heads.append(.5 if s==0 else math.fsum(posterior[k]*sigmoid(standardized*float(hard[j][k])) for k in range(6)))
 regime=.5+math.fsum(p-.5 for p in reg_heads)/6;e=model.econ;u=max(-3.,min(3.,signals[3]/float(e.scale[3])));vol=sigmoid(u*float(e.gain[3]));directions={'VOL':vol,'NET':single_p,'FIX':fixed,'GATE':gate,'REG':regime}
 return {'breakout':breakout,'directions':directions,'posterior':posterior,'experts':experts,'weights':weights}
