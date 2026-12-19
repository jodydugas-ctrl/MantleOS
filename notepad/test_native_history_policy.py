import unittest
from unittest.mock import patch
from notepad_document import NeutralDocument
from notepad_history import NeutralEditHistory
from notepad_guard import WhiteHoleCommandGuard, CommandRejected
from notepad_input import BlackHoleEditorInput
from elements.document_bindings import apply_RecordHistory, apply_ResetHistory, apply_UndoHistory, apply_RedoHistory

class NativeHistoryPolicyTests(unittest.TestCase):
    def test_actual_history_calls_and_noop_redo(self):
        doc=NeutralDocument(); hist=NeutralEditHistory(doc,2); guard=WhiteHoleCommandGuard()
        def act(name,payload=None): return guard.execute(BlackHoleEditorInput.receive(name,payload),doc,hist)
        with patch('notepad_history.apply_RecordHistory',wraps=apply_RecordHistory) as rec, patch('notepad_history.apply_UndoHistory',wraps=apply_UndoHistory) as undo, patch('notepad_history.apply_RedoHistory',wraps=apply_RedoHistory) as redo, patch('notepad_history.apply_ResetHistory',wraps=apply_ResetHistory) as reset:
            for value in ('a','b','c'): act('edit',value)
            self.assertEqual(hist._undo,[('a','b'),('b','c')])
            act('undo'); before=hist.snapshot(); act('edit','b'); self.assertEqual(hist.snapshot(),before)
            self.assertEqual(act('redo').text,'c')
            act('undo'); act('edit','d'); self.assertEqual(hist._redo,[])
            doc.load_clean_text('new'); hist.reset_for_document_load(doc)
            self.assertEqual((hist._undo,hist._redo,hist.snapshot().expected_revision),([],[],doc.snapshot().revision))
            self.assertEqual((rec.call_count,undo.call_count,redo.call_count,reset.call_count),(5,2,1,1))

    def test_refusal_leaves_history_and_document_unchanged(self):
        doc=NeutralDocument(); hist=NeutralEditHistory(doc,2); guard=WhiteHoleCommandGuard()
        guard.execute(BlackHoleEditorInput.receive('edit','draft'),doc,hist)
        before=doc.snapshot(),hist.snapshot(),list(hist._undo),list(hist._redo)
        with patch('notepad_history.apply_UndoHistory',side_effect=ValueError('negative control')):
            with self.assertRaises(CommandRejected): guard.execute(BlackHoleEditorInput.receive('undo'),doc,hist)
        self.assertEqual((doc.snapshot(),hist.snapshot(),hist._undo,hist._redo),before)
        self.assertEqual(guard.execute(BlackHoleEditorInput.receive('undo'),doc,hist).text,'')
