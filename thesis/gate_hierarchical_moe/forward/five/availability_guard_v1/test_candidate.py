"""Connected strict-parent drain and recovery classification with disposable process and manager evidence."""
import argparse
from contextlib import ExitStack
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
INV = 'd'*32
UNIT = 'fixture-five.service'
BOOT = 'a'*32

CHILD = """
import json, os, socket, sqlite3, sys
from pathlib import Path
root = Path(sys.argv[1])
s = socket.socket(fileno=int(os.environ.pop('FIVE_CONTROL_FD')))
s.recv(32768)
ticks = int(Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19])
facts = dict(pid=os.getpid(),start_ticks=ticks,binding='fixture',cutoff=100,
             panel=str(root/'panels'/'fixture-session'/'panel.json'),folder=str(root),
             receipt=str(root/'receipt'),digest='fixture')
s.send(json.dumps(facts).encode()); assert json.loads(s.recv(32768))=={'ack':'fixture'}
assert s.recv(1)==b''
with sqlite3.connect(root/'fixture.sqlite3') as db:
    db.execute('create table drains(checkpoint integer, worker integer)')
    db.execute('insert into drains values(?,?)',(200,os.getpid()))
"""

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class Candidate(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.stack = stack
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        sys.path[:0] = [str(HERE), str(BASE/'host')]
        stack.enter_context(patch.dict(os.environ, {'INVOCATION_ID': INV}))
        for path, digest in [('host/successor.py','50789704318f1908465e6a718caf11ab04fa6b3f229161899f10c0dd5622301e'),
                             ('recovery/recover.py','de03227c76565a20ca7434932209d8b68cf70a88ee8ea4f224fb60f5533cf11f')]:
            data=(BASE/path).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),digest)
            target=self.root/path
            target.parent.mkdir()
            target.write_bytes(data)
            subprocess.run(['patch','--batch','--forward','-p1','-i',str(HERE/(target.stem+'.patch'))],
                           cwd=self.root,check=True,stdout=subprocess.PIPE)
        self.s = module('fixture_supervisor',self.root/'host/successor.py')
        self.r = module('fixture_recovery',self.root/'recovery/recover.py')
        stack.enter_context(patch.object(self.r.c, 'UNIT', UNIT))

    def capture(self, flags, warnings=(), fatal=()):
        root=self.root
        receipt=root/'receipt';receipt.write_text('{}')
        clean=dict(alerts=[],warnings=[],swap_pages=[200,2],free_bytes=40*1024**3,
                   memory_psi=[0,0],io_psi=[0,0],mem_available_kib=6*1024**2)
        samples=iter([clean,dict(clean,alerts=list(flags),warnings=list(warnings),swap_pages=[202,2])])
        def identity(pid):
            fields=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
            return dict(parent=int(fields[1]),ticks=int(fields[19]))
        sources=dict(guard4b=SimpleNamespace(identity=identity),
                     service_identity=SimpleNamespace(owner_is_held=lambda *a:True),
                     supervisor_lifecycle=SimpleNamespace(ExternalRetirementEvidence=lambda *a,**kw:None,
                          ParentGuard=lambda *a: SimpleNamespace(observe=lambda sample:(sample,list(fatal) if sample['alerts'] or sample['warnings'] else []))),
                     final_checkpoint_identity=SimpleNamespace(verified_interim=lambda *a:None),
                     clock_guard=SimpleNamespace(ClockProbe=lambda *a:SimpleNamespace(read=lambda:next(samples))),
                     five_worker=SimpleNamespace(stable_binding=lambda _: 'fixture'))
        self.stack.enter_context(patch.dict(sys.modules,sources))
        for key in ('ROOT','STATE','FOLDER','EVIDENCE','LEGACY','INTERIM'):
            self.stack.enter_context(patch.object(self.s,key,root))
        host=SimpleNamespace(grant=SimpleNamespace(allow=lambda _:None),
              worker_command=lambda:[sys.executable,'-IB','-c',CHILD,str(root)],frozen=lambda:None,
              units=SimpleNamespace(names={'paper':'fixture'},base=root))
        expected=dict(receipt=str(receipt),digest=self.s.sha(receipt),binding='fixture',cutoff=100)
        log=SimpleNamespace(get={'window':{'window':'fixture'},'final':expected}.get,put=lambda *a:None)
        import guard_receipt
        messages=[]
        def reporter(pid,ticks,key):
            return guard_receipt.StrictParent(pid,ticks,key,emit=lambda data,**_:messages.append(data))
        self.stack.enter_context(patch.object(self.s,'StrictParent',reporter))
        with self.assertRaises(RuntimeError) as raised:
            self.s.supervise(host,log,True)
        self.assertEqual(str(raised.exception),self.r.GUARD_PREFIX.removeprefix('RuntimeError: ')+repr(list(flags)))
        self.assertEqual(len(messages),1)
        with sqlite3.connect((root/'fixture.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
            checkpoint,worker=db.execute('select * from drains').fetchone()
        failure=json.loads(messages[0])
        self.assertEqual((failure['worker'],failure['sequence'],failure['panel_key']),(worker,2,'fixture-session'))
        self.assertEqual(failure['previous']['swap_pages'],[200,2])
        self.assertEqual(failure['current']['swap_pages'],[202,2])
        ts=time.monotonic_ns()//1000
        meta=dict(_BOOT_ID=BOOT,_SYSTEMD_USER_UNIT=UNIT,_SYSTEMD_INVOCATION_ID=INV)
        rows=[{**meta,'_PID':str(os.getpid()),'__MONOTONIC_TIMESTAMP':ts,'MESSAGE':messages[0]},
              {**meta,'_PID':str(worker),'__MONOTONIC_TIMESTAMP':ts+1,'MESSAGE':json.dumps(
                  dict(status='active_paper_clean_drain',last_timestamp_ms=checkpoint))},
              {**meta,'_PID':str(os.getpid()),'__MONOTONIC_TIMESTAMP':ts+2,'MESSAGE':'RuntimeError: '+str(raised.exception)},
              dict(_BOOT_ID=BOOT,_COMM='systemd',USER_UNIT=UNIT,USER_INVOCATION_ID=INV,
                   __MONOTONIC_TIMESTAMP=ts+3,MESSAGE=UNIT+': Start request repeated too quickly.')]
        return rows,ts+3+3600000000

    def test_connected_resource_and_invalid_evidence(self):
        rows,now=self.capture(['swap_activity'])
        assess=lambda data,when=now:self.r.assess_incident(data,INV,when)
        self.assertEqual(assess(rows).checkpoint,200)
        self.assertEqual(assess(rows,now-1).reason,'cooldown')
        cases=[rows[:idx]+rows[idx+1:] for idx in range(4)]
        cases.extend([rows[:3]+[dict(rows[2],MESSAGE=self.r.GUARD_PREFIX+"['lost_ownership']")]+rows[3:],
                      rows[:3]+[dict(rows[2],MESSAGE=self.r.GUARD_PREFIX+"[]")]+rows[3:],
                      [dict(rows[0],_PID='0')]+rows[1:],
                      [rows[0],dict(rows[1],_PID='0')]+rows[2:],
                      rows[:-1]+[dict(rows[-1],_BOOT_ID='b'*32)],
                      [dict(rows[0],MESSAGE='{malformed')]+rows[1:],
                      rows[:2]+[dict(rows[2],_SYSTEMD_INVOCATION_ID='b'*32)]+rows[3:],
                      rows+[rows[-1]]])
        for idx,c in enumerate(cases):
            with self.subTest(case=idx):
                self.assertIsNone(assess(c).checkpoint)

    def test_warning_with_resource(self):
        rows,now=self.capture(['swap_activity'],['clock unavailable'])
        self.assertIsNone(self.r.assess_incident(rows,INV,now).checkpoint)

    def test_warning_alone(self):
        rows,now=self.capture([],['missing swap telemetry'])
        self.assertIsNone(self.r.assess_incident(rows,INV,now).checkpoint)

    def test_mixed_identity(self):
        rows,now=self.capture(['swap_activity','handover_authorization_unverified'],fatal=['handover_authorization_unverified'])
        self.assertIsNone(self.r.assess_incident(rows,INV,now).checkpoint)


if __name__=='__main__':
    BASE=Path(sys.argv.pop(1)).resolve()
    unittest.main()
