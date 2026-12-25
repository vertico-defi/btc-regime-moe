import io,unittest
from training_labels4a import Prefix
class BoundedLabels(unittest.TestCase):
 def test_no_read_ahead(self):
  src=io.BytesIO(b'head\n1\n2\nsecret\n');bounded=Prefix(src,3)
  with io.BufferedReader(bounded,buffer_size=8192) as f:self.assertEqual(f.read(),b'head\n1\n2\n')
  self.assertEqual(src.tell(),9);self.assertEqual(src.read(),b'secret\n')
