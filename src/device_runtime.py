"""Select a locally benchmark-verified training device, with explicit overrides."""
import json,platform
from pathlib import Path
import torch
PROFILE=Path('runs/device_benchmark/recommendation.json')
def configure_device(choice='auto',profile=PROFILE):
 if choice not in ('auto','cpu','cuda'):raise ValueError('device must be auto, cpu or cuda')
 info={}
 if profile.exists():
  info=json.loads(profile.read_text())
  if info.get('host')!=platform.node() or info.get('torch_version')!=torch.__version__ or not info.get('verified'):info={}
 cpu_threads=int(info.get('cpu_threads',1));cpu_threads=max(1,cpu_threads)
 if choice=='cuda':
  if not torch.cuda.is_available():raise RuntimeError('CUDA requested but unavailable in this process')
  selected='cuda';threads=1;reason='explicit CUDA'
 elif choice=='cpu':selected='cpu';threads=cpu_threads;reason='explicit CPU'
 elif info and info.get('device')=='cuda' and torch.cuda.is_available() and torch.cuda.get_device_name(0)==info.get('gpu_name'):
  selected='cuda';threads=int(info.get('threads',1));reason='fastest verified local benchmark'
 elif info and info.get('device')=='cpu':selected='cpu';threads=int(info.get('threads',cpu_threads));reason='fastest verified local benchmark'
 else:selected='cpu';threads=cpu_threads;reason='verified GPU unavailable or no matching benchmark; CPU fallback'
 torch.set_num_threads(threads);result={'requested':choice,'selected':selected,'cpu_threads':threads,'reason':reason};print('device_selection',json.dumps(result),flush=True);return torch.device(selected)
