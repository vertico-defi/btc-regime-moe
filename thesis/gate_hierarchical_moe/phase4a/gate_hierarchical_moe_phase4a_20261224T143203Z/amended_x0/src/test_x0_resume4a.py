"""Protect frozen preflight evidence on guarded resume, using a local dummy stage."""
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import pipeline4a as pipeline


class ResumeTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        (self.root/'DESIGN_FROZEN.json').write_text('{}')
        self.called=Mock()
        self.timer=self.root/'grid_reader_pilot.json'
        self.timer.write_text('fixture')

    def invoke(self, task):
        with patch.object(pipeline,'ROOT',self.root),patch.object(sys,'argv',['synthetic',task]),\
             patch.dict(os.environ,{'PHASE4A_GUARD_PID':'test'}),\
             patch.dict(sys.modules,{'orchestrator4a':types.SimpleNamespace(run=self.called)}),\
             patch.object(pipeline.subprocess,'run',side_effect=AssertionError('would overwrite evidence')):
            pipeline.main()

    def test_predecessor_cannot_resume(self):
        with self.assertRaises(RuntimeError): self.invoke('run')
        self.called.assert_not_called()

    def test_seal_proposal_resumes_through_ordered_freeze(self):
        (self.root/'x0_amendment_proposal.json').write_text('{}')
        self.invoke('run')
        self.called.assert_called_once_with()
        self.assertEqual(self.timer.read_text(),'fixture')

    def test_freeze_protects_timed_evidence(self):
        for task in ('rehearsal','test','gridcheck','controlpilot','p20pilot'):
            with self.assertRaises(RuntimeError): self.invoke(task)
        self.called.assert_not_called()
        self.assertEqual(self.timer.read_text(),'fixture')
