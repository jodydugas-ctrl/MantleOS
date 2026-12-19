"""Run under a real Tk display or xvfb-run; no production Notepad imports."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
import tkinter as tk
import unittest
from examples.reconstructed_face import ReconstructedFace
from runtime.TheCompiler import parse_anchor

class ReconstructedFaceTests(unittest.TestCase):
    def test_portable_face(self):
        p=Path(__file__).resolve().parents[1]/'examples'
        root=tk.Tk()
        self.addCleanup(lambda: root.destroy() if root.winfo_exists() else None)
        errors=[]
        with TemporaryDirectory() as td:
            path=Path(td)/'doc.txt'
            dialogs=SimpleNamespace(asksaveasfilename=lambda **kw:str(path),askopenfilename=lambda **kw:str(path))
            messages=SimpleNamespace(askyesno=lambda *a,**kw:True,showerror=lambda *a,**kw:errors.append(a),showinfo=lambda *a,**kw:None)
            w=ReconstructedFace(root,p,p,p,parse_anchor,dialogs,messages)
            root.update(); w.text.focus_force(); root.update()
            w.text.insert('1.0','a📝'); root.update()
            self.assertEqual(w.editor.text,'a📝')
            w.menus['Edit'].invoke('Select All'); root.update()
            self.assertEqual(w.selection(),(0,2))
            w.text.event_generate('<<Copy>>');root.update(); self.assertEqual(root.clipboard_get(),'a📝')
            w.text.event_generate('<<Cut>>');root.update(); self.assertEqual(w.editor.text,'')
            w.text.event_generate('<<Paste>>');root.update(); self.assertEqual(w.editor.text,'a📝')
            self.assertTrue(w.save()); self.assertEqual(path.read_bytes(),'a📝'.encode())
            self.assertTrue(w.new()); self.assertTrue(w.open()); self.assertEqual(w.editor.text,'a📝')
            self.assertFalse(errors)
            self.assertFalse(any(n.startswith('notepad_') for n in sys.modules))
