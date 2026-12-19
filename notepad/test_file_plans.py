"""Executable nested file plans; preserve known effects on typed refusals."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from notepad_files import FILE_PLANS
from notepad_guard import CommandRejected
from notepad_surface import NeutralEditorSurface

class FilePlanTests(unittest.TestCase):
    def test_read_returned_before_decode_refusal(self):
        s=NeutralEditorSurface(); s.enable_files(); s.text_changed('draft')
        before=s.document.snapshot(),s.history.snapshot(),s.file_session.snapshot()
        with TemporaryDirectory() as folder:
            path=Path(folder)/'invalid.txt'; path.write_bytes(b'\xff')
            with self.assertRaisesRegex(CommandRejected,'UTF-8') as caught:
                s.open_file(str(path),discard=True)
            self.assertEqual(caught.exception.observed_effects,('file-read-returned',))
            self.assertEqual((s.document.snapshot(),s.history.snapshot(),s.file_session.snapshot()),before)
            with self.assertRaises(CommandRejected) as missing:
                s.open_file(str(path)+'missing',discard=True)
            self.assertEqual(missing.exception.observed_effects,())

    def test_late_invalid_file_steps_refuse_before_host_or_state(self):
        s=NeutralEditorSurface(); s.enable_files(); s.text_changed('draft')
        before=s.document.snapshot(),s.history.snapshot(),s.file_session.snapshot()
        with TemporaryDirectory() as folder:
            path=Path(folder)/'in.txt'; path.write_text('loaded'); target=Path(folder)/'out.txt'
            for name,call in [('new',lambda:s.new_document(discard=True)),('open',lambda:s.open_file(str(path),discard=True)),('write',lambda:s.save_file_as(str(target)))]:
                for kind in ('reference','grant','arity'):
                    spec=deepcopy(FILE_PLANS[name])
                    if kind=='reference': spec['plan']['steps'].append(['late','missing'])
                    elif kind=='grant': spec['grants'].append('unexpected')
                    else: spec['plan']['steps'][-1].append('out')
                    with patch.dict(FILE_PLANS,{name:spec}), patch.object(s.file_session,'_read',wraps=s.file_session._read) as read, patch.object(s.file_session,'_replace',wraps=s.file_session._replace) as write:
                        with self.assertRaises(CommandRejected) as caught: call()
                        self.assertEqual(caught.exception.observed_effects,())
                        read.assert_not_called(); write.assert_not_called()
                    self.assertEqual((s.document.snapshot(),s.history.snapshot(),s.file_session.snapshot()),before)
                    self.assertFalse(target.exists())

    def test_declared_order_drives_file_operations(self):
        s=NeutralEditorSurface(); s.enable_files(); calls=[]
        with TemporaryDirectory() as folder:
            path=Path(folder)/'in.txt'; path.write_text('loaded')
            spec=deepcopy(FILE_PLANS['open']); steps=spec['plan']['steps']; steps[3],steps[4]=steps[4],steps[3]
            decode=s.file_session._decode; digest=s.file_session._digest
            for plan, expected in [(FILE_PLANS['open'],['decode','digest']),(spec,['digest','decode'])]:
                calls.clear()
                with patch.dict(FILE_PLANS,open=plan), patch.object(s.file_session,'_decode',side_effect=lambda data:(calls.append('decode'),decode(data))[1]), patch.object(s.file_session,'_digest',side_effect=lambda data:(calls.append('digest'),digest(data))[1]):
                    self.assertEqual(s.open_file(str(path)).text,'loaded')
                self.assertEqual(calls,expected)
                self.assertEqual(s.file_session.snapshot().path,str(path))
