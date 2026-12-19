"""Portable-only real-filesystem exercise without original owner modules."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
from examples.real_host import RealHost
from examples.reconstruct_editor import ReconstructedEditor
from runtime.TheCompiler import parse_anchor

class RealHostTests(unittest.TestCase):
    def test_portable_real_file_roundtrip(self):
        p=Path(__file__).resolve().parents[1]/'examples'
        with TemporaryDirectory() as td:
            path=str(Path(td)/'doc'); clip=['']
            e=ReconstructedEditor(p,p,p,parse_anchor,RealHost(lambda:clip[0],lambda t:clip.__setitem__(0,t)))
            e.dispatch('edit','a📝');e.dispatch('copy',{'start':1,'end':2})
            self.assertEqual(clip[0],'📝')
            e.dispatch('paste',{'start':0,'end':1})
            self.assertFalse(e.dispatch('save-as',{'path':path,'overwrite':False}).dirty)
            self.assertEqual(Path(path).read_bytes(),'📝📝'.encode())
            e.dispatch('new',{'discard':False}); self.assertEqual(e.dispatch('open',{'path':path,'discard':False}).text,'📝📝')
            Path(path).write_bytes(b'changed'); before=e.state()
            with self.assertRaises(ValueError): e.dispatch('save')
            self.assertEqual(e.state(),before)
            self.assertFalse(any(n.startswith('notepad_') for n in sys.modules))
