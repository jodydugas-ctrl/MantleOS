"""Notepad Round 2: N-DOCUMENT (Neutral).

Owns an in-memory plain-text document. A valid internal call updates document
state atomically; it does not interpret raw BlackHole intents, authorize a
user command, read/write files, or drive a UI. WH-COMMAND-GUARD authorizes untrusted command dispatch before this
Anchor changes state. N-FILE-SESSION invokes trusted baseline hooks.
"""
from dataclasses import dataclass
import json
from pathlib import Path
from elements.plan import Operation, execute_plan

STATE_PLANS = json.loads(Path(__file__).with_name("StatePlans.json").read_text(encoding="utf-8"))["plans"]
from elements.document_bindings import (
    apply_EditDocument as edit_range,
    apply_ReplaceDocument as replace_document,
    apply_InsertDocument as insert_document,
    apply_DeleteDocument as delete_document,
    apply_ConfirmDocument as confirm_document,
    apply_ProjectDocument as project_document,
)


@dataclass(frozen=True)
class DocumentSnapshot:
    """Immutable observation of the document's current state."""
    text: str
    revision: int
    dirty: bool


class NeutralDocument:
    """Neutral N-DOCUMENT: the sole owner of document content and baseline."""

    anchor_id = "N-DOCUMENT"
    canonical_type = "Neutral"

    def __init__(self, initial_text: str = "") -> None:
        if type(initial_text) is not str:
            raise TypeError("initial_text must be a string")
        self._text = initial_text
        self._baseline_text = initial_text
        self._revision = 0

    def snapshot(self) -> DocumentSnapshot:
        """Return a point-in-time value; do not expose mutable state."""
        text, revision, dirty = project_document(self._text, self._baseline_text, self._revision, 0)
        return DocumentSnapshot(text, revision, bool(dirty))

    def replace_text(self, text: str, *, history=None) -> DocumentSnapshot:
        """Replace the content. Identical content is a no-op."""
        return self._accept(replace_document(self._text, text, self._revision), history)

    def insert_text(self, offset: int, text: str, *, history=None) -> DocumentSnapshot:
        """Insert Unicode text at a code-point offset in the current text."""
        return self._accept(insert_document(self._text, offset, text, self._revision), history)

    def delete_range(self, start: int, end: int, *, history=None) -> DocumentSnapshot:
        """Delete Unicode code points in the half-open range [start, end)."""
        return self._accept(delete_document(self._text, start, end, self._revision), history)

    def replace_range(self, start: int, end: int, text: str, *, history=None) -> DocumentSnapshot:
        return self._accept(edit_range(self._text, start, end, text, self._revision), history)

    def load_clean_text(self, text: str, *, history=None) -> DocumentSnapshot:
        """Trusted internal API; prepare clean document and optional journal reset."""
        return self._accept(replace_document(self._text, text, self._revision), history, clean=True)

    def mark_saved(self, expected_revision: int) -> DocumentSnapshot:
        """Trusted internal API: acknowledge a completed write of this revision."""
        try:
            self._baseline_text = confirm_document(self._text, expected_revision, self._revision)
        except (TypeError, ValueError) as exc:
            raise ValueError("document changed during save") from exc
        return self.snapshot()

    def _accept(self, proposal, history, clean=False):
        """Prepare both owner proposals before mutation; serialized trusted calls only."""
        def project(proposal, baseline):
            text, revision = proposal
            _, _, dirty = project_document(text, baseline, revision, 0)
            return DocumentSnapshot(text, revision, bool(dirty))

        def commit(after, baseline, journal):
            self._text, self._revision, self._baseline_text = after.text, after.revision, baseline
            if history is not None:
                history.commit_prepared(journal)
            return after

        ops = {"snapshot": Operation(self.snapshot), "text": Operation(lambda p: p[0]),
               "project": Operation(project), "commit": Operation(commit, ("commit",)),
               "record": Operation(lambda before, after: history.prepare_transition(self, before, after) if history is not None else None),
               "reset": Operation(lambda after: history.prepare_reset(self, after.revision) if history is not None else None)}
        values = {"proposal": proposal}
        if clean:
            del ops["record"]
        else:
            del ops["reset"]
            values["baseline"] = self._baseline_text
        return execute_plan(STATE_PLANS["clean" if clean else "edit"], values, ops, {"commit"}, (DocumentSnapshot,))
