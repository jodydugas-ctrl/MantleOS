"""Closed route/payload and observed effects on refusal."""
import itertools
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from notepad_guard import COMMANDS, CommandRejected, WhiteHoleCommandGuard
from notepad_surface import NeutralEditorSurface
from mantleos37.route_adapter import route_action
from elements.document_bindings import apply_ConfirmSelectedMatch


class CommandContractTests(unittest.TestCase):
    def surface(self):
        s = NeutralEditorSurface()
        s.enable_files(); s.enable_search()
        writes = []
        s.enable_clipboard(lambda: 'paste', writes.append)
        s.text_changed('draft')
        return s, writes

    def test_every_route_agrees_and_wrong_routes_refuse_before_host(self):
        s, writes = self.surface()
        self.assertEqual(set(COMMANDS), WhiteHoleCommandGuard.supported_actions)
        root = Path(__file__).parent
        self.assertEqual(set(COMMANDS), set(json.loads((root/'blueprint-manifest.json').read_text())['runtime_actions']))
        with TemporaryDirectory() as folder:
            path = Path(folder)/'unexpected.txt'
            before = s.document.snapshot(), s.history.snapshot(), s.file_session.snapshot()
            for action, spec in COMMANDS.items():
                self.assertEqual(route_action(action), spec['route'])
                for route in {'document','history','files','clipboard','search'} - {spec['route']}:
                    with patch('notepad_guard.route_action', return_value=route):
                        with self.assertRaisesRegex(CommandRejected,'route disagrees') as caught:
                            s.dispatch(action, {'path':str(path),'overwrite':True})
                    self.assertEqual(caught.exception.observed_effects, ())
                    self.assertEqual((s.document.snapshot(),s.history.snapshot(),s.file_session.snapshot()), before)
            self.assertFalse(path.exists()); self.assertEqual(writes, [])

    def test_all_exact_payload_shapes_and_types_reject(self):
        s, writes = self.surface()
        before = s.document.snapshot(), s.history.snapshot(), s.file_session.snapshot()
        values = {'Text':'x','Index':0,'Bool':False,'Path':'/unused'}
        for action, spec in COMMANDS.items():
            shape = spec['payload']
            if type(shape) is dict:
                good = {key: values[kind] for key,kind in shape.items()}
                invalid = [None, {**good, 'extra': 1}]
                for key,kind in shape.items():
                    invalid.extend([{k:v for k,v in good.items() if k != key},
                                    {**good,key:True if kind!='Bool' else 1}])
            else:
                invalid = [{}] if shape is None else [None, True, {}]
            for payload in invalid:
                with self.subTest(action=action,payload=payload), self.assertRaises(CommandRejected):
                    s.dispatch(action,payload)
                self.assertEqual((s.document.snapshot(),s.history.snapshot(),s.file_session.snapshot()), before)
        self.assertEqual(writes, [])

    def test_post_effect_refusals_retain_observed_host_return(self):
        s = NeutralEditorSurface(); s.enable_files(); s.text_changed('draft')
        writes=[]
        def write(text):
            writes.append(text); s.document.mark_saved(s.document.snapshot().revision)
        s.enable_clipboard(lambda:'paste',write)
        with self.assertRaises(CommandRejected) as refused:
            s.cut_selection(0,2)
        self.assertEqual(refused.exception.observed_effects, ('clipboard-write-returned',))
        self.assertEqual(writes,['dr']); self.assertEqual(s.document.snapshot().text,'draft')
        with TemporaryDirectory() as folder:
            path = Path(folder)/'out.txt'
            replace = os.replace
            def changed(src,dst):
                replace(src,dst); s.text_changed('later')
            with patch('notepad_files.os.replace', side_effect=changed):
                with self.assertRaises(CommandRejected) as refused:
                    s.save_file_as(str(path))
            self.assertEqual(refused.exception.observed_effects, ('file-replace-returned',))
            self.assertEqual(path.read_text(),'draft')
            self.assertIsNone(s.file_session.snapshot().path)
            self.assertEqual(s.document.snapshot().text,'later')

    def test_full_span_native_agreement(self):
        for selected in ('a','📝','a.b','e\u0301'):
            for first,last in itertools.product(range(len(selected)+2),repeat=2):
                if (first,last)==(0,len(selected)):
                    self.assertEqual(apply_ConfirmSelectedMatch(selected,first,last),selected)
                else:
                    with self.assertRaises(ValueError):
                        apply_ConfirmSelectedMatch(selected,first,last)

    def test_prepare_record_before_document_and_preserve_host_observation(self):
        s,writes = self.surface()
        before=s.document.snapshot(),s.history.snapshot(),list(s.history._undo),list(s.history._redo)
        for action,payload in [('edit','other'),('insert',{'offset':1,'text':'x'}),('delete',{'start':0,'end':1}),
                               ('replace-one',{'query':'draft','replacement':'x','start':0,'end':5,'match_case':True}),
                               ('replace-all',{'query':'draft','replacement':'x','match_case':True}),
                               ('cut',{'start':0,'end':1}),('paste',{'start':0,'end':1})]:
            with patch('notepad_history.apply_RecordHistory',side_effect=ValueError('negative control')):
                with self.assertRaises(CommandRejected) as refused:
                    s.dispatch(action,payload)
            self.assertEqual((s.document.snapshot(),s.history.snapshot(),s.history._undo,s.history._redo),before)
            self.assertEqual(refused.exception.observed_effects, {'cut':('clipboard-write-returned',),'paste':('clipboard-read-returned',)}.get(action,()))
        self.assertEqual(writes,['d'])

    def test_prepare_reset_before_new_or_open_commit(self):
        s,_=self.surface()
        before=s.document.snapshot(),s.history.snapshot(),s.file_session.snapshot()
        with TemporaryDirectory() as folder:
            path=Path(folder)/'in.txt'; path.write_text('loaded')
            for action,payload in [('new',{'discard':True}),('open',{'path':str(path),'discard':True})]:
                with patch('notepad_history.apply_ResetHistory',side_effect=ValueError('negative control')):
                    with self.assertRaises(CommandRejected) as refused:
                        s.dispatch(action,payload)
                self.assertEqual((s.document.snapshot(),s.history.snapshot(),s.file_session.snapshot()),before)
                self.assertEqual(refused.exception.observed_effects, ('file-read-returned',) if action=='open' else ())
