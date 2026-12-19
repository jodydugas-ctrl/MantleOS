"""Round 4, N-EDIT-HISTORY (Neutral): bounded, document-bound undo/redo.

History owns the transition stacks, not document text, clean baseline, or
revision. Untrusted user intents must enter through WH-COMMAND-GUARD. This
module does not perform filesystem, clipboard, or network effects.
"""

from dataclasses import dataclass

from notepad_document import DocumentSnapshot, NeutralDocument, STATE_PLANS
from elements.plan import Operation, execute_plan, PlanRejected
from elements.document_bindings import (apply_RecordHistory, apply_ResetHistory,
                                        apply_UndoHistory, apply_RedoHistory)


class HistoryConflict(ValueError):
    """History is stale, mismatched, or has no requested transition."""


@dataclass(frozen=True)
class HistorySnapshot:
    """Read-only counts and the revision of the bound document."""

    undo_count: int
    redo_count: int
    expected_revision: int


class NeutralEditHistory:
    """Neutral N-EDIT-HISTORY: owns bounded undo/redo transitions."""

    anchor_id = "N-EDIT-HISTORY"
    canonical_type = "Neutral"

    def __init__(self, document: NeutralDocument, max_entries: int = 100) -> None:
        if not isinstance(document, NeutralDocument):
            raise TypeError("history requires N-DOCUMENT")
        if type(max_entries) is not int or max_entries < 1:
            raise ValueError("max_entries must be a positive integer")
        self._document = document
        self._max_entries = max_entries
        self._undo: list[tuple[str, str]] = []
        self._redo: list[tuple[str, str]] = []
        self._expected_revision = document.snapshot().revision

    def snapshot(self) -> HistorySnapshot:
        return HistorySnapshot(len(self._undo), len(self._redo), self._expected_revision)

    def validate_for(self, document: NeutralDocument) -> None:
        """Refuse stale histories or histories attached to another document."""
        if document is not self._document:
            raise HistoryConflict("history belongs to another document")
        if document.snapshot().revision != self._expected_revision:
            raise HistoryConflict("document changed outside this history")

    def prepare_reset(self, document, revision):
        if document is not self._document:
            raise HistoryConflict("history belongs to another document")
        try:
            return apply_ResetHistory(revision)
        except (TypeError, ValueError) as exc:
            raise HistoryConflict("invalid history reset") from exc

    def reset_for_document_load(self, document: NeutralDocument) -> None:
        self.commit_prepared(self.prepare_reset(document, document.snapshot().revision))

    def prepare_transition(self, document, before, after):
        """Compute the journal proposal while the document still matches before."""
        self.validate_for(document)
        if not isinstance(before, DocumentSnapshot) or not isinstance(after, DocumentSnapshot):
            raise HistoryConflict("record requires snapshots")
        if before != document.snapshot():
            raise HistoryConflict("transition does not match current document")
        try:
            return apply_RecordHistory(before.text, after.text, tuple(self._undo), tuple(self._redo),
                                       self._max_entries, self._expected_revision, before.revision, after.revision)
        except (TypeError, ValueError) as exc:
            raise HistoryConflict("invalid history transition") from exc

    def commit_prepared(self, proposal):
        """Commit an already validated proposal; only the serialized owner path calls this."""
        undo, redo, self._expected_revision = proposal
        self._undo[:], self._redo[:] = undo, redo

    def undo(self) -> DocumentSnapshot:
        """Restore prior text via the document's owner; preserve its baseline."""
        return self._restore(self._undo, self._redo, False)

    def redo(self) -> DocumentSnapshot:
        """Reapply the most recently undone edit through N-DOCUMENT."""
        return self._restore(self._redo, self._undo, True)

    def _restore(self, source, destination, redo):
        self.validate_for(self._document)
        def transfer(current):
            try:
                return (apply_RedoHistory if redo else apply_UndoHistory)(
                    tuple(source), tuple(destination), self._max_entries, current.text,
                    self._expected_revision, current.revision)
            except (TypeError, ValueError) as exc:
                if not source:
                    raise HistoryConflict("nothing to redo" if redo else "nothing to undo") from exc
                raise HistoryConflict("document does not match recorded undo" if redo else
                                      "document does not match recorded edit") from exc

        def commit(proposal):
            remaining, moved, target, next_revision = proposal
            result = self._document._accept((target, next_revision), None)
            source[:], destination[:], self._expected_revision = remaining, moved, next_revision
            return result

        ops = {"snapshot": Operation(self._document.snapshot), "transfer": Operation(transfer),
               "commit": Operation(commit, ("commit",))}
        try:
            return execute_plan(STATE_PLANS["restore"], {}, ops, {"commit"}, (DocumentSnapshot,))
        except PlanRejected as exc:
            raise HistoryConflict(str(exc)) from exc
