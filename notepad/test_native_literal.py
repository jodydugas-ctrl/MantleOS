"""Native search bindings through the existing authorized Notepad owners."""
import unittest
from unittest.mock import patch
from notepad_surface import NeutralEditorSurface
from notepad_guard import CommandRejected
from notepad_search import MatchRange
from elements.document_bindings import apply_FindLiteral, apply_ReplaceLiteral


class NativeLiteralTests(unittest.TestCase):
    def setUp(self):
        self.s = NeutralEditorSurface()
        self.s.enable_search()

    def test_native_find_and_selected_match(self):
        self.s.text_changed('📝Kk aaa')
        before = self.s.document.snapshot(), self.s.history.snapshot()
        with patch('notepad_search.apply_FindLiteral', wraps=apply_FindLiteral) as find:
            self.assertEqual(self.s.find('k', match_case=False), MatchRange(1,2))
            self.assertEqual(self.s.find('aa', 5, match_case=True, wrap=False), None)
            self.assertEqual(self.s.find('aa', 0, backwards=True), MatchRange(4,6))
            self.assertTrue(self.s.search.selected_match(before[0],'aa',4,6,True))
            self.assertFalse(self.s.search.selected_match(before[0],'a',4,6,True))
            self.assertEqual(find.call_count,5)
        self.assertEqual((self.s.document.snapshot(), self.s.history.snapshot()),before)

    def test_replace_count_noop_and_undo(self):
        self.s.text_changed('a.a a.a')
        before = self.s.document.snapshot(), self.s.history.snapshot()
        with patch('notepad_search.apply_ReplaceLiteral', wraps=apply_ReplaceLiteral) as replace:
            result=self.s.replace_all('a.a','a.a',match_case=True)
            self.assertEqual(result.count,2)
            self.assertEqual((self.s.document.snapshot(),self.s.history.snapshot()),before)
            result=self.s.replace_all('a.a',r'\1',match_case=True)
            self.assertEqual((result.count,result.snapshot.text),(2,r'\1 \1'))
            self.assertEqual(result.snapshot.revision,before[0].revision+1)
            self.assertEqual(replace.call_count,2)
        self.assertEqual(self.s.undo().text,before[0].text)
        self.assertEqual(self.s.redo().text,r'\1 \1')

    def test_native_refusal_preserves_owners(self):
        self.s.text_changed('aaa')
        before=self.s.document.snapshot(),self.s.history.snapshot()
        for action,payload in [('find',dict(query='',start=0,match_case=True,wrap=True,backwards=False)),
                               ('replace-all',dict(query='a',replacement=(),match_case=True)),
                               ('replace-one',dict(query='aa',replacement='x',start=0,end=3,match_case=True))]:
            with self.assertRaises(CommandRejected): self.s.dispatch(action,payload)
            self.assertEqual((self.s.document.snapshot(),self.s.history.snapshot()),before)
