"""Shutdown regressions. Use a synthetic peer, never a public exchange."""
import asyncio
import fcntl
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from monitor import close_reader, collect, run
from stream import Tape

class Socket:
    def __init__(self):
        self.transport=self
        self.closing=asyncio.Event()
        self.release=asyncio.Event()
        self.aborted=False
        self.recv_started=asyncio.Event()
    async def __aenter__(self):
        return self
    async def __aexit__(self,*args):
        self.closing.set()
        await self.release.wait()
    async def send(self,msg):
        self.message=json.loads(msg)
    async def recv(self):
        self.recv_started.set()
        await asyncio.Event().wait()
    def abort(self):
        self.aborted=True
        self.release.set()

class ShutdownTests(unittest.IsolatedAsyncioTestCase):
    async def test_unresponsive_peer_is_bounded(self):
        peer=Socket()
        stop=asyncio.Event()
        tape=Tape()
        active={}
        task=asyncio.create_task(collect(tape,lambda *a,**kw:peer,stop,active))
        await asyncio.wait_for(peer.recv_started.wait(),2)
        await close_reader(task,stop,active,grace=.05)
        self.assertTrue(task.done() and stop.is_set() and peer.aborted)
        self.assertEqual(tape.reconnects,0)
        self.assertFalse(active)

    async def test_no_reconnect_after_stop_during_error(self):
        peer=Socket()
        stop=asyncio.Event()
        tape=Tape()
        async def fail():
            stop.set()
            peer.release.set()
            raise OSError("closed")
        peer.recv=fail
        await asyncio.wait_for(collect(tape,lambda *a,**kw:peer,stop,{}),1)
        self.assertEqual(tape.reconnects,0)

    async def test_stop_panel_after_socket_shutdown(self):
        peer=Socket()
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            a=SimpleNamespace(seconds=.35,dir=folder,start=10000.0)
            with patch('websockets.asyncio.client.connect',new=lambda *a,**kw:peer):
                t=asyncio.create_task(run(a,None,None))
                await asyncio.wait_for(peer.closing.wait(),2)
                self.assertTrue(json.loads((folder/'panel.json').read_text())['running'])
                with (folder/'writer.lock').open() as f:
                    with self.assertRaises(BlockingIOError):
                        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    peer.release.set()
                    with self.assertRaisesRegex(RuntimeError,'no valid public feed'):
                        await t
                    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.assertFalse(json.loads((folder/'panel.json').read_text())['running'])

