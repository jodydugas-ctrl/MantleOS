"""Real host refusal, finite-policy use, and file substitution control."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest
from unittest.mock import patch
from notepad_files import WRITE_POLICY, _read_regular
from notepad_guard import CommandRejected
from notepad_surface import NeutralEditorSurface


class FileWritePolicyTests(unittest.TestCase):
    def test_policy_is_consumed_before_host_write(self):
        s = NeutralEditorSurface(); s.enable_files(); s.text_changed('draft')
        before = s.document.snapshot(), s.history.snapshot(), s.file_session.snapshot()
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'new.txt'
            with patch('notepad_files.WRITE_POLICY') as policy, patch.object(s.file_session, '_replace') as write:
                policy.evaluate.return_value = ('reject-type', 'idle')
                with self.assertRaisesRegex(CommandRejected, 'regular file'):
                    s.save_file_as(str(path))
                policy.evaluate.assert_called_once_with('missing','no','no')
                write.assert_not_called()
            self.assertEqual((s.document.snapshot(), s.history.snapshot(), s.file_session.snapshot()), before)
            self.assertFalse(path.exists())

    def test_fifo_open_refuses_without_hang_or_effect(self):
        # Disposable child bounds even the negative control, never open the pipe in the test runner.
        if not hasattr(os, 'mkfifo'):
            self.skipTest('POSIX named pipes unavailable')
        code = '''from tempfile import TemporaryDirectory
from pathlib import Path
import os
from notepad_surface import NeutralEditorSurface
from notepad_guard import CommandRejected
with TemporaryDirectory() as tmp:
    p=Path(tmp)/'pipe'; os.mkfifo(p)
    s=NeutralEditorSurface(); s.enable_files(); s.text_changed('draft')
    before=(s.document.snapshot(),s.history.snapshot(),s.file_session.snapshot())
    try: s.open_file(str(p),discard=True)
    except CommandRejected as exc:
        assert 'regular file' in str(exc) and exc.observed_effects == ()
    else: raise AssertionError('named pipe accepted')
    assert (s.document.snapshot(),s.history.snapshot(),s.file_session.snapshot()) == before
'''
        subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).parent, check=True, timeout=5)

    def test_opened_descriptor_is_checked_not_only_path(self):
        if not hasattr(os, 'mkfifo') or not hasattr(os, 'O_NONBLOCK'):
            self.skipTest('POSIX named pipes unavailable')
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'regular'; path.write_text('hello')
            pipe = Path(tmp)/'pipe'; os.mkfifo(pipe)
            real_open = os.open
            def substitute(name, flags, *args):
                self.assertTrue(flags & os.O_NONBLOCK)
                return real_open(pipe, flags, *args)
            with patch('notepad_files.os.open', side_effect=substitute):
                with self.assertRaisesRegex(OSError, 'regular file'):
                    _read_regular(str(path))
            self.assertEqual(_read_regular(str(path)), b'hello')
