"""Real-host differential: same path, reset host between independent journeys."""
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import tkinter as tk
import unittest
from reconstruct_editor import ReconstructedEditor
from real_host import RealHost
from mantleos37.TheCompiler import parse_anchor
from notepad_surface import NeutralEditorSurface
from test_reconstruction import outcome

ROOT=Path(__file__).resolve().parent

class RealReconstructionTests(unittest.TestCase):
    def test_real_file_and_tk_clipboard_journey(self):
        root=tk.Tk(); root.withdraw(); self.addCleanup(root.destroy)
        def write_clip(text):
            root.clipboard_clear(); root.clipboard_append(text); root.update_idletasks()
        with TemporaryDirectory() as folder:
            p=Path(folder); a,b,bad,missing,link,fifo=map(str,(p/'a',p/'b',p/'bad',p/'missing',p/'link',p/'fifo'))
            def reset():
                for f in p.iterdir(): f.unlink()
                Path(bad).write_bytes(b'\xff'); Path(link).symlink_to(bad)
                os.mkfifo(fifo)
                write_clip('📝')
            def span(i,j): return {'start':i,'end':j}
            def find(q): return dict(query=q,start=0,match_case=True,wrap=False,backwards=False)
            commands=[('read',None),('undo',None),('edit','a📝b'),('insert',{'offset':1,'text':'ß'}),('delete',span(1,2)),('undo',None),('redo',None),('select-all',None),('copy',span(1,2)),('cut',span(1,2)),('paste',span(1,1)),('find',find('b')),('replace-one',dict(query='b',replacement='a',start=2,end=3,match_case=True)),('replace-all',dict(query='a',replacement='z',match_case=True)),('new',{'discard':False}),('save-as',{'path':a,'overwrite':False}),('save-as',{'path':a,'overwrite':False}),('save',None),('new',{'discard':False}),('open',{'path':a,'discard':False}),('open',{'path':bad,'discard':True}),('open',{'path':missing,'discard':True}),('open',{'path':fifo,'discard':True}),('open',{'path':link,'discard':True}),('save-as',{'path':link,'overwrite':True}),('save-as',{'path':fifo,'overwrite':True}),('save-as',{'path':str(p/'no-dir'/'file'),'overwrite':True}),('edit','changed'),('external',None),('save',None),('save-as',{'path':b,'overwrite':False}),('copy',span(0,0)),('paste',span(0,999))]
            def run(dispatch,state):
                rows=[]
                for action,payload in commands:
                    if action=='external': Path(a).write_bytes(b'external'); continue
                    result=outcome(lambda:dispatch(action,payload))
                    files={f.name:f.read_bytes() for f in p.iterdir() if f.is_file() and not f.is_symlink()}
                    rows.append((action,result,state(),root.clipboard_get(),files))
                return rows
            reset(); actual=NeutralEditorSurface();actual.enable_files();actual.enable_search();actual.enable_clipboard(root.clipboard_get,write_clip)
            def actual_state():
                d,h,f=actual.document,actual.history,actual.file_session
                return asdict(d.snapshot()),d._baseline_text,tuple(h._undo),tuple(h._redo),h._expected_revision,f._path,f._expected_hash
            reference=run(actual.dispatch,actual_state)
            reset(); host=RealHost(root.clipboard_get,write_clip)
            rebuilt=ReconstructedEditor(ROOT,ROOT/'elements',ROOT/'mantleos37',parse_anchor,host)
            def rebuilt_state(): return (asdict(rebuilt.snapshot()),*rebuilt.state()[1:])
            observed=run(rebuilt.dispatch,rebuilt_state)
            self.assertEqual(len(reference),32)
            self.assertEqual(len({a for a,_ in commands if a!='external'}),17)
            for x,y in zip(reference,observed): self.assertEqual(x,y,x[0])
            self.assertEqual(dict((a,r[0]) for a,r,*_ in reference if a=='open')['open'],'refused')
            print('Real filesystem/Tk clipboard differential:',len(observed),'matched',flush=True)

    def test_known_effect_survives_failed_readback(self):
        with TemporaryDirectory() as folder:
            path=str(Path(folder)/'out')
            class InterveningHost(RealHost):
                def write(self,p,data):
                    result=super().write(p,data)
                    Path(p).write_bytes(b'changed')
                    return result
            host=InterveningHost(lambda:'',lambda t:None)
            e=ReconstructedEditor(ROOT,ROOT/'elements',ROOT/'mantleos37',parse_anchor,host)
            e.dispatch('edit','draft'); before=e.state()
            self.assertEqual(outcome(lambda:e.dispatch('save-as',{'path':path,'overwrite':False})),('refused',('file-replace-returned',)))
            self.assertEqual(e.state(),before);self.assertEqual(Path(path).read_bytes(),b'changed')
