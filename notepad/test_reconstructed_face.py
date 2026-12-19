"""Actual Tk widget differential; dialog responses injected, no user files."""
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest
from notepad_surface import TkNotepadWindow
from reconstructed_face import ReconstructedFace
from mantleos37.TheCompiler import parse_anchor

ROOT=Path(__file__).resolve().parent

class Dialogs:
    def __init__(self): self.path=''; self.answer=True; self.errors=[]; self.infos=[]; self.questions=0
    def askopenfilename(self,**kw): return self.path
    def asksaveasfilename(self,**kw): return self.path
    def askyesno(self,*a,**kw): self.questions+=1; return self.answer
    def showerror(self,*a,**kw): self.errors.append(a)
    def showinfo(self,*a,**kw): self.infos.append(a)

class FaceReconstructionTests(unittest.TestCase):
    def test_widget_differential(self):
        with TemporaryDirectory() as td:
            path=Path(td)/'example.txt'; invalid=Path(td)/'invalid.txt'; invalid.write_bytes(b'\xff')
            def journey(rebuilt):
                if path.exists(): path.unlink()
                root=tk.Tk(); dialogs=Dialogs()
                try:
                    if rebuilt:
                        w=ReconstructedFace(root,ROOT,ROOT/'elements',ROOT/'mantleos37',parse_anchor,dialogs,dialogs)
                        q,r,c=w.query,w.replacement,w.case
                        def state(): return (asdict(w.editor.snapshot()),*w.editor.state()[1:])
                        menu=w.menus; status=w.status
                        def select(a,b): w.select(a,b,a)
                        def close(): return w.close()
                        def save(): return w.save()
                        def rep_one(): return w.replace_one()
                    else:
                        w=TkNotepadWindow(root=root); w.messagebox=w.filedialog=dialogs
                        q,r,c=w.find_query,w.replace_value,w.find_match_case
                        d,h,f=w.surface.document,w.surface.history,w.surface.file_session
                        def state(): return (asdict(d.snapshot()),d._baseline_text,tuple(h._undo),tuple(h._redo),h._expected_revision,f._path,f._expected_hash)
                        menu={'File':w.file_menu,'Edit':w.edit_menu}; status=w.status_var
                        def select(a,b):
                            w.text.tag_remove('sel','1.0','end'); w.text.tag_add('sel',f'1.0+{a}c',f'1.0+{b}c'); w.text.mark_set('insert',f'1.0+{a}c')
                        def close(): return w.request_close()
                        def save(): return w.save_file()
                        def rep_one(): return w.replace_selection()
                    root.update(); w.text.focus_force(); root.update()
                    root.clipboard_clear(); root.clipboard_append('📝'); root.update()
                    rows=[]
                    def record(label):
                        root.update(); snap=state(); self.assertEqual(w.text.get('1.0','end-1c'),snap[0]['text'])
                        try: sel=tuple(len(w.text.get('1.0',x)) for x in ('sel.first','sel.last'))
                        except tk.TclError: sel=None
                        rows.append((label,snap,sel,len(w.text.get('1.0','insert')),root.title(),status.get(),
                                     tuple(menu['Edit'].entrycget(a,'state') for a in ('Undo','Redo')),
                                     root.clipboard_get(),path.read_bytes() if path.exists() else None,
                                     len(dialogs.errors),len(dialogs.infos),dialogs.questions))
                    def invoke(group,label): menu[group].invoke(label); record(label)
                    w.text.insert('1.0','a📝b a'); record('typing')
                    w.text.event_generate('<Control-z>'); record('undo shortcut')
                    w.text.event_generate('<Control-y>'); record('redo shortcut')
                    select(1,2); invoke('Edit','Copy')
                    w.text.event_generate('<<Cut>>'); record('virtual cut')
                    w.text.event_generate('<<Paste>>'); record('virtual paste')
                    invoke('Edit','Select All')
                    q.set('a'); r.set('Z'); c.set(True); select(0,0); w.text.tag_remove('sel','1.0','end')
                    invoke('Edit','Find Next'); invoke('Edit','Find Next'); invoke('Edit','Find Previous')
                    self.assertTrue(rep_one()); record('replace one')
                    w.replace_all(); record('replace all')
                    dialogs.path=''; self.assertFalse(save()); record('save cancelled')
                    dialogs.path=str(path); self.assertTrue(save()); record('save as fallback')
                    w.text.insert('end-1c','!'); record('dirty again')
                    dialogs.answer=False; invoke('File','New'); self.assertFalse(close()); record('exit refused')
                    dialogs.path=str(invalid); dialogs.answer=True; invoke('File','Open…')
                    dialogs.path=str(path); invoke('File','Open…'); invoke('File','New')
                    self.assertTrue(close()); return rows
                finally:
                    try: root.destroy()
                    except tk.TclError: pass
            reference=journey(False); actual=journey(True)
            self.assertEqual(len(reference),len(actual))
            for a,b in zip(reference,actual): self.assertEqual(a,b,a[0])
            print('Tk Face differential:',len(actual),'matched',flush=True)

    def test_bad_face_declaration_refused(self):
        import json, shutil
        with TemporaryDirectory() as td:
            p=Path(td)
            for name in ('EditorCommands.json','FilePlans.json','StatePlans.json'): shutil.copy(ROOT/name,p/name)
            face=json.loads((ROOT/'EditorFace.json').read_text()); face['shortcuts'].append(['both','<<Copy>>','exit'])
            (p/'EditorFace.json').write_text(json.dumps(face)); root=tk.Tk()
            try:
                with self.assertRaisesRegex(ValueError,'invalid shortcut'):
                    ReconstructedFace(root,p,ROOT/'elements',ROOT/'mantleos37',parse_anchor)
                self.assertFalse(root.cget('menu'))
            finally: root.destroy()
