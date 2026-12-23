"""Regression checks for the local installer and launch guards. No services started."""
import fcntl
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from install_resume import FILES, install, sha, unpack

class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        for name in ("Gate_MoE_Forward_Codex.md","moe"):
            (self.root/name).touch()
        (self.root/"monitor.py").write_bytes(b"old")
        self.data={name:("x="+repr(name)).encode() for name in FILES}

    def test_existing_patch_and_repeat(self):
        with patch("install_resume.ORIGINAL",sha(b"old")):
            install(self.root,self.data)
            self.assertEqual((self.root/"private/monitor.original.py.bak").read_bytes(),b"old")
            install(self.root,self.data)
            for name in FILES:
                self.assertEqual((self.root/name).read_bytes(),self.data[name])

    def test_preserve_local_changes(self):
        with self.assertRaisesRegex(RuntimeError,'locally edited'):
            install(self.root,self.data)
        self.assertEqual((self.root/"monitor.py").read_bytes(),b"old")

    def test_no_overwriting_live_writer_or_history(self):
        d=self.root/"paper_state"
        d.mkdir()
        with patch("install_resume.ORIGINAL",sha(b"old")):
            with (d/"writer.lock").open('w') as f:
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                with self.assertRaisesRegex(RuntimeError,"still holds"):
                    install(self.root,self.data)
            (d/"paper.sqlite3").touch()
            with self.assertRaisesRegex(RuntimeError,"history"):
                install(self.root,self.data)

    def test_unexpected_content_rejected(self):
        archive=self.root/"fixture.zip"
        with zipfile.ZipFile(archive,"w") as z:
            for name,value in self.data.items():
                z.writestr(name,value)
            z.writestr('__main__.py',b'')
            z.writestr('files.json',json.dumps({}))
        with self.assertRaisesRegex(RuntimeError,'hash mismatch'):
            unpack(archive)
