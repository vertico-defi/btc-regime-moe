"""Verify the recovery-only grant branch using disposable credential names and source copies."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'host')]
import release_pair

class Addendum(unittest.TestCase):
    def test_scoped_recovery_and_predecessor_rollback(self):
        real_run=subprocess.run
        def systemd(args,**kwargs):
            mapping={'--name=gate-five-production':'--name=gate-five-test-previous',
                     '--name=gate-five-bounded-swap-active':'--name=gate-five-test-amended'}
            return real_run([mapping.get(a,a) for a in args],**kwargs)
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            work=Path(tmp)
            host,alt=work/'host',work/'alternate'
            shutil.copytree(HERE.parent/'host',host)
            previous,current=release_pair.prepare(host,HERE/'staged',alt)
            spec=importlib.util.spec_from_file_location('fixture_cutover',alt/'cutover.py')
            mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
            mod.HERE,mod.STATE=host,work
            mod.AUTH=work/'test.cred'
            mod.NAMES=mod.fixture_names('a'*32)
            extra=work/'unrelated-source'
            extra.write_text('fixture')
            def sources():
                return {str(p):mod.sha(p) for p in (host/'cutover.py',host/'cold_start.py',host/'successor.py',extra)}
            mod.sources=sources
            mod.parameter_hashes=lambda:{}
            now=int(time.time())
            plan=dict(uid=os.getuid(),attempt='a'*32,actions=mod.ACTIONS,scope='production',
                      issued=now-1,switch_until=now+120,rollback_until=now+300,operate_until=now+900,
                      names=mod.NAMES,units={k:{} for k in mod.NAMES},sources=sources(),frozen_parameters={})
            def seal(doc,path,name):
                raw=real_run(['systemd-creds','--user','--with-key=host','--name='+name,'encrypt','-','-'],
                             input=mod.canonical(doc),capture_output=True,check=True).stdout
                path.write_bytes(raw)
                path.chmod(0o600)
            seal(plan,mod.AUTH,'gate-five-test-previous')
            credential=work/'bounded-swap-active.cred'
            with patch.object(mod.subprocess,'run',side_effect=systemd):
                grant=mod.Grant(mod.AUTH)
                self.assertTrue(grant.allow('open_recovery'))
                release_pair.select_release(host,alt,current,previous)
                with self.assertRaises(FileNotFoundError):grant.allow('open_recovery')
                approved=dict(purpose='approved-enrolled-recovery',uid=os.getuid(),files={
                    n:mod.sha(host/n) for n in release_pair.FILES},issued=now-1,operate_until=now+600,
                    predecessor=grant.fingerprint)
                seal(approved,credential,'gate-five-test-proposal')
                with self.assertRaises(subprocess.CalledProcessError):grant.allow('open_recovery')
                for changes in (dict(predecessor='0'*64),dict(operate_until=now-10),
                                dict(purpose='proposal-only'),dict(files={})):
                    seal({**approved,**changes},credential,'gate-five-test-amended')
                    with self.assertRaises(RuntimeError):grant.allow('open_recovery')
                seal(approved,credential,'gate-five-test-amended')
                self.assertTrue(grant.allow('open_recovery'))
                with self.assertRaises(RuntimeError):grant.allow('arm')
                extra.write_text('changed')
                with self.assertRaises(RuntimeError):grant.allow('supervise')
                extra.write_text('fixture')
                release_pair.select_release(host,alt,previous,current)
                self.assertTrue(grant.allow('open_recovery'))

if __name__=='__main__':unittest.main()
