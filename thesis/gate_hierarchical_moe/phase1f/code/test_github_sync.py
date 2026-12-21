"""Git tests use two disposable local repositories only, never the network."""
import os
import io
import shutil
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from github_sync import sync,github,Pending,git,MARK

@unittest.skipUnless(shutil.which("git"),"Git binary is unavailable")
class GitTests(unittest.TestCase):
    def setUp(self):
        ctx=redirect_stdout(io.StringIO())
        ctx.__enter__()
        self.addCleanup(ctx.__exit__,None,None,None)
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        base=Path(d.name)
        env={'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':os.devnull,
             'GIT_ALLOW_PROTOCOL':'file','HOME':str(base),'GIT_AUTHOR_NAME':'Tester',
             'GIT_AUTHOR_EMAIL':'test@example.invalid','GIT_COMMITTER_NAME':'Tester',
             'GIT_COMMITTER_EMAIL':'test@example.invalid'}
        p=patch.dict(os.environ,env)
        p.start()
        self.addCleanup(p.stop)
        self.remote=base/'local-only.git'
        self.root=base/'TradingUni'
        self.work=self.root/'experiments'/'gate_hierarchical_moe_phase1f_20261220T153000Z'
        self.code=self.work/'code'
        self.code.mkdir(parents=True)
        git(base,'init','--bare','--initial-branch=main',str(self.remote))
        self.g('init','--initial-branch=main')
        (self.root/'README').write_text('tracked\n')
        (self.root/'.gitignore').write_text('ignored.py\n')
        self.g('add','README','.gitignore')
        self.g('commit','-m','Initial')
        self.g('remote','add','origin',str(self.remote))
        self.g('push','-u','origin','main')
        (self.code/'sample.py').write_text('x=1')
        (self.code/'ignored.py').write_text('x=2')
        (self.code/'example.py').write_text("password=" + repr('fake-test-string'))
        (self.work/'private.log').write_text('test')
        (self.code/'test.bin').write_bytes(b'\x00')
    def g(self,*args):
        return git(self.root,*args)
    def run_local(self,stage='implementation'):
        with patch('github_sync.github',return_value='local/test'):
            return sync(self.work,stage)
    def test_scoped_verified_push_and_repeated_run(self):
        (self.root/'README').write_text('local unrelated changes\n')
        self.g('add','README')
        staged=self.g('show',':README')
        x=self.run_local()
        self.assertEqual(x['status'],'pushed',x)
        self.assertEqual(x['commit'],git(self.remote,'rev-parse','main'))
        self.assertEqual(self.g('show',':README'),staged)
        self.assertIn('README',self.g('diff','--cached','--name-only'))
        self.assertEqual(self.g('show','HEAD:README'),'tracked')
        listing=git(self.remote,'ls-tree','-r','--name-only','main').splitlines()
        self.assertEqual(len(listing),4,listing)
        self.assertIn('AGENTS.md',listing)
        self.assertTrue(any(f.endswith('sample.py') for f in listing))
        self.assertEqual(len(x['excluded']),1)
        self.assertEqual(len(x['ignored']),1)
        self.assertEqual(self.run_local()['status'],'verified')
        self.assertEqual((self.root/'AGENTS.md').read_text().count(MARK),1)
        (self.work/'review').mkdir()
        (self.work/'review'/'paired.csv').write_text('estimate\n0.1')
        self.assertEqual(self.run_local('results')['status'],'pushed')
    def test_existing_instructions_unchanged(self):
        path=self.root/'AGENTS.md'
        text='Push only to a protected branch after review.\n'
        path.write_text(text)
        self.g('add','AGENTS.md')
        self.g('commit','-m','Specific existing policy')
        self.g('push','origin','main')
        receipt=self.run_local()
        self.assertIn('existing Git instructions',receipt['policy'])
        self.assertEqual(path.read_text(),text)
    def test_unknown_remote_blocked(self):
        self.assertEqual(sync(self.work,'implementation')['status'],'pending')
        self.assertEqual(github('git@github.com:owner/project.git'),'owner/project')
        self.assertRaises(Pending,github,'https://github.com.invalid/owner/project.git')
    def test_unrelated_ahead_commit_withheld(self):
        prior=git(self.remote,'rev-parse','main')
        (self.root/'README').write_text('other work')
        self.g('commit','-am','Unrelated private work')
        self.assertEqual(self.run_local()['status'],'pending')
        self.assertEqual(prior,git(self.remote,'rev-parse','main'))

if __name__=='__main__':
    unittest.main()
