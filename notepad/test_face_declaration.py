"""Desktop Face declaration is consumed, not just documented."""
from copy import deepcopy
from unittest.mock import patch
import unittest
from notepad_surface import FACE, TkNotepadWindow

class FaceDeclarationTests(unittest.TestCase):
    def test_menu_and_shortcut_declaration_drives_bindings(self):
        import tkinter as tk
        root=tk.Tk()
        try:
            spec=deepcopy(FACE)
            spec['menus']['File'][0][1]='exit'
            spec['shortcuts'].append(['root','<F8>','find'])
            with patch('notepad_surface.FACE',spec), patch.object(TkNotepadWindow,'request_close',autospec=True) as close, patch.object(TkNotepadWindow,'open_find',autospec=True) as find:
                window=TkNotepadWindow(root=root); root.update()
                window.file_menu.invoke('New')
                close.assert_called_once_with(window)
                self.assertTrue(root.bind('<F8>'))
                root.event_generate('<F8>'); root.update()
                find.assert_called_once_with(window)
        finally: root.destroy()

    def test_invalid_callback_or_protected_event_refused(self):
        import tkinter as tk
        for row in (['root','<F8>','__dict__'],['text','<F8>','find'],['both','<<Copy>>','exit'],['both','<<Modified>>','find']):
            root=tk.Tk()
            try:
                spec=deepcopy(FACE); spec['shortcuts'].append(row)
                with patch('notepad_surface.FACE',spec), self.assertRaisesRegex(ValueError,'invalid Face shortcut'):
                    TkNotepadWindow(root=root)
                self.assertFalse(root.cget('menu'))
            finally: root.destroy()
