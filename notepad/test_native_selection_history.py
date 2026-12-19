"""Native projections and history agreement through real existing owners."""
import unittest
from unittest.mock import patch
from notepad_surface import NeutralEditorSurface
from notepad_guard import CommandRejected
from notepad_clipboard import ClipboardOperationError, SelectionRange
from elements.document_bindings import apply_SelectRange, apply_SelectAll

class NativeSelectionHistoryTests(unittest.TestCase):
    def test_real_selection_copy_and_search_use_binding(self):
        s=NeutralEditorSurface(); writes=[]
        s.enable_clipboard(lambda:'', writes.append);s.enable_search()
        s.text_changed('a📝e\u0301b'); before=s.document.snapshot(),s.history.snapshot()
        with patch('notepad_clipboard.apply_SelectAll', wraps=apply_SelectAll) as whole, patch('notepad_clipboard.apply_SelectRange',wraps=apply_SelectRange) as part:
            self.assertEqual(s.dispatch('select-all'),SelectionRange(0,5))
            s.copy_selection(1,4);self.assertEqual(writes,['📝e\u0301'])
            whole.assert_called_once_with('a📝e\u0301b');part.assert_called_once_with('a📝e\u0301b',1,4)
        self.assertEqual((s.document.snapshot(),s.history.snapshot()),before)
        with patch('notepad_search.apply_SelectRange',wraps=apply_SelectRange) as search:
            self.assertTrue(s.search.selected_match(s.document.snapshot(),'📝',1,2,True))
            search.assert_called_once_with('a📝e\u0301b',1,2)

    def test_direct_selection_rejects_before_host_write(self):
        s=NeutralEditorSurface();writes=[];s.enable_clipboard(lambda:'',writes.append);s.text_changed('abc')
        before=s.document.snapshot(),s.history.snapshot()
        for selected in (SelectionRange(-1,2),SelectionRange(2,1),SelectionRange(0,4),SelectionRange(True,2)):
            with self.assertRaises(ClipboardOperationError):s.clipboard.write_selection(before[0],selected)
        self.assertEqual(writes,[]);self.assertEqual((s.document.snapshot(),s.history.snapshot()),before)

    def test_history_agreement_rejects_wrong_record_at_same_revision(self):
        s=NeutralEditorSurface();s.text_changed('first');s.text_changed('second')
        s.history._undo[-1]=('first','unrelated')
        before=s.document.snapshot(),s.history.snapshot(),list(s.history._undo),list(s.history._redo)
        with self.assertRaisesRegex(CommandRejected,'document does not match recorded edit'):s.undo()
        self.assertEqual((s.document.snapshot(),s.history.snapshot(),s.history._undo,s.history._redo),before)
        s.history._undo[-1]=('first','second');self.assertEqual(s.undo().text,'first');self.assertEqual(s.redo().text,'second')
