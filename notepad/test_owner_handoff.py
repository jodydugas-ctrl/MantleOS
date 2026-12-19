"""Effect handoffs must not commit against obsolete owner observations."""
import builtins
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from notepad_guard import CommandRejected
from notepad_surface import NeutralEditorSurface


class OwnerHandoffTests(unittest.TestCase):
    def test_open_rechecks_document_after_read(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/'open.txt'
            path.write_text('loaded', encoding='utf-8')
            surface = NeutralEditorSurface()
            surface.enable_files()
            def read(*args, **kwargs):
                handle = builtins_open(*args, **kwargs)
                if str(args[0]) == str(path) and args[1] == 'rb':
                    surface.text_changed('intervening draft')
                return handle
            builtins_open = builtins.open
            with patch('builtins.open', side_effect=read):
                with self.assertRaisesRegex(CommandRejected, 'changed during open'):
                    surface.open_file(str(path))
            self.assertEqual(surface.dispatch('read').text, 'intervening draft')
            self.assertTrue(surface.dispatch('read').dirty)
            self.assertIsNone(surface.file_session.snapshot().path)
            self.assertEqual(surface.history.snapshot().undo_count, 1)

    def test_open_rechecks_association_at_same_revision(self):
        with TemporaryDirectory() as folder:
            path, other = Path(folder)/'open.txt', Path(folder)/'other.txt'
            path.write_text('loaded', encoding='utf-8')
            surface = NeutralEditorSurface()
            surface.enable_files()
            before = surface.dispatch('read')
            def read(*args, **kwargs):
                handle = builtins_open(*args, **kwargs)
                if str(args[0]) == str(path) and args[1] == 'rb':
                    surface.save_file_as(str(other))
                    self.assertEqual(surface.dispatch('read'), before)
                return handle
            builtins_open = builtins.open
            with patch('builtins.open', side_effect=read):
                with self.assertRaisesRegex(CommandRejected, 'changed during open'):
                    surface.open_file(str(path))
            self.assertEqual(surface.dispatch('read'), before)
            self.assertEqual(surface.file_session.snapshot().path, str(other))
            self.assertEqual(other.read_bytes(), b'')

    def test_clipboard_handoff_preserves_observed_effect_and_rejects_changed_context(self):
        surface = NeutralEditorSurface()
        surface.text_changed('draft')
        writes = []
        def write(text):
            writes.append(text)
            surface.document.mark_saved(surface.document.snapshot().revision)
        surface.enable_clipboard(lambda: '', write)
        history = surface.history.snapshot()
        revision = surface.document.snapshot().revision
        with self.assertRaisesRegex(CommandRejected, 'changed during clipboard'):
            surface.cut_selection(0, 2)
        self.assertEqual(writes, ['dr'])
        self.assertEqual(surface.document.snapshot().text, 'draft')
        self.assertEqual(surface.document.snapshot().revision, revision)
        self.assertFalse(surface.document.snapshot().dirty)
        self.assertEqual(surface.history.snapshot(), history)
