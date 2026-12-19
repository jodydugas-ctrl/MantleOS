"""Exercise the two real Tk windows using injected decisions."""
from pathlib import Path
import tkinter as tk
import unittest
from notepad_surface import TkNotepadWindow
from reconstructed_face import ReconstructedFace
from test_reconstructed_face import Dialogs
from mantleos37.TheCompiler import parse_anchor
ROOT=Path(__file__).resolve().parent

class DialogTest(unittest.TestCase):
    def test_modes_cancel_and_exit(self):
        def visit(alt):
            root=tk.Tk()
            dialogs=Dialogs()
            if alt:
                w=ReconstructedFace(root,ROOT,ROOT/'elements',ROOT/'mantleos37',parse_anchor,dialogs,dialogs)
                menu=w.menus['Edit']; dialog=lambda:w.search; close=w.close
            else:
                w=TkNotepadWindow(root=root)
                w.messagebox=w.filedialog=dialogs
                menu=w.edit_menu; dialog=lambda:w.search_dialog; close=w.request_close
            def controls(widget):
                for child in widget.winfo_children():
                    if isinstance(child,tk.Button): yield child.cget('text')
                    yield from controls(child)
            seen=[]
            try:
                w.text.insert('1.0','draft');root.update()
                for title in ('Find…','Replace…','Find…'):
                    menu.invoke(title);root.update()
                    dlg=dialog()
                    self.assertEqual(dlg.title(),title[:-1])
                    menu.invoke(title);root.update()
                    self.assertIs(dlg,dialog())
                    seen.append((dlg.title(),list(controls(dlg)),w.text.get('1.0','end-1c')))
                dlg.focus_force();root.update();dlg.event_generate('<Escape>');root.update()
                self.assertIsNone(dialog())
                dialogs.answer=False
                self.assertFalse(close())
                self.assertEqual(w.text.get('1.0','end-1c'),'draft')
                dialogs.answer=True
                self.assertTrue(close())
                self.assertEqual(dialogs.questions,2)
                with self.assertRaises(tk.TclError):root.winfo_exists()
                return seen
            finally:
                try:root.destroy()
                except tk.TclError:pass
        self.assertEqual(visit(False),visit(True))
