"""Recompute the original X0 forward pass. References are assertions only.

Use 3A's complete forecast row order and batch offsets. No E labels, account
traces, thresholding or model fitting here. 4A's own selected models are the
only networks evaluated. The archived parameter values are comparison data.
"""
import json
import os
import numpy as np
from adoption_core import sha

P3 = 'c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8'
P2 = 'a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff'
LENGTH = {1:726821, 2:720317, 3:741464}
BATCH = 32768


def need(v, msg):
    if not v:
        raise ValueError('X0 full-clock ' + msg)


def exact(a, b, label):
    a, b = np.asarray(a), np.asarray(b)
    need(a.dtype == b.dtype and a.shape == b.shape, label+' shape/dtype')
    if not np.array_equal(a,b):
        raise ValueError('X0 full-clock '+label+' first different row '+str(np.flatnonzero(
            (a != b).reshape(len(a), -1).any(axis=1))[0]))


def clock(t):
    need(t.ndim == 1 and t.dtype == np.int64 and len(t) and t[0]>=0 and
         t[-1]<1767225600000 and np.all(t[1:]>t[:-1]) and (t%60000==0).all(),
         'invalid timestamp sequence')
    return t


def locate(t, query):
    ix = np.searchsorted(clock(t), clock(query))
    need(ix[-1]<len(t) and np.array_equal(t[ix], query), 'timestamp join')
    return ix


def gate_weights(net, h):
    import torch
    net.eval()
    with torch.no_grad():
        return np.concatenate([
            torch.softmax(net(torch.from_numpy(np.ascontiguousarray(h[i:i+BATCH]))), dim=1).numpy()
            for i in range(0, len(h), BATCH)])


class Clock:
    def __init__(self, t, x, h, z, p):
        n = len(clock(t))
        for name, a, cols in [('X',x,9),('h',h,5),('logits',z,4),('P',p,4)]:
            need(a.shape==(n,cols) and a.dtype==np.float64 and np.isfinite(a).all(), name)
        need(p.min()>=0 and p.max()<=1, 'expert probability range')
        self.t, self.x, self.h, self.z, self.p = t, x, h, z, p
        self.w = {}

    def add_gates(self, aff, neural):
        for arm,w in [('A',aff),('N',neural)]:
            need(w.shape==self.p.shape and w.dtype==np.float64 and np.isfinite(w).all()
                 and w.min()>=0 and w.max()<=1 and np.max(np.abs(w.sum(1)-1))<=1e-12,
                 'invalid weights '+arm)
            self.w[arm] = w

    def rows(self, t, x, h):
        i = locate(self.t, t)
        exact(self.x[i], x, 'standardized features')
        exact(self.h[i], h, 'gate context')
        return dict(z=self.z[i], P=self.p[i], **{k:v[i] for k,v in self.w.items()})

    def check_route(self, routed, e):
        exact(self.t, routed['timestamp'], 'routed clock')
        # The bank authenticates h and P. Some routed exports carry just the weights.
        if 'h' in routed: exact(self.h, routed['h'], 'routed context')
        if 'P' in routed: exact(self.p, routed['P'], 'routed bank')
        ix = locate(self.t, e['timestamp'])
        exact(self.p[ix], e['P'], 'E bank')
        exact(self.h[ix], e['h'], 'E context')
        for arm in ('F','A','N'):
            if arm == 'F':
                w = np.full_like(self.p, .25)
            else:
                w = self.w[arm]
                exact(w, routed['weight_'+arm], arm+' full weights')
                exact(w[ix], e['weight_'+arm], arm+' E weights')
            p = np.sum(w*self.p, axis=1)
            exact(p, routed['p_'+arm], arm+' full p')
            exact(p[ix], e['p_'+arm], arm+' E p')


class Source:
    def __init__(self, ex, fold, seed):
        need(os.environ.get('PHASE4A_GUARD_PID'), 'needs guarded runner')
        need(fold in LENGTH and seed in (42,43,44), 'cell')
        self.a = ex/'gate_hierarchical_moe_phase3a_20261221T222741Z'
        self.feat = ex/'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz'
        self.fold = fold
        self.cell = f'fold{fold}_seed{seed}'
        cfg = self.a/'CONFIG_FROZEN.json'
        need(not cfg.is_symlink() and sha(cfg)==P3, 'reference config')
        self.hashes = json.loads(cfg.read_text())['artifact_sha256']

    def summary(self):
        return dict(cell=self.cell, mode='full-clock-before-selection-v1',
                    source_config=P3, price_features=P2, full_rows=LENGTH[self.fold],
                    batch=BATCH, calibration_arms=['F','A','N'])

    def checked(self, rel):
        path = self.a/rel
        need(path.is_file() and not path.is_symlink() and
             path.resolve().is_relative_to(self.a.resolve()) and
             sha(path)==self.hashes[rel], 'artifact '+rel)
        return path

    def weights_match(self, net, name):
        folder = 'allocators' if name in ('A','N') else 'models'
        path = self.checked(f'{folder}/{self.cell}/{name}/selected.npz')
        state = net.state_dict()
        with np.load(path,allow_pickle=False) as ref:
            need(set(state)==set(ref.files), 'checkpoint keys '+name)
            for k,value in state.items():
                exact(value.detach().cpu().numpy(),ref[k],name+' '+k)

    def build(self, nets, sc, logits, gates=None):
        import torch
        need(torch.get_num_threads()==1 and len(nets)==4, 'runtime or bank size')
        for j,net in enumerate(nets,1):
            self.weights_match(net, 'E'+str(j))
        orig = json.loads(self.checked(f'models/fold{self.fold}_scaler.json').read_text())
        base = sc['base']
        denom = np.where(base['constant'], 1., base['sd'])
        exact(base['mean'], np.asarray(orig['mean']), 'scaler mean')
        exact(denom, np.asarray(orig['scale']), 'scaler scale')
        exact(base['constant'], np.asarray(orig['constant'],dtype=bool), 'scaler constant')
        need(not self.feat.is_symlink() and sha(self.feat)==P2, 'bounded price features')
        with np.load(self.checked(f'data/{self.cell}_bank.npz'),allow_pickle=False) as old:
            t, h = clock(old['timestamp']), old['h']
            need(len(t)==LENGTH[self.fold], 'wrong full row count')
            with np.load(self.feat,allow_pickle=False) as features:
                ix = locate(features['timestamp'], t)
                raw = np.column_stack([features[k][ix] for k in ('T','Z','J','R')] + [h])
            x = (raw - sc['base']['mean'])/denom
            x[:,sc['base']['constant']] = 0.
            del raw
            z = logits(nets, x)
            exact(z, old['expert_logits'], 'full expert logits')
            p = torch.sigmoid(torch.from_numpy(z)).numpy()
            exact(p, old['P'], 'full expert probabilities')
        # A controlled second pass proves the gate-training inputs are invariant
        # to evaluation features. Preserve batch boundaries and row positions.
        if gates is None:
            prefix = np.searchsorted(t, {1:1672531200000,2:1704067200000,3:1735689600000}[self.fold])
            need(0<prefix<len(t), 'empty prefix or evaluation clock')
            masked = np.zeros_like(x)
            masked[:prefix] = x[:prefix]
            alt = logits(nets, masked)
            exact(alt[:prefix], z[:prefix], 'pre-E logits under E masking')
            exact(torch.sigmoid(torch.from_numpy(alt)).numpy()[:prefix], p[:prefix],
                  'pre-E probabilities under E masking')
            del masked, alt
        stream = Clock(t,x,h,z,p)
        if gates is not None:
            for a in ('A','N'):
                self.weights_match(gates[('X0',a)], a)
            stream.add_gates(*(gate_weights(gates[('X0',a)], h) for a in ('A','N')))
            with np.load(self.checked(f'data/{self.cell}_routed.npz'),allow_pickle=False) as r, \
                 np.load(self.checked(f'data/{self.cell}_E.npz'),allow_pickle=False) as e:
                stream.check_route(r,e)
        return stream

    def check_calibration(self, cal):
        for arm in ('F','A','N'):
            ref = json.loads(self.checked(f'calibration/{self.cell}_{arm}.json').read_text())
            need(ref['calibration']==cal['X0',arm], 'C calibration '+arm)

    def check_e(self, arrays):
        with np.load(self.checked(f'data/{self.cell}_E.npz'),allow_pickle=False) as ref:
            for name in ('timestamp','B'):
                exact(arrays[name],ref[name],name)
            exact(arrays['P_B0'],ref['P'],'saved P')
            for arm in ('F','A','N'):
                exact(arrays['p_X0_'+arm],ref['p_'+arm],arm+' saved p')
                if arm!='F':
                    exact(arrays['w_X0_'+arm],ref['weight_'+arm],arm+' saved weights')
