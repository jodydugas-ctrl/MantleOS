"""Run from portable framework only: original Notepad owner sources absent."""
import unittest
from pathlib import Path
import sys
from examples.reconstruct_editor import ReconstructedEditor, VirtualHost
from runtime.TheCompiler import parse_anchor

class PortableReconstructionTests(unittest.TestCase):
    def test_all_commands_from_native_declarations(self):
        p=Path(__file__).resolve().parents[1]/'examples'
        host=VirtualHost({'/invalid':b'\xff'})
        e=ReconstructedEditor(p,p,p,parse_anchor,host)
        seen=set()
        def run(action,payload=None):
            seen.add(action)
            return e.dispatch(action,payload)
        self.assertEqual(run('read').text,'')
        self.assertEqual(run('edit','ab').text,'ab')
        self.assertEqual(run('insert',{'offset':2,'text':'c'}).text,'abc')
        self.assertEqual(run('delete',{'start':2,'end':3}).text,'ab')
        self.assertEqual(run('undo').text,'abc');self.assertEqual(run('redo').text,'ab')
        self.assertEqual(run('select-all').end,2)
        self.assertEqual(run('copy',{'start':0,'end':1}).text,'ab');self.assertEqual(host.clipboard,'a')
        self.assertEqual(run('cut',{'start':0,'end':1}).text,'b')
        self.assertEqual(run('paste',{'start':0,'end':0}).text,'ab')
        self.assertEqual(run('find',dict(query='b',start=0,match_case=True,wrap=False,backwards=False)).start,1)
        self.assertEqual(run('replace-one',dict(query='b',replacement='a',start=1,end=2,match_case=True)).snapshot.text,'aa')
        self.assertEqual(run('replace-all',dict(query='a',replacement='z',match_case=True)).count,2)
        self.assertFalse(run('save-as',{'path':'/out','overwrite':False}).dirty)
        self.assertEqual(host.files['/out'],b'zz');self.assertFalse(run('save').dirty)
        self.assertEqual(run('new',{'discard':False}).text,'')
        self.assertEqual(run('open',{'path':'/out','discard':False}).text,'zz')
        self.assertEqual(seen,set(e.commands));before=e.state()
        with self.assertRaises(ValueError) as caught:run('open',{'path':'/invalid','discard':True})
        self.assertEqual(caught.exception.observed_effects,('file-read-returned',));self.assertEqual(e.state(),before)
        self.assertFalse(any(name.startswith('notepad_') for name in sys.modules))
        print('Portable reconstruction:',e.binding_sha256,'17 commands + decode refusal')
