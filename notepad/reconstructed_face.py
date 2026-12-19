"""Qualification Tk Face; no production owner imports. Serialized callbacks."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
from real_host import RealHost
from reconstruct_editor import ReconstructedEditor


class ReconstructedFace:
    def __init__(self, root, declarations, bindings, policies, parse_anchor,
                 dialogs=filedialog, messages=messagebox):
        self.root, self.dialogs, self.messages = root, dialogs, messages
        self.editor = ReconstructedEditor(declarations, bindings, policies, parse_anchor,
            RealHost(root.clipboard_get, self.write_clipboard))
        self.events = parse_anchor((policies / 'EditorEvents.anchor').read_text())
        face = json.loads((declarations / 'EditorFace.json').read_text())
        self.query = tk.StringVar(root); self.replacement = tk.StringVar(root)
        self.case = tk.BooleanVar(root); self.search = None
        actions = {'new': self.new, 'open': self.open, 'save': self.save,
                   'save-as': self.save_as, 'exit': self.close, 'find': self.search_panel,
                   'replace': lambda: self.search_panel(True), 'find-next': lambda: self.find(False),
                   'find-previous': lambda: self.find(True)}
        actions.update({token: lambda t=token: self.event(t) for token in
                        ('undo','redo','copy','cut','paste','selectall')})
        routed = {f'<<{n.title()}>>': 'virtual-'+n for n in ('copy','cut','paste')}
        for modifier in ('Control','Command'):
            routed.update({f'<{modifier}-{key}>':key.lower() for key in 'zacxvACXV'})
        routed.update({'<Control-y>':'y','<Control-Shift-Z>':'shift-z','<Command-Shift-Z>':'shift-z',
                       '<Control-Insert>':'control-insert','<Shift-Insert>':'shift-insert','<Shift-Delete>':'shift-delete'})
        blocked = ('<<PasteSelection>>','<<Clear>>','<Button-2>','<ButtonRelease-2>','<<Modified>>')
        if face['schema'] != 'mantleos.face/1' or set(face['menus']) != {'File','Edit'}:
            raise ValueError('invalid Face schema')
        for rows in face['menus'].values():
            for row in rows:
                if row and (len(row) not in (3,4) or any(type(v) is not str for v in row)
                            or row[1] not in actions or (len(row)==4 and row[3]!='disabled')):
                    raise ValueError('invalid menu')
        for target,key,action in face['shortcuts']:
            if target not in ('root','both') or key in routed or key in blocked or action not in actions:
                raise ValueError('invalid shortcut')
        bar=tk.Menu(root); self.menus={}; self.entries={}
        for label, rows in face['menus'].items():
            menu=self.menus[label]=tk.Menu(bar,tearoff=False)
            for row in rows:
                if not row: menu.add_separator(); continue
                title,action,accelerator,*state=row
                menu.add_command(label=title,command=actions[action],accelerator=accelerator,
                                 state=state[0] if state else 'normal')
                self.entries[action]=(menu,menu.index('end'))
            bar.add_cascade(label=label,menu=menu)
        root.config(menu=bar); root.geometry('780x520')
        self.text=tk.Text(root,undo=False,exportselection=False,wrap='word')
        self.text.pack(fill='both',expand=True)
        self.status=tk.StringVar(root); tk.Label(root,textvariable=self.status).pack(fill='x')
        self.text.bind('<<Modified>>',self.modified)
        for key in blocked[:-1]: self.text.bind(key,lambda _: 'break')
        for key,token in routed.items(): self.text.bind(key,lambda _,t=token:(self.event(t),'break')[1])
        for target,key,action in face['shortcuts']:
            for widget in (root,self.text) if target=='both' else (root,):
                widget.bind(key,lambda _,a=action:(actions[a](),'break')[1])
        root.protocol('WM_DELETE_WINDOW',self.close); self.paint(); self.text.focus_set()

    def write_clipboard(self,text):
        self.root.clipboard_clear(); self.root.clipboard_append(text); self.root.update_idletasks()

    def offset(self,index): return len(self.text.get('1.0',index))
    def index(self,offset): return f'1.0+{offset}c'
    def selection(self):
        try: return self.offset('sel.first'),self.offset('sel.last')
        except tk.TclError: return None
    def select(self,start,end,caret):
        self.text.tag_remove('sel','1.0','end')
        if start!=end: self.text.tag_add('sel',self.index(start),self.index(end))
        self.text.mark_set('insert',self.index(caret))
    def paint(self):
        snap=self.editor.snapshot(); path=self.editor.path
        if self.text.get('1.0','end-1c')!=snap.text:
            offset=self.offset('insert'); self.text.delete('1.0','end'); self.text.insert('1.0',snap.text)
            self.text.mark_set('insert',self.index(min(offset,len(snap.text))))
        self.text.edit_modified(False)
        self.root.title(('● ' if snap.dirty else '')+(Path(path).name if path else 'Untitled')+' — Anchor Notepad')
        self.status.set(('Unsaved edits' if snap.dirty else 'No unsaved edits')+'  |  '+(path or 'Untitled (not saved)'))
        for action in ('undo','redo'):
            menu,i=self.entries[action]; menu.entryconfigure(i,state='normal' if getattr(self.editor,action) else 'disabled')
    def send(self,action,payload=None):
        try: result=self.editor.dispatch(action,payload)
        except ValueError as exc:
            self.paint(); self.messages.showerror('Command refused',str(exc),parent=self.root); return False,None
        self.paint(); return True,result
    def modified(self,_=None):
        if self.text.edit_modified(): self.send('edit',self.text.get('1.0','end-1c'))
    def event(self,token):
        action,_=self.events.evaluate(token if token in self.events.inputs['event'] else 'unsupported')
        if action=='reject': return False
        if action in ('undo','redo'): return self.send(action)[0]
        if action=='select-all':
            ok,r=self.send(action)
            if ok: self.select(r.start,r.end,r.end)
            return ok
        sel=self.selection()
        if action!='paste' and not sel: return False
        start,end=sel or (self.offset('insert'),)*2
        before=len(self.editor.text); ok,_=self.send(action,dict(start=start,end=end))
        if ok and action in ('cut','paste'):
            cursor=start if action=='cut' else start+len(self.editor.text)-before+end-start
            self.select(cursor,cursor,cursor)
        return ok
    def close_search(self):
        if self.search is not None and self.search.winfo_exists():
            self.search.destroy()
        self.search = None
        self.text.focus_set()

    def search_panel(self, replacing=False):
        if self.search is not None and self.search.winfo_exists():
            if self.replacing == replacing:
                self.search.lift()
                self.search_entry.focus_set()
                return
            self.close_search()
        self.replacing = replacing
        dialog = self.search = tk.Toplevel(self.root)
        dialog.transient(self.root)
        dialog.title('Replace' if replacing else 'Find')
        dialog.resizable(False, False)
        fields = [('Find what:', self.query)]
        if replacing:
            fields.append(('Replace with:', self.replacement))
        for i, (label, variable) in enumerate(fields):
            tk.Label(dialog, text=label).grid(row=i, column=0, padx=8, pady=6, sticky='w')
            entry = tk.Entry(dialog, textvariable=variable, width=32)
            entry.grid(row=i, column=1, padx=8, pady=6)
            if not i:
                self.search_entry = entry
        tk.Checkbutton(dialog, text='Match case', variable=self.case).grid(row=2, columnspan=2, sticky='w')
        controls = tk.Frame(dialog)
        controls.grid(row=3, columnspan=2, padx=8, pady=8)
        buttons = [('Find Next', lambda: self.find(False))]
        if replacing:
            buttons.extend([('Replace', self.replace_one), ('Replace All', self.replace_all)])
        for label, fn in buttons + [('Close', self.close_search)]:
            tk.Button(controls, text=label, command=fn).pack(side='left', padx=3)
        dialog.protocol('WM_DELETE_WINDOW', self.close_search)
        dialog.bind('<Escape>', lambda _: (self.close_search(), 'break')[1])
        self.search_entry.focus_set()
        self.search_entry.selection_range(0, 'end')

    def find(self,backwards):
        if not self.query.get(): self.search_panel(); return False
        sel=self.selection(); start=sel[0 if backwards else 1] if sel else self.offset('insert')
        ok,r=self.send('find',dict(query=self.query.get(),start=start,match_case=self.case.get(),wrap=True,backwards=backwards))
        if ok and r is not None: self.select(r.start,r.end,r.start); self.text.see(self.index(r.start)); return True
        if ok: self.root.bell()
        return False
    def replace_one(self):
        sel=self.selection()
        if sel is None: return self.find(False)
        ok,_=self.send('replace-one',dict(query=self.query.get(),replacement=self.replacement.get(),start=sel[0],end=sel[1],match_case=self.case.get()))
        if ok: cursor=sel[0]+len(self.replacement.get()); self.select(cursor,cursor,cursor)
        return ok
    def replace_all(self):
        ok,r=self.send('replace-all',dict(query=self.query.get(),replacement=self.replacement.get(),match_case=self.case.get()))
        if ok:
            self.text.tag_remove('sel','1.0','end'); self.messages.showinfo('Replace All',f'Replaced {r.count} occurrence(s).',parent=self.root)
        return r.count if ok else 0
    def discard(self):
        return not self.editor.snapshot().dirty or self.messages.askyesno('Unsaved changes','Discard your unsaved edits?',parent=self.root) is True
    def new(self): return self.discard() and self.send('new',{'discard':True})[0]
    def open(self):
        path=self.dialogs.askopenfilename(parent=self.root,title='Open text file')
        return bool(path) and self.discard() and self.send('open',dict(path=path,discard=True))[0]
    def save(self): return self.send('save')[0] if self.editor.path else self.save_as()
    def save_as(self):
        path=self.dialogs.asksaveasfilename(parent=self.root,title='Save text file',defaultextension='.txt',confirmoverwrite=True)
        return bool(path) and self.send('save-as',dict(path=path,overwrite=True))[0]
    def close(self):
        if not self.discard(): return False
        self.root.destroy(); return True


if __name__ == '__main__':
    from mantleos37.TheCompiler import parse_anchor
    p=Path(__file__).resolve().parent
    root=tk.Tk(); ReconstructedFace(root,p,p/"elements",p/"mantleos37",parse_anchor); root.mainloop()
