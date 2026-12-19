"""Qualification host: regular-file I/O and explicitly bound text clipboard.

No editor policy, application state, dialogs or implicit grants. The caller
must authorize each operation. POSIX descriptor checks are not race-proof.
"""
import os
import stat
import tempfile


def _opener(path, flags):
    fd = os.open(path, flags | getattr(os, 'O_NONBLOCK', 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError('not a regular file')
    except BaseException:
        os.close(fd)
        raise
    return fd


class RealHost:
    def __init__(self, read_text, write_text):
        if not callable(read_text) or not callable(write_text):
            raise TypeError('explicit clipboard capabilities required')
        self.read_text, self.write_text = read_text, write_text

    def path(self, name):
        if type(name) is not str or not name or '\0' in name or not os.path.isabs(name):
            raise ValueError('absolute file path required')
        path = os.path.abspath(name)
        if os.path.isdir(path):
            raise ValueError('directory refused')
        return path

    def kind(self, path):
        return ('link' if os.path.islink(path) else 'regular' if os.path.isfile(path)
                else 'other' if os.path.exists(path) else 'missing')

    def parent_exists(self, path):
        return os.path.isdir(os.path.dirname(path))

    def read(self, path, limit=-1):
        try:
            if not os.path.isfile(path):
                raise OSError('not a regular file')
            with open(path, 'rb', opener=_opener) as f:
                return f.read(limit)
        except OSError as exc:
            raise ValueError('file read refused') from exc

    def readback(self, path, size):
        if self.kind(path) != 'regular':
            raise ValueError('readback target not regular')
        return self.read(path, size+1)

    def write(self, path, data):
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='wb', dir=os.path.dirname(path), delete=False) as f:
                temporary = f.name
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporary, path)
            temporary = None
        except OSError as exc:
            raise ValueError('file write refused') from exc
        finally:
            if temporary is not None:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass
        return path

    def copy(self, text):
        try:
            self.write_text(text)
        except Exception as exc:
            raise ValueError('clipboard write refused') from exc

    def paste(self):
        try:
            return self.read_text()
        except Exception as exc:
            raise ValueError('clipboard read refused') from exc
