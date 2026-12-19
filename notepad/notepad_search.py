"""Round 8: N-SEARCH-REPLACE (Neutral).

Document/history-bound, stateless literal substring search and replacement
semantics. WH validates every untrusted request and authorizes edits. This
Anchor never owns document text, revision, clean baseline, or undo history.
"""
from dataclasses import dataclass

from notepad_document import DocumentSnapshot, NeutralDocument
from notepad_history import NeutralEditHistory
from elements.document_bindings import apply_SelectRange, apply_FindLiteral, apply_ReplaceLiteral, apply_ConfirmSelectedMatch


class SearchOperationError(ValueError):
    """Search parameters or a requested match are invalid."""


@dataclass(frozen=True)
class MatchRange:
    start: int
    end: int


@dataclass(frozen=True)
class ReplaceResult:
    snapshot: DocumentSnapshot
    count: int


class NeutralSearchReplace:
    """N-SEARCH-REPLACE: calculate literal matches, not document state."""

    anchor_id = "N-SEARCH-REPLACE"
    canonical_type = "Neutral"

    def __init__(self, document: NeutralDocument, history: NeutralEditHistory):
        if not isinstance(document, NeutralDocument):
            raise TypeError("search requires N-DOCUMENT")
        if not isinstance(history, NeutralEditHistory):
            raise TypeError("search requires N-EDIT-HISTORY")
        history.validate_for(document)
        self._document = document
        self._history = history

    def validate_for(self, document: NeutralDocument, history: NeutralEditHistory):
        if document is not self._document or history is not self._history:
            raise SearchOperationError("search belongs to another document/history")
        history.validate_for(document)

    @staticmethod
    def _flag(value):
        if type(value) is not bool:
            raise SearchOperationError("search flags must be booleans")
        return int(value)

    @classmethod
    def find(cls, snapshot: DocumentSnapshot, query: str, start: int,
             match_case: bool, wrap: bool, backwards: bool = False) -> MatchRange | None:
        """Find next/previous non-overlapping literal occurrence, with wrap."""
        if not isinstance(snapshot, DocumentSnapshot):
            raise SearchOperationError("expected document snapshot")
        try:
            first, last = apply_FindLiteral(snapshot.text, query, start, cls._flag(match_case),
                                            cls._flag(wrap), cls._flag(backwards))
        except (TypeError, ValueError) as exc:
            raise SearchOperationError(str(exc)) from exc
        return MatchRange(first, last) if first != last else None

    @classmethod
    def selected_match(cls, snapshot: DocumentSnapshot, query: str,
                       start: int, end: int, match_case: bool) -> bool:
        if not isinstance(snapshot, DocumentSnapshot):
            raise SearchOperationError("expected document snapshot")
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(snapshot.text):
            raise SearchOperationError("replacement requires a valid selected match")
        try:
            selected = apply_SelectRange(snapshot.text, start, end)
            first, last = apply_FindLiteral(selected, query, 0, cls._flag(match_case), 0, 0)
        except (TypeError, ValueError) as exc:
            raise SearchOperationError(str(exc)) from exc
        try:
            apply_ConfirmSelectedMatch(selected, first, last)
            return True
        except ValueError:
            return False

    @classmethod
    def replace_all_text(cls, snapshot: DocumentSnapshot, query: str,
                         replacement: str, match_case: bool) -> tuple[str, int]:
        if not isinstance(snapshot, DocumentSnapshot):
            raise SearchOperationError("expected document snapshot")
        try:
            return apply_ReplaceLiteral(snapshot.text, query, replacement, cls._flag(match_case))
        except (TypeError, ValueError) as exc:
            raise SearchOperationError(str(exc)) from exc
