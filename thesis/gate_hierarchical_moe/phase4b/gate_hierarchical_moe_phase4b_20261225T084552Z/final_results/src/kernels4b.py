"""Scientific stage functions for the authenticated 4B worker. No launcher.

Adapters use the exact column order and keys of the amended 4A implementation.
Only use verify_diagonal_model after verifying the model-selection and adoption
lineage under the guard. Use fit_new and forecast_new after the local design
freeze. Persist the outputs inside the new run using hash-bound commits.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
from cross_keys import Key, PARENT_DESIGN
import input_bridge as inputs
import gate_bridge as gate
import replay_bridge as replay


def exact(a,b,label):
    if a.dtype!=b.dtype or a.shape!=b.shape:
        raise ValueError(f'{label} shape or dtype')
    if not np.array_equal(a,b):
        at=np.unravel_index(np.flatnonzero(a!=b)[0],a.shape)
        raise ValueError(f'{label} first mismatch at {at}')


def selection(root, k, receipt, condition, model):
    if not k.inherited or (condition,model) not in (
            ('X1','E1'),('X1','E2'),('X1','E3'),('X1','E4'),(k.condition,k.arm)):
        raise ValueError('unsupported selection')
    base=Path(root)/'models'/k.upstream/condition/model
    spec=receipt['spec']
    selected=inputs._json(base/'COMMIT.json',spec['model_commits'][condition+'|'+model])
    ident=selected['ident']
    expected={'design':PARENT_DESIGN,'fold':k.fold,'seed':k.e,'condition':condition,
              'model':model,'scaler':spec['scaler_sha256']}
    fp=hashlib.sha256(json.dumps(ident,sort_keys=True).encode()).hexdigest()
    if (selected['status']!='selected' or selected['fingerprint']!=fp or
            any(ident[field]!=v for field,v in expected.items())):
        raise ValueError('4A checkpoint lineage mismatch')
    with inputs._npz(base/'selected.npz',selected['selected_sha256']) as data:
        return {name:data[name] for name in data.files}


def bank_parity(weights,slices):
    """weights: four authenticated state dictionaries, E1 through E4 in order.
    slices: dict of B_fit, B_validation, C and E input_bridge objects.
    """
    import torch
    if len(weights)!=4 or set(slices)!={'B_fit','B_validation','C','E'}:
        raise ValueError('incomplete bank parity coverage')
    nets=[]
    for state in weights:
        with torch.random.fork_rng(devices=[]):
            net=torch.nn.Sequential(torch.nn.Linear(17,8),torch.nn.Tanh(),
                                    torch.nn.Linear(8,1)).double()
        if any(v.dtype!=np.float64 or not np.isfinite(v).all() for v in state.values()):
            raise ValueError('invalid bank weights')
        net.load_state_dict({k:torch.from_numpy(a.copy()) for k,a in state.items()},strict=True)
        nets.append(net.eval())
    with torch.no_grad():
        for name,part in slices.items():
            cols=[]
            for net in nets:
                blocks=[net(torch.from_numpy(np.ascontiguousarray(
                    part.X[i:i+32768]))).numpy().reshape(-1) for i in range(0,len(part.X),32768)]
                cols.append(np.concatenate(blocks))
            z=np.column_stack(cols)
            exact(z,part.z,name+' B1 logits')
            exact(torch.sigmoid(torch.from_numpy(z)).numpy(),part.P,name+' probabilities')


def verify_diagonal_model(root4a, k, pin, train, E, calibrate):
    """All arrays must already be rekeyed, authenticated and support-checked."""
    if not isinstance(k,Key) or not k.inherited:
        raise ValueError('only 4A diagonal model verification')
    _,_,receipt,_=inputs._header(Path(root4a),k,pin)
    weights=[selection(root4a,k,receipt,'X1',f'E{j}') for j in range(1,5)]
    bank_parity(weights,{**train,'E':E})
    state=selection(root4a,k,receipt,k.condition,k.arm)
    net=gate.restore_gate(k,state)
    q=gate.predict_e(k,net,E.H,E.P,E.b)
    exact(q['weights'],E.w_ref,k.name+' gate weights')
    exact(q['p'],E.p_ref,k.name+' raw p')
    cal=inputs._json(Path(root4a)/'forecasts'/k.upstream/'calibration.json',
                     receipt['calibration_sha256'])
    c=train['C']
    expected=cal['records'][k.condition+'|'+k.arm]
    item=gate.calibrate_c(k,net,c.H,c.P,c.y,calibrate)
    if cal['C_hits']!=len(c.t) or item['calibration']!=expected:
        raise ValueError('C calibration mismatch for '+k.name)
    return dict(timestamp=E.t,**q),item


def fit_new(k, train, *, design_sha256, upstream_sha256, on_epoch, resume=None):
    """Call under the guard after local design authentication. No C or E in fit."""
    return gate.fit_gate(k,train['B_fit'],train['B_validation'],
                         design_sha256=design_sha256,upstream_sha256=upstream_sha256,
                         on_epoch=on_epoch,resume=resume)


def forecast_new(k, selected, train, E, calibrate):
    """selected is the authenticated 4B gate state dict as named float64 arrays."""
    if k.inherited:
        raise ValueError('use original diagonal')
    net=gate.restore_gate(k,selected)
    c=train['C']
    score=gate.calibrate_c(k,net,c.H,c.P,c.y,calibrate)
    pred=gate.predict_e(k,net,E.H,E.P,E.b)
    return dict(timestamp=E.t,**pred),score


def account(k, E, prediction, *, grid, exact_direction, replay_account,
            pilot_days=None, parent=None):
    """prediction comes from a strictly key-bound forecast commit."""
    exact(prediction['timestamp'],E.t,'forecast time')
    exact(prediction['B'],E.b,'breakout stream')
    p=gate.mix(E.P,prediction['weights'])
    exact(p,prediction['p'],'directional forecast')
    if k.inherited:
        exact(p,E.p_ref,'4A reference')
        exact(prediction['weights'],E.w_ref,'4A reference weights')
    return replay.replay(k,E.t,E.b,p,grid,exact_direction,replay_account,
                         pilot_days=pilot_days,parent=parent)



def verify_diagonal_account(root4a, k, E, *, forecast_commit_sha256,
                            cell_commit_sha256, price_hashes, grid_identity,
                            grid, exact_direction):
    """Use externally authenticated 4A cell/forecast pins and a verified 4A
    bounded grid. Still reconcile output with the 4A compact review and the
    independently verified account inventory. Never load a year per policy
    in parallel. Share a read-only year across the four arms.
    """
    if not isinstance(k,Key) or not k.inherited:
        raise ValueError('diagonal keys only')
    root=Path(root4a)
    _,_,forecast,_=inputs._header(root,k,forecast_commit_sha256)
    folder=root/'cells'/k.upstream
    cm=inputs._json(folder/'COMMIT.json',cell_commit_sha256)
    if (cm['status']!='pass' or cm['pilot'] is not False or
            cm['design_sha256']!=PARENT_DESIGN or len(cm['accounts'])!=22):
        raise ValueError('wrong 4A cell')
    path=folder/'accounts'/k.policy.replace('|','_')
    meta=inputs._json(path/'COMMIT.json',cm['accounts'][k.policy])
    with inputs._npz(path/'account.npz',meta['sha256']) as data:
        if set(data.files)!=set(replay.FIELDS):
            raise ValueError('parent account fields')
        out={name:data[name] for name in data.files}
    with inputs._npz(folder/'economics.npz',cm['economics_sha256']) as econ:
        keys=econ['keys'].tolist()
        if len(set(keys))!=22 or set(keys)!=set(cm['accounts']) or len(keys)!=22:
            raise ValueError('4A cell inventory')
        row=keys.index(k.policy)
        if not econ['valid'][row].all():
            raise ValueError('invalid day')
        exact(out['daily'],econ['returns'][row],k.name+' daily vs cell')
        exact(out['extrema'],econ['extrema'][row],k.name+' intraday vs cell')
    expected=dict(design_sha256=PARENT_DESIGN,forecast_sha256=forecast['E_sha256'],
                  clock_sha256=hashlib.sha256(np.ascontiguousarray(E.t).tobytes()).hexdigest(),
                  breakout_sha256=hashlib.sha256(np.ascontiguousarray(E.b).tobytes()).hexdigest(),
                  grid_month_hashes=price_hashes,grid_source_identity=list(grid_identity),
                  fold=k.fold,seed=k.e,policy=k.policy,cutoff=.20,
                  lo=inputs._ms(k.year),end=inputs._ms(k.year+1))
    replay.verify_parent(k,E.t,E.b,E.p_ref,grid,exact_direction,out,expected,meta)
    return out

