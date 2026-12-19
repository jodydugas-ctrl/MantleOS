"""Typed pure command bindings through the existing guard and owners."""
from pathlib import Path
import unittest
from unittest.mock import patch
from elements.binding import compile_bundle
from notepad_document import NeutralDocument, DocumentSnapshot
from notepad_guard import CommandRejected, WhiteHoleCommandGuard
from notepad_history import NeutralEditHistory
from notepad_input import BlackHoleEditorInput
from logical_engine import LogicalMachine
import notepad_document
import notepad_history


class PayloadBindingTests(unittest.TestCase):
    def test_generated_payload_bindings(self):
        root = Path(__file__).resolve().parent/'elements'
        self.assertEqual(compile_bundle([p.read_text() for p in root.glob('*.anchor')]),
                         (root/'document_bindings.py').read_text())

    def test_native_calls_preserve_history_and_oracle(self):
        d = NeutralDocument('a📝b')
        h = NeutralEditHistory(d)
        g = WhiteHoleCommandGuard()
        ref = LogicalMachine('a📝b')
        for action, payload, method in [
            ('insert', {'offset':2,'text':'✅'}, 'insert_document'),
            ('delete', {'start':1,'end':2}, 'delete_document'),
            ('edit', 'a📝b', 'replace_document'),
            ('delete', {'start':0,'end':0}, 'delete_document'),
            ('edit', 'a📝b', 'replace_document'),
            ('undo', None, 'apply_UndoHistory'),
            ('redo', None, 'apply_RedoHistory')]:
            owner = notepad_history if action in ('undo', 'redo') else notepad_document
            with patch.object(owner, method, wraps=getattr(owner,method)) as native:
                actual = g.execute(BlackHoleEditorInput.receive(action,payload),d,h)
                native.assert_called_once()
            result = ref.send(action,payload)
            self.assertEqual(result['outcome'],'PREDICTED_FROM_ANCHORS')
            self.assertEqual(actual,DocumentSnapshot(ref.text,ref.revision,ref.dirty))
            self.assertEqual((h.snapshot().undo_count,h.snapshot().redo_count,h.snapshot().expected_revision),
                             (len(ref.undo),len(ref.redo),ref.expected_revision))

    def test_refused_payloads_and_stale_history_do_not_commit(self):
        d = NeutralDocument('a📝b')
        h = NeutralEditHistory(d)
        g = WhiteHoleCommandGuard()
        command = lambda a,p:g.execute(BlackHoleEditorInput.receive(a,p),d,h)
        command('edit','xyz')
        command('undo',None)
        for a,p in [('edit',None),('edit',True),('insert',{'offset':True,'text':'x'}),
                    ('insert',{'offset':4,'text':'x'}),('insert',{'offset':0,'text':None}),
                    ('insert',{'offset':0,'text':'a','revision':1}),('delete',{'start':2,'end':1}),
                    ('delete',{'start':0,'end':4}),('delete',{'start':0,'end':1,'replacement':'x'})]:
            before = d.snapshot(),h.snapshot(),list(h._undo),list(h._redo)
            with self.assertRaises(CommandRejected): command(a,p)
            self.assertEqual((d.snapshot(),h.snapshot(),h._undo,h._redo),before)
        d.replace_text('external')
        before = d.snapshot(),h.snapshot(),list(h._undo),list(h._redo)
        with patch.object(notepad_document,'delete_document',wraps=notepad_document.delete_document) as native:
            with self.assertRaises(CommandRejected): command('delete',{'start':0,'end':1})
            native.assert_not_called()
        self.assertEqual((d.snapshot(),h.snapshot(),h._undo,h._redo),before)

    def test_document_dispatch_requires_native_document_route(self):
        d=NeutralDocument('abc'); h=NeutralEditHistory(d); g=WhiteHoleCommandGuard()
        before=d.snapshot(),h.snapshot()
        for action,payload in [('edit','x'),('insert',{'offset':0,'text':'x'}),('delete',{'start':0,'end':1})]:
            with patch('notepad_guard.route_action',return_value='history'):
                with self.assertRaises(CommandRejected):
                    g.execute(BlackHoleEditorInput.receive(action,payload),d,h)
            self.assertEqual((d.snapshot(),h.snapshot()),before)
