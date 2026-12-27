"""Inspect authenticated selected checkpoint tensor schema, without printing values."""
import hashlib,json,sys
from pathlib import Path
import torch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent
bindings=json.loads((ROOT/'receipts/EARLY_MODEL_BINDINGS.json').read_text());allowed={(EX/('gate_hierarchical_moe' if v['phase']=='phase1' else 'gate_hierarchical_moe_phase1b_20261219')/v['relative_path']):v['sha256'] for v in bindings['selected_files']}
for path in (EX/'gate_hierarchical_moe/runs/phase1/fold3_seed42/trend_best.pt',EX/'gate_hierarchical_moe/runs/phase1/fold3_seed42/gate_affine_best.pt',EX/'gate_hierarchical_moe/runs/phase1/fold3_seed42/free_best.pt',EX/'gate_hierarchical_moe_phase1b_20261219/runs/fold3_seed42/budget50/affine_real_best.pt'):
 if hashlib.sha256(path.read_bytes()).hexdigest()!=allowed.get(path):raise ValueError('checkpoint binding')
 obj=torch.load(path,map_location='cpu',weights_only=True);state=obj.get('model',obj);print(json.dumps({'name':path.name,'outer_keys':sorted(obj.keys()),'model_shapes':{k:list(v.shape) for k,v in state.items() if isinstance(v,torch.Tensor)}}))
