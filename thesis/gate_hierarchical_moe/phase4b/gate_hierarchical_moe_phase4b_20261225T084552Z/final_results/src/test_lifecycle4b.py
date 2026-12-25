import tempfile,unittest
from pathlib import Path
import numpy as np
import replay_bridge
from cross_keys import Key
from lifecycle4b import Lifecycle
class PilotPersistence(unittest.TestCase):
 def test_interruption_preserves_old_bytes_and_skips_committed(self):
  k=Key(1,42,43,'X1','A');out={n:np.array([i],dtype=np.float64) for i,n in enumerate(replay_bridge.FIELDS)}
  bind={'forecast_commit_sha256':'a'*64}
  with tempfile.TemporaryDirectory() as d:
   root=Path(d).resolve();folder=root/'pilot/accounts'/k.name
   def stop():raise InterruptedError()
   with self.assertRaises(InterruptedError):Lifecycle._pilot_store(root,k,out,bind,7,stop)
   self.assertFalse((folder/'COMMIT.json').exists())
   ok=Lifecycle._pilot_store(root,k,out,bind,7);self.assertEqual(ok['status'],'pass_pilot_account')
   self.assertEqual(len(list(folder.glob('account.npz.interrupted.*'))),1)
   self.assertEqual(Lifecycle._pilot_store(root,k,None,bind,7),ok)
   (folder/'account.npz').write_bytes(b'changed')
   with self.assertRaises(ValueError):Lifecycle._pilot_store(root,k,None,bind,7)
 def test_existing_account_is_validated_without_replay(self):
  from types import SimpleNamespace
  from unittest.mock import patch
  import kernels4b
  k=Key(1,42,43,'X1','A');out={n:np.array([i],dtype=np.float64) for i,n in enumerate(replay_bridge.FIELDS)}
  bind={'forecast_commit_sha256':'b'*64};E=SimpleNamespace(t=np.array([1],dtype=np.int64),b=np.array([.3]))
  with tempfile.TemporaryDirectory() as d:
   root=Path(d).resolve();Lifecycle._pilot_store(root,k,out,bind,7)
   obj=object.__new__(Lifecycle);obj.root=root
   with patch.object(replay_bridge,'validate') as validate,patch.object(kernels4b,'account',side_effect=AssertionError('replayed committed pilot')):
    found=obj._pilot_existing(k,E,{'p':np.array([.6])},None,bind,7,np.ones(1),None)
    self.assertIsNotNone(found);validate.assert_called_once()
if __name__=='__main__':unittest.main()
