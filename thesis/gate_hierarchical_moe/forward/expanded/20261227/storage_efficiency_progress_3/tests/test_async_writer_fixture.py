import queue,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from async_writer_fixture import enqueue,MAX_MESSAGE
class AsyncWriterFixtureTest(unittest.TestCase):
 def test_full_queue_fails_closed_without_replacing_data(self):
  q=queue.Queue(maxsize=1);enqueue(q,b'first')
  with self.assertRaisesRegex(RuntimeError,'fail closed'):enqueue(q,b'second')
  self.assertEqual(q.get_nowait(),b'first')
 def test_oversized_message_is_rejected(self):
  with self.assertRaises(ValueError):enqueue(queue.Queue(),b'x'*(MAX_MESSAGE+1))
