"""Round 6: N-FILE-SESSION (Neutral) — file association and persistence.

Only the WH-COMMAND-GUARD may dispatch untrusted file intents here. This is
not a standalone security sandbox: its methods are trusted implementation
APIs. The GUI asks for human confirmation, then submits explicit proof flags
that the WhiteHole checks before any destructive change.

Plain-text UTF-8 files only. Writes are prepared in a sibling temporary file
and atomically replace their target when supported by the host filesystem.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
import stat
from pathlib import Path
import tempfile

from elements.document_bindings import apply_ConfirmWrite as confirm_write, apply_ConfirmHandoff as confirm_handoff, match
from elements.plan import Operation, execute_plan, PlanRejected
from notepad_document import DocumentSnapshot, NeutralDocument
from notepad_history import NeutralEditHistory
from mantleos37.TheCompiler import parse_anchor


FILE_PLANS = json.loads(Path(__file__).with_name("FilePlans.json").read_text(encoding="utf-8"))["plans"]


WRITE_POLICY = parse_anchor((Path(__file__).parent / 'mantleos37/FileWritePolicy.anchor').read_text(encoding='utf-8'))


def _regular_opener(path, flags):
    fd = os.open(path, flags | getattr(os, 'O_NONBLOCK', 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError('target is not a regular file')
    except BaseException:
        os.close(fd)
        raise
    return fd


def _read_regular(path, limit=-1):
    if not os.path.isfile(path):
        raise OSError('target is not a regular file')
    with open(path, 'rb', opener=_regular_opener) as handle:
        return handle.read(limit)


class FileSessionError(ValueError):
    """File or association change rejected; host return does not imply commit."""

    def __init__(self, message, observed_effects=()):
        super().__init__(message)
        self.observed_effects = tuple(observed_effects)


@dataclass(frozen=True)
class FileSessionSnapshot:
    path: str | None


class NeutralFileSession:
    """Neutral N-FILE-SESSION: owns active file association and disk I/O."""

    anchor_id = "N-FILE-SESSION"
    canonical_type = "Neutral"

    def __init__(self, document: NeutralDocument, history: NeutralEditHistory) -> None:
        if not isinstance(document, NeutralDocument):
            raise TypeError("file session requires N-DOCUMENT")
        if not isinstance(history, NeutralEditHistory):
            raise TypeError("file session requires N-EDIT-HISTORY")
        history.validate_for(document)
        self._document = document
        self._history = history
        self._path: str | None = None
        self._expected_hash: str | None = None

    def snapshot(self) -> FileSessionSnapshot:
        return FileSessionSnapshot(self._path)

    def validate_for(self, document: NeutralDocument, history: NeutralEditHistory) -> None:
        if document is not self._document or history is not self._history:
            raise FileSessionError("file session belongs to another document/history")
        history.validate_for(document)

    @staticmethod
    def require_path(path: object) -> str:
        """Explicit absolute regular-file destination/source only."""
        if type(path) is not str or not path or "\x00" in path or not os.path.isabs(path):
            raise FileSessionError("file path must be an absolute nonempty string")
        normalized = os.path.abspath(path)
        if os.path.isdir(normalized):
            raise FileSessionError("a directory cannot be used as a text file")
        return normalized

    def _run(self, name, values, operations, grants):
        spec = FILE_PLANS[name]
        if set(spec["grants"]) != set(grants):
            raise FileSessionError("file plan grants disagree with owner")
        try:
            return execute_plan(spec["plan"], values, operations, set(grants), (DocumentSnapshot,))
        except PlanRejected as exc:
            raise FileSessionError(str(exc), exc.observed_effects) from exc

    def _load_clean(self, text):
        return self._document.load_clean_text(text, history=self._history)

    def _associate(self, snapshot, path, digest):
        self._path, self._expected_hash = path, digest
        return snapshot

    def _association(self):
        return self._path or "", self._expected_hash or ""

    def _context(self, snapshot):
        return (*self._association(), str(snapshot.dirty))

    def new_document(self) -> DocumentSnapshot:
        return self._run("new", {"empty": "", "none": None}, {
            "load-clean": Operation(self._load_clean, ("document-clean", "history-reset")),
            "associate": Operation(self._associate, ("file-association-clear",)),
        }, ("document-clean", "history-reset", "file-association-clear"))

    def open_file(self, path: str) -> DocumentSnapshot:
        return self._run("open", {"path": self.require_path(path)}, {
            "snapshot": Operation(self._document.snapshot), "context": Operation(self._context),
            "read": Operation(self._read, ("file-read",), "file-read-returned"),
            "decode": Operation(self._decode), "digest": Operation(self._digest),
            "confirm-open": Operation(self._confirm_open),
            "load-clean": Operation(self._load_clean, ("document-clean", "history-reset")),
            "associate": Operation(self._associate, ("file-association",)),
        }, ("file-read", "document-clean", "history-reset", "file-association"))

    @staticmethod
    def _read(path):
        try:
            return _read_regular(path)
        except OSError as exc:
            raise FileSessionError(f"cannot open UTF-8 text file: {exc}") from exc

    @staticmethod
    def _decode(data):
        try:
            return data.decode("utf-8")
        except UnicodeError as exc:
            raise FileSessionError(f"cannot open UTF-8 text file: {exc}") from exc

    @staticmethod
    def _digest(data):
        return hashlib.sha256(data).hexdigest()

    def _confirm_open(self, text, before, captured):
        current = self._document.snapshot()
        try:
            self._history.validate_for(self._document)
            return confirm_handoff(text, before.revision, current.revision, captured, self._context(current))
        except ValueError as exc:
            raise FileSessionError("document or file session changed during open") from exc

    def save_file(self) -> DocumentSnapshot:
        if self._path is None:
            raise FileSessionError("untitled document requires Save As")
        return self._write(self._path, overwrite=True)

    def save_file_as(self, path: str, overwrite: bool) -> DocumentSnapshot:
        return self._write(self.require_path(path), overwrite=overwrite)

    def _write(self, path: str, overwrite: bool) -> DocumentSnapshot:
        if type(overwrite) is not bool:
            raise FileSessionError("overwrite confirmation must be a boolean")
        return self._run("write", {"path": self.require_path(path), "overwrite": overwrite}, {
            "snapshot": Operation(self._document.snapshot), "association": Operation(self._association),
            "encode": Operation(lambda before: before.text.encode("utf-8")),
            "authorize-write": Operation(self._authorize_write),
            "replace": Operation(self._replace, ("file-write",), "file-replace-returned"),
            "readback": Operation(self._readback), "confirm-write": Operation(self._confirm_write),
            "acknowledge": Operation(self._acknowledge, ("document-baseline",)),
            "associate-pair": Operation(lambda saved, association: self._associate(saved, *association), ("file-association",)),
        }, ("file-write", "document-baseline", "file-association"))

    def _authorize_write(self, path, overwrite, captured):
        try:
            kind = ('link' if os.path.islink(path) else 'regular' if os.path.isfile(path)
                    else 'other' if os.path.exists(path) else 'missing')
            decision, _ = WRITE_POLICY.evaluate(kind, 'yes' if overwrite else 'no',
                'yes' if path == captured[0] and captured[1] else 'no')
            if decision == 'digest':
                try:
                    match(path, captured[1], self._digest(_read_regular(path)))
                except ValueError as exc:
                    raise FileSessionError("file changed externally; use Save As to another path") from exc
            elif decision != 'allow':
                raise FileSessionError({
                    'reject-link': 'refusing to overwrite a symbolic link',
                    'reject-type': 'target is not a regular file',
                    'reject-overwrite': 'existing file requires overwrite confirmation',
                    'reject-missing': 'the original file disappeared since opening/saving',
                }.get(decision, 'invalid write policy decision'))
            if not os.path.isdir(os.path.dirname(path)):
                raise FileSessionError("destination folder does not exist")
        except OSError as exc:
            raise FileSessionError(f"unable to save file: {exc}") from exc
        return path

    @staticmethod
    def _replace(path, data):
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="wb", dir=os.path.dirname(path), prefix=".anchornotepad-",
                                             suffix=".tmp", delete=False) as handle:
                temporary = handle.name
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
            temporary = None
        except (OSError, UnicodeError) as exc:
            raise FileSessionError(f"unable to save file: {exc}") from exc
        finally:
            if temporary is not None:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass
        return path

    def _readback(self, path, data):
        try:
            if os.path.islink(path) or not os.path.isfile(path):
                raise OSError("target is not a regular file")
            return self._digest(_read_regular(path, len(data)+1))
        except OSError as exc:
            raise FileSessionError("write returned success; target verification unavailable") from exc

    def _confirm_write(self, path, data, observed, captured):
        try:
            return confirm_write(path, self._digest(data), observed, captured, self._association())
        except ValueError as exc:
            raise FileSessionError("write returned success; target content differs or file session changed") from exc

    def _acknowledge(self, snapshot):
        try:
            return self._document.mark_saved(snapshot.revision)
        except ValueError as exc:
            raise FileSessionError("file written; document changed during save") from exc
