"""Read-only fold-3 directional inference from authenticated review ZIPs.

Only JSON and numeric NPZ members are read. Nothing in an archive is executed.
'p' is the raw probability of upper-first conditional on a resolved hit.
The caller supplies the original frozen P-transform context, breakout forecast
and execution policy separately. No price data or model weights ship here.
"""
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np


SHA_3A = "054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c"
SHA_3B = "218e9e58518059617515bc91aa51a60b258087d2df83944f3bcc4866399c703b"


def _open(path, expected):
    # Check the very same bytes consumed by ZipFile. These archives are <3 MiB.
    with Path(path).open("rb") as stream:
        data = stream.read(3 * 1024**2 + 1)
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{Path(path).name}: unrecognized review archive SHA-256")
    return ZipFile(BytesIO(data))


def _arrays(z, name):
    with np.load(BytesIO(z.read(name + "/selected.npz")), allow_pickle=False) as arrays:
        return {key: arrays[key] for key in arrays.files}


def _network(arrays, dims, prefix=""):
    layers = []
    for i, (din, dout) in enumerate(zip(dims, dims[1:])):
        key = f"{prefix}{2 * i}."
        w, b = arrays.pop(key + "weight"), arrays.pop(key + "bias")
        for value, expected in ((w, (dout, din)), (b, (dout,))):
            if (value.shape != expected or value.dtype != np.float64
                    or not np.isfinite(value).all()):
                raise ValueError("Invalid selected tensor")
            value.flags.writeable = False
        layers.append((w, b))
    return tuple(layers)


def _one(z, name, dims):
    state = _arrays(z, name)
    net = _network(state, dims)
    if state:
        raise ValueError("Unexpected tensors in " + name)
    return net


def _forward(net, x):
    for w, b in net[:-1]:
        x = np.tanh(w @ x + b)
    w, b = net[-1]
    result = w @ x + b
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite directional model output")
    return result


def _sigmoid(z):
    # Finite logits can be large in a distribution shift.
    with np.errstate(over="ignore", under="ignore"):
        return 1.0 / (1.0 + np.exp(-z))


def _probabilities(bank, x):
    return _sigmoid(np.array([_forward(net, x)[0] for net in bank]))


def _mix(probs, gate, h):
    if gate is None:
        w = np.full(4, 0.25)
    else:
        logits = _forward(gate, h)
        with np.errstate(under="ignore"):
            w = np.exp(logits - logits.max())
        w /= w.sum()
    p = float(np.sum(probs * w))
    if (not 0 <= p <= 1 or abs(w.sum() - 1) > 1e-12
            or not probs.min() - 1e-12 <= p <= probs.max() + 1e-12):
        raise ValueError("Invalid directional mixture")
    return {"p": p, "weights": w.tolist(), "experts": probs.tolist()}


class Experts:
    """Load exact fold-3 snapshots once, then score all available variants.

    Phase 3A supplies F/A/N/S. Phase 3B supplies Nf/Af/Nj/Aj and an
    authenticated copy of F/S. The Nf/Af controls can select epoch 0, so
    they must never be silently labelled as the original N/A.
    """

    fold = 3
    seeds = (42, 43, 44)

    def __init__(self, zip3a, zip3b=None):
        if zip3a is None and zip3b is None:
            raise ValueError("Provide at least one authenticated review archive")
        self._models = {}
        with ExitStack() as stack:
            a = stack.enter_context(_open(zip3a, SHA_3A)) if zip3a is not None else None
            b = stack.enter_context(_open(zip3b, SHA_3B)) if zip3b is not None else None
            src, root = (a, "models") if a is not None else (b, "inherited/models")
            scaler = src.read(root + "/fold3_scaler.json")
            if b is not None and scaler != b.read("inherited/models/fold3_scaler.json"):
                raise ValueError("Incompatible fold-3 scalers")
            sc = json.loads(scaler)
            self._mean = np.array(sc["mean"], dtype=np.float64)
            self._scale = np.array(sc["scale"], dtype=np.float64)
            self._constant = np.array(sc["constant"], dtype=bool)
            if (sc["fold"] != 3 or sc["A_fit_hits"] != 83509
                    or not all(v.shape == (9,) and np.isfinite(v).all()
                               for v in (self._mean, self._scale, self._constant))
                    or (self._scale <= 0).any()):
                raise ValueError("Invalid Phase 3A A-fit scaler")
            for seed in self.seeds:
                key = f"fold3_seed{seed}"
                base = f"{root}/{key}"
                bank = tuple(_one(src, f"{base}/E{i}", (9, 8, 1)) for i in range(1, 5))
                single = _one(src, base + "/S", (9, 40, 1))
                frozen = {"F": None}
                joint = {}
                if a is not None:
                    frozen["A"] = _one(a, f"allocators/{key}/A", (5, 4))
                    frozen["N"] = _one(a, f"allocators/{key}/N", (5, 8, 4))
                if b is not None:
                    for arm in ("Nf", "Af", "Nj", "Aj"):
                        state = _arrays(b, f"fits/{key}/{arm}")
                        local = tuple(_network(state, (9, 8, 1), f"bank.{i}.") for i in range(4))
                        router = _network(state, (5, 8, 4) if arm[0] == "N" else (5, 4), "router.")
                        if state:
                            raise ValueError("Unexpected joint tensors")
                        if arm.endswith("f"):
                            for original, copy in zip(bank, local):
                                for layer_a, layer_b in zip(original, copy):
                                    if not all(np.array_equal(x, y) for x, y in zip(layer_a, layer_b)):
                                        raise ValueError("Frozen expert weights differ")
                            frozen[arm] = router
                        else:
                            joint[arm] = (local, router)
                self._models[seed] = bank, single, frozen, joint
        self.arms = (("F", "A", "N", "S") if a is not None else ("F", "S"))
        if b is not None:
            self.arms += ("Nf", "Af", "Nj", "Aj")

    def predict(self, raw, h, seed):
        """One minute. raw=[T,Z,J,R], h=[c0,c1,c2,I,D] after P transform.

        The expert input has a second, A-fit standardisation. The router
        receives h directly. Direction calibration was scoring-only.
        """
        raw, h = np.asarray(raw, dtype=np.float64), np.asarray(h, dtype=np.float64)
        if (raw.shape != (4,) or h.shape != (5,) or not np.isfinite(raw).all()
                or not np.isfinite(h).all() or not np.isin(h[-2:], (0., 1.)).all()):
            raise ValueError("Expected finite [T,Z,J,R] and [c0,c1,c2,I,D] with binary I,D")
        if not isinstance(seed, (int, np.integer)) or seed not in self.seeds:
            raise ValueError("Use a paired seed of 42, 43 or 44")
        bank, single, frozen, joint = self._models[seed]
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            x = (np.concatenate((raw, h)) - self._mean) / self._scale
            x[self._constant] = 0.0
            shared = _probabilities(bank, x)
            result = {arm: _mix(shared, gate, h) for arm, gate in frozen.items()}
            result["S"] = {"p": float(_sigmoid(_forward(single, x)[0])),
                           "weights": None, "experts": None}
            for arm, (updated, router) in joint.items():
                result[arm] = _mix(_probabilities(updated, x), router, h)
            return {arm: result[arm] for arm in self.arms}
