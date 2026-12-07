import json,platform,sys
from pathlib import Path
from unittest.mock import patch
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from device_runtime import configure_device

def test_auto_uses_verified_cpu_fallback(tmp_path):
 p=tmp_path/'profile.json';p.write_text(json.dumps({'verified':True,'host':platform.node(),'torch_version':torch.__version__,'device':'cuda','gpu_name':'example','threads':1,'cpu_threads':4}))
 with patch('torch.cuda.is_available',return_value=False):
  assert configure_device('auto',p).type=='cpu';assert torch.get_num_threads()==4

def test_unverified_profile_falls_back(tmp_path):
 p=tmp_path/'profile.json';p.write_text(json.dumps({'verified':False,'host':platform.node(),'torch_version':torch.__version__,'device':'cpu','threads':8}))
 assert configure_device('auto',p).type=='cpu';assert torch.get_num_threads()==1
