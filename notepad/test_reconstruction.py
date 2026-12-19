"""Differential qualification: fresh native compiler output vs original owners."""
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from random import Random
import unittest
from reconstruct_editor import ReconstructedEditor, VirtualHost
from mantleos37.TheCompiler import parse_anchor
from notepad_surface import NeutralEditorSurface
from notepad_guard import COMMANDS

ROOT=Path(__file__).resolve().parent

def outcome(call):
    try:
        result=call()
        return ('accepted',None if result is None else asdict(result))
    except ValueError as exc:
        return ('refused',tuple(getattr(exc,'observed_effects',())))

class ReconstructionTests(unittest.TestCase):
    def test_differential_journey(self):
        with TemporaryDirectory() as folder:
            a,b,bad,missing=(str(Path(folder)/name) for name in ('a','b','invalid','missing'))
            Path(bad).write_bytes(b'\xff')
            host=VirtualHost({bad:b'\xff'},(folder,),clipboard='📝')
            virtual=ReconstructedEditor(ROOT,ROOT/'elements',ROOT/'mantleos37',parse_anchor,host)
            actual=NeutralEditorSurface(); actual.enable_files(); actual.enable_search()
            clipboard=['📝']; actual.enable_clipboard(lambda:clipboard[0],lambda text:clipboard.__setitem__(0,text))
            from hashlib import sha256
            self.assertEqual(virtual.binding_sha256,sha256((ROOT/'elements/document_bindings.py').read_bytes()).hexdigest())
            seen=set(); cases=0; counts={'accepted':0,'refused':0}
            def compare(action,payload=None,expected=None):
                nonlocal cases
                cases+=1; seen.add(action)
                x=outcome(lambda:actual.dispatch(action,payload));y=outcome(lambda:virtual.dispatch(action,payload))
                self.assertEqual(x,y,(action,payload,cases))
                counts[x[0]]+=1
                if expected: self.assertEqual(x[0],expected)
                d,h,f=actual.document,actual.history,actual.file_session
                self.assertEqual(asdict(d.snapshot()),asdict(virtual.snapshot()))
                self.assertEqual((d._baseline_text,tuple(h._undo),tuple(h._redo),h._expected_revision,f._path,f._expected_hash,clipboard[0]),
                    (virtual.baseline,virtual.undo,virtual.redo,virtual.expected,virtual.path,virtual.hash,host.clipboard))
                self.assertEqual({str(p):p.read_bytes() for p in Path(folder).iterdir()},host.files)
            def span(i,j):return {'start':i,'end':j}
            def search(q,start=0,case=False,wrap=True,back=False):return dict(query=q,start=start,match_case=case,wrap=wrap,backwards=back)
            compare('read',expected='accepted');compare('undo',expected='refused');compare('save',expected='refused')
            compare('edit','a📝b', 'accepted');compare('insert',{'offset':1,'text':'ß'},'accepted');compare('delete',span(1,2),'accepted')
            compare('undo',expected='accepted');compare('redo',expected='accepted');compare('select-all',expected='accepted')
            compare('copy',span(1,2),'accepted');compare('cut',span(1,2),'accepted');compare('paste',span(1,1),'accepted')
            compare('find',search('B'),'accepted');compare('replace-one',dict(query='b',replacement='A',start=2,end=3,match_case=True),'accepted')
            compare('replace-all',dict(query='a',replacement='z',match_case=False),'accepted')
            compare('new',{'discard':False},'refused');compare('save-as',{'path':a,'overwrite':False},'accepted')
            compare('save-as',{'path':a,'overwrite':False},'refused');compare('save',expected='accepted')
            compare('new',{'discard':False},'accepted');compare('open',{'path':a,'discard':False},'accepted')
            compare('open',{'path':bad,'discard':True},'refused');compare('open',{'path':missing,'discard':True},'refused')
            compare('edit','changed','accepted'); Path(a).write_text('external');host.files[a]=b'external'
            compare('save',expected='refused');compare('save-as',{'path':b,'overwrite':False},'accepted')
            compare('copy',span(1,1),'refused');compare('delete',span(0,999),'refused');compare('insert',{'offset':True,'text':'x'},'refused')
            compare('find',search(''),'refused');compare('replace-one',dict(query='z',replacement='a',start=0,end=1,match_case=True),'refused')
            self.assertEqual(seen,set(COMMANDS))
            # Stateful deterministic sequence across bounded history and search.
            rng=Random(328)
            for i in range(500):
                length=len(virtual.text); j=rng.randrange(length+1); k=rng.randrange(j,length+1)
                action=rng.choice(['edit','insert','delete','undo','redo','copy','cut','paste','find','replace-all','select-all','read'])
                t=rng.choice(['','a','ab','📝','İ','aa'])
                payload={'edit':t,'insert':{'offset':j,'text':t},'delete':span(j,k),'copy':span(j,k),'cut':span(j,k),'paste':span(j,k),
                         'find':search(rng.choice(['a','i','📝']),j,bool(i%2),bool(i%3),bool(i%5)),
                         'replace-all':dict(query='a',replacement=t,match_case=bool(i%2))}.get(action)
                compare(action,payload)
            self.assertEqual(cases,531)
            print("Reconstruction differential:",counts,flush=True)

    def test_rebuilt_plan_is_authoritative(self):
        host=VirtualHost(); e=ReconstructedEditor(ROOT,ROOT/'elements',ROOT/'mantleos37',parse_anchor,host)
        e.dispatch('edit','draft')
        e.commands['edit']['plan']['steps'][-1][-1]='empty'
        self.assertEqual(e.dispatch('edit','ignored').text,'')
        e.commands['copy']['plan']['steps'].append(['late','unknown'])
        e.dispatch('undo'); before=e.state()
        self.assertEqual(outcome(lambda:e.dispatch('copy',{'start':0,'end':1})),('refused',()))
        self.assertEqual(host.calls,[]);self.assertEqual(e.state(),before)
