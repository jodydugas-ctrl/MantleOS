"""Admission is compared to the live production guard, including event-free refusals."""
from pathlib import Path
from dataclasses import asdict
from tempfile import TemporaryDirectory
import unittest
from notepad_document import NeutralDocument
from notepad_history import NeutralEditHistory
from notepad_clipboard import NeutralClipboardSelection
from notepad_files import NeutralFileSession
from notepad_search import NeutralSearchReplace
from notepad_guard import WhiteHoleCommandGuard, COMMANDS
from notepad_input import EditorIntent
from reconstruct_editor import ReconstructedEditor, VirtualHost, Binding
from mantleos37.TheCompiler import parse_anchor
from test_reconstruction import outcome

ROOT=Path(__file__).resolve().parent
SPAN=dict(start=0,end=1)
CHANGE=dict(query='a',replacement='Z',match_case=True)
CASES=dict(read=None,edit='b',insert=dict(offset=1,text='X'),delete=SPAN,
           undo=None,redo=None,save=None,new=dict(discard=True),copy=SPAN,cut=SPAN,
           paste=SPAN,find=dict(query='a',start=0,match_case=False,backwards=False,wrap=True))
CASES.update({'select-all':None,'replace-one':dict(CHANGE,**SPAN),'replace-all':CHANGE})

class Admission(unittest.TestCase):
    def test_owner_matrix(self):
        with TemporaryDirectory() as td:
            filename=str(Path(td)/'input')
            Path(filename).write_bytes(b'load')
            cases=dict(CASES,open=dict(path=filename,discard=True))
            cases['save-as']=dict(path=str(Path(td)/'output'),overwrite=False)
            self.assertEqual(set(cases),set(COMMANDS))
            count=0
            for action,payload in cases.items():
                route=COMMANDS[action]['route']
                variants=['no-history','foreign-history','stale-history']
                if route in ('files','clipboard','search'):
                    variants+=['absent','foreign-doc','other-journal']
                for kind in variants:
                    with self.subTest(action=action,kind=kind):
                        count+=1
                        d=NeutralDocument('a')
                        alt=NeutralDocument('a')
                        h=NeutralEditHistory(d)
                        v=ReconstructedEditor(ROOT,ROOT/'elements',ROOT/'mantleos37',
                            parse_anchor,VirtualHost({filename:b'load'},[td],'p'),history=kind!='no-history')
                        v.text=v.baseline='a'
                        bound={}
                        calls=[]
                        if kind=='no-history': h=None
                        elif kind=='foreign-history':
                            h=NeutralEditHistory(alt)
                            v.history=Binding('history',object())
                        elif kind=='stale-history':
                            d.replace_text('changed')
                            v.text='changed';v.revision=1
                        elif kind=='absent': del v.owners[route]
                        else:
                            doc=alt if kind=='foreign-doc' else d
                            other=NeutralEditHistory(doc)
                            token=object() if doc is alt else v.document
                            v.owners[route]=Binding(route,token,Binding('history',token))
                            bound={'file_session':NeutralFileSession(doc,other),
                                   'clipboard':NeutralClipboardSelection(doc,other,
                                      lambda:calls.append('read') or 'p',lambda t:calls.append(t)),
                                   'search':NeutralSearchReplace(doc,other)}
                        actual=outcome(lambda:WhiteHoleCommandGuard().execute(EditorIntent(action,payload),d,h,**bound))
                        rebuilt=outcome(lambda:v.dispatch(action,payload))
                        self.assertEqual(actual,rebuilt)
                        accepted=action=='read' or (kind=='no-history' and action in ('edit','insert','delete'))
                        self.assertEqual(actual[0],'accepted' if accepted else 'refused')
                        self.assertEqual(asdict(d.snapshot()),asdict(v.snapshot()))
                        self.assertEqual(d._baseline_text,v.baseline)
                        self.assertEqual((v.undo,v.redo,v.expected),((),(),0))
                        if h is not None:self.assertEqual((h._undo,h._redo,h._expected_revision),([],[],0))
                        self.assertEqual((v.host.calls,calls),([],[]))
                        self.assertEqual({str(f):f.read_bytes() for f in Path(td).iterdir()},v.host.files)
            self.assertEqual(count,84)
            print('Production/reconstruction owner cases matched:',count)
