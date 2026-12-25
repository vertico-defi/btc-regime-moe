"""Crossed B1 gates, numerical adapter for an authenticated Phase 4B worker.

No launcher, filesystem operations, parent imports, expert fit or trading. Feed
verified, time-aligned Phase 4A arrays. The caller owns the resource guard,
source checks, design seal, pre/post bank digests, atomic epoch storage and
selected-model commits. Adapted from the gate-only parts of mixture3a_reference,
mixture4a, fit_core4a and forecasts4a. Verify parity locally before production.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import random
from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np
from cross_keys import Key


@dataclass(frozen=True)
class BSlice:
    t: np.ndarray  # int64 UTC ms, exact stream keys on observed hits
    H: np.ndarray  # n x d, inherited gate contexts
    z: np.ndarray  # n x 4, sealed B1 expert logits
    y: np.ndarray  # n, conditional hit side already mapped to 0/1


def _check(x, shape, dtype=np.float64):
    if (not isinstance(x, np.ndarray) or x.shape != shape
            or x.dtype != dtype or not np.isfinite(x).all()):
        raise ValueError(f"expected finite {dtype} {shape}")


def _width(key):
    return {"X1": 13, "X2": 21}[key.condition]


def _digest(*arrays):
    # Same dtype/shape/byte framing as 4A data_hash
    d = hashlib.sha256()
    for a in arrays:
        a = np.ascontiguousarray(a)
        d.update(str(a.dtype).encode())
        d.update(json.dumps(a.shape).encode())
        d.update(memoryview(a).cast("B"))
    return d.hexdigest()


def _b_digest(x, d, lo, hi):
    n = len(x.t)
    _check(x.t, (n,), np.int64)
    _check(x.H, (n, d))
    _check(x.z, (n, 4))
    _check(x.y, (n,))
    if (not n or x.t[0] < lo or x.t[-1] >= hi - 600200
            or np.any(x.t[1:] <= x.t[:-1]) or np.any(x.t % 60000)
            or not np.array_equal(np.unique(x.y), [0., 1.])):
        raise ValueError("invalid B clock, purge or directional labels")
    return _digest(x.H, x.y, x.z, x.t)


def fingerprint(key: Key, fit: BSlice, validation: BSlice, *,
                design_sha256, upstream_sha256):
    """upstream_sha256 binds the verified (fold,e) bank, clocks, streams,
    feature/scaler hashes, label masks and immutable source receipts."""
    if any(not re.fullmatch("[0-9a-f]{64}", s)
           for s in (design_sha256, upstream_sha256)):
        raise ValueError("expected SHA-256 digests")
    lo, hi = [int(datetime(key.year - 1, m, 1, tzinfo=timezone.utc).timestamp()) * 1000
              for m in (8, 11)]
    cut = lo + (hi - lo) * 85 // 100
    ident = dict(version="gate4b-v1", design=design_sha256, upstream=upstream_sha256,
                 fold=key.fold, e=key.e, g=key.g, arm=key.arm, condition=key.condition,
                 train=_b_digest(fit, _width(key), lo, cut),
                 validation=_b_digest(validation, _width(key), cut, hi))
    return hashlib.sha256(json.dumps(ident, sort_keys=True).encode()).hexdigest()


def seed(key, epoch=0):
    model, purpose = ("AN", "order") if epoch else (key.arm, "init")
    name = f"p3a|{key.fold}|{key.g}|{model}|{purpose}|{epoch}"
    return int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big") % 2**63


def initial_gate(key: Key):
    import torch
    from torch import nn
    if torch.get_default_dtype() != torch.float32:
        raise ValueError("4A initialization requires the default float32 dtype")
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(seed(key))
        net = (nn.Sequential(nn.Linear(5, 4)) if key.arm == "A" else
               nn.Sequential(nn.Linear(5, 8), nn.Tanh(), nn.Linear(8, 4)))
        nn.init.zeros_(net[-1].weight)
        nn.init.zeros_(net[-1].bias)
        net.double()
    with torch.random.fork_rng(devices=[]):
        wide = nn.Linear(_width(key), net[0].out_features, dtype=torch.float64, device="cpu")
    with torch.no_grad():
        wide.weight.zero_()
        wide.weight[:, :5].copy_(net[0].weight)
        wide.bias.copy_(net[0].bias)
    net[0] = wide
    return net


def restore_gate(key, weights):
    """weights maps the original selected.npz names to verified float64 arrays."""
    import torch
    net = initial_gate(key)
    expected = net.state_dict()
    if set(expected) != set(weights):
        raise ValueError("selected gate fields")
    state = {}
    for name, value in expected.items():
        w = weights[name]
        _check(w, tuple(value.shape))
        state[name] = torch.from_numpy(w.copy())
    net.load_state_dict(state, strict=True)
    return net.eval()


def _loss(net, h, y, z):
    import torch
    logw = torch.log_softmax(net(h), dim=1)
    side = torch.nn.functional.logsigmoid((2 * y - 1) * z.detach())
    return -torch.logsumexp(logw + side, dim=1).mean()


def fit_gate(key, fit, validation, *, design_sha256, upstream_sha256,
             on_epoch, resume=None):
    """Fit one new gate. on_epoch(state) must commit synchronously or raise.
    Supply only a hash-authenticated state from this run. State is compatible
    with torch.load(..., map_location='cpu', weights_only=True)."""
    if key.inherited or not callable(on_epoch):
        raise ValueError("only new gates with a checkpoint writer")
    fp = fingerprint(key, fit, validation, design_sha256=design_sha256,
                     upstream_sha256=upstream_sha256)
    if resume is not None and resume["fingerprint"] != fp:
        raise ValueError("gate checkpoint fingerprint")
    import torch
    if torch.get_num_threads() != 1 or not torch.are_deterministic_algorithms_enabled():
        raise ValueError("worker must configure single-thread deterministic Torch")
    def tensors(x):
        return tuple(torch.from_numpy(np.ascontiguousarray(a))
                     for a in (x.H, x.y[:, None], x.z))

    train, valid = tensors(fit), tensors(validation)
    net = initial_gate(key)
    opt = torch.optim.Adam(net.parameters(), lr=.001, betas=(.9, .999), eps=1e-8)
    history, best, best_weights = [], float("inf"), None
    best_epoch = stale = updates = 0
    if resume is not None:
        s = copy.deepcopy(resume)
        history, best, best_epoch = s["history"], s["best_loss"], s["best_epoch"]
        stale, updates, best_weights = s["stale"], s["updates"], s["best_state"]
        if (len(history) != s["epoch"] or not 1 <= best_epoch <= len(history) <= 300
                or stale != len(history) - best_epoch or not 0 <= stale <= 20
                or history[best_epoch-1]["validation_loss"] != best
                or updates != len(history) * ((len(fit.t)+511)//512)):
            raise ValueError("inconsistent epoch checkpoint")
        net.load_state_dict(s["model"], strict=True)
        opt.load_state_dict(s["optimizer"])
        rng = s["runtime_rng"]
        torch.set_rng_state(rng["torch"])
        random.setstate(rng["python"])
        nr = rng["numpy"]
        np.random.set_state((nr["algorithm"], np.asarray(nr["keys"], dtype=np.uint32),
                             nr["position"], nr["has_gauss"], nr["cached_gaussian"]))
    # All random draws use local generators, regenerated per one-based epoch.
    for epoch in range(len(history) + 1, 301):
        if stale >= 20:
            break
        gen = torch.Generator(device="cpu").manual_seed(seed(key, epoch))
        order = torch.randperm(len(fit.t), generator=gen)
        net.train()
        total, max_gradient = 0., 0.
        for start in range(0, len(order), 512):
            idx = order[start:start+512]
            opt.zero_grad(set_to_none=True)
            loss = _loss(net, *(v[idx] for v in train))
            if not torch.isfinite(loss):
                raise ArithmeticError("nonfinite gate loss")
            loss.backward()
            grad = float(torch.sqrt(sum(torch.sum(p.grad*p.grad) for p in net.parameters())))
            if not np.isfinite(grad):
                raise ArithmeticError("nonfinite gate gradient")
            max_gradient = max(max_gradient, grad)
            opt.step()
            updates += 1
            total += float(loss.detach()) * len(idx)
        net.eval()
        with torch.no_grad():
            vl = float(_loss(net, *valid))
            w = torch.softmax(net(valid[0]), dim=1)
            spread = float(w.max()-w.min())
            saturation = float(((w < 1e-6) | (w > 1-1e-6)).double().mean())
        if not np.isfinite([vl, total, spread, saturation]).all():
            raise ArithmeticError("nonfinite validation")
        if vl < best - 1e-7:
            best, best_epoch, stale = vl, epoch, 0
            best_weights = copy.deepcopy(net.state_dict())
        else:
            stale += 1
        history.append(dict(epoch=epoch, train_loss=total/len(fit.t),
                            validation_loss=vl, gradient_norm_max=max_gradient,
                            probability_spread=spread, saturation=saturation,
                            updates=updates, permutation_sha256=_digest(order.numpy())))
        nr = np.random.get_state()
        runtime_rng = dict(torch=torch.get_rng_state(), python=random.getstate(),
                           numpy=dict(algorithm=nr[0], keys=nr[1].tolist(), position=nr[2],
                                      has_gauss=nr[3], cached_gaussian=nr[4]))
        state = dict(fingerprint=fp, epoch=epoch, model=net.state_dict(),
                     optimizer=opt.state_dict(), best_state=best_weights, best_loss=best,
                     best_epoch=best_epoch, stale=stale, history=history, updates=updates,
                     sampler_rng=gen.get_state(), order_seed=seed(key, epoch),
                     runtime_rng=runtime_rng)
        on_epoch(copy.deepcopy(state))
    net.load_state_dict(best_weights, strict=True)
    return net.eval(), dict(fingerprint=fp, best_epoch=best_epoch, best_loss=best,
                            final_epoch=len(history), cap_hit=len(history)==300,
                            history=history, updates=updates)


def mix(P, w):
    n = len(P)
    for value in (P, w):
        _check(value, (n, 4))
        if not n or np.any((value < 0) | (value > 1)):
            raise ValueError("invalid mixture input")
    if not np.allclose(w.sum(axis=1), 1., atol=1e-12, rtol=0):
        raise ValueError("weight normalization")
    p = np.sum(P*w, axis=1)
    if (np.any(p < P.min(1)-1e-12) or np.any(p > P.max(1)+1e-12)
            or np.any((p < 0) | (p > 1))):
        raise ValueError("invalid conditional mixture")
    return p


def _direction(key, net, h, P):
    import torch
    _check(h, (len(P), _width(key)))
    net.eval()
    with torch.no_grad():
        w = torch.softmax(net(torch.from_numpy(np.ascontiguousarray(h))), dim=1).numpy()
    return w, mix(P, w)


def calibrate_c(key, net, h, P, y, calibrate):
    """Full resolved C block only. Inject the authenticated 4A calibrate function."""
    _check(y, (len(P),))
    if not np.array_equal(np.unique(y), [0., 1.]):
        raise ValueError("missing C class")
    w, p = _direction(key, net, h, P)
    slope = calibrate(p, y, intercept=False, penalty=1e-4)
    if slope["intercept"] != 0 or not 0 < slope["slope"] < float("inf"):
        raise ValueError("invalid C calibration")
    return dict(p=p, weights=w, calibration=slope)


def predict_e(key, net, h, P, b):
    """Use complete E arrays. Only slice the outputs for the pilot."""
    _check(b, (len(P),))
    if np.any((b < 0) | (b > 1)):
        raise ValueError("breakout range")
    w, p = _direction(key, net, h, P)
    joint = np.column_stack((b*p, b*(1-p), 1-b))
    if not np.allclose(joint.sum(axis=1), 1., atol=1e-12, rtol=0):
        raise ValueError("joint probability mass")
    return dict(weights=w, p=p, joint=joint, B=b)


def verify_diagonal(key, t, predicted, archive):
    """archive is the verified E.npz mapping. Also authenticate B1 separately."""
    if not key.inherited:
        raise ValueError("diagonal key required")
    suffix = key.condition + "_" + key.arm
    for field in ("timestamp", "B", "w_"+suffix, "p_"+suffix):
        actual = {"timestamp": t, "B": predicted["B"], "w_"+suffix: predicted["weights"],
                  "p_"+suffix: predicted["p"]}[field]
        expected = archive[field]
        if expected.shape != actual.shape or expected.dtype != actual.dtype:
            raise ValueError(f"shape or dtype mismatch in {field}")
        if not np.array_equal(actual, expected):
            i = np.flatnonzero(actual != expected)[0] // (4 if field.startswith("w_") else 1)
            raise ValueError(f"diagonal mismatch {field} at {int(t[i])}")
