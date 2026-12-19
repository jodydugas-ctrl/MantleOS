"""Notepad Round 8: WH-COMMAND-GUARD (WhiteHole).

BH-EDITOR-INPUT => WH-COMMAND-GUARD => N-DOCUMENT, optionally coordinating
N-EDIT-HISTORY, N-FILE-SESSION, N-CLIPBOARD-SELECTION and N-SEARCH-REPLACE. Direct Neutral methods are trusted
internal APIs and are not security barriers; the host/UI routes untrusted
commands through this WhiteHole. Only validated, opt-in file operations
and clipboard effects are authorized; network effects remain denied.
"""

import json
from functools import partial
from elements.plan import Operation, execute_plan, PlanRejected
from pathlib import Path

from notepad_document import DocumentSnapshot, NeutralDocument
from notepad_history import NeutralEditHistory
from notepad_files import NeutralFileSession
from notepad_clipboard import NeutralClipboardSelection, SelectionRange
from notepad_search import MatchRange, NeutralSearchReplace, ReplaceResult
from notepad_input import EditorIntent
from elements.document_bindings import apply_ConfirmHandoff as confirm_handoff
from mantleos37.route_adapter import route_action, replacement_allowed

COMMANDS = json.loads(Path(__file__).with_name("EditorCommands.json").read_text(encoding="utf-8"))["commands"]

class CommandRejected(ValueError):
    """Refused command; completed host calls are observations, not rollback."""

    def __init__(self, message, observed_effects=()):
        super().__init__(message)
        self.observed_effects = tuple(observed_effects)

class WhiteHoleCommandGuard:
    """WhiteHole WH-COMMAND-GUARD: validate, authorize, dispatch."""

    anchor_id = "WH-COMMAND-GUARD"
    canonical_type = "WhiteHole"
    supported_actions = frozenset({"edit", "insert", "delete", "read", "undo", "redo", "new", "open", "save", "save-as", "copy", "cut", "paste", "select-all", "find", "replace-one", "replace-all"})

    def execute(
        self,
        intent: EditorIntent,
        document: NeutralDocument,
        history: NeutralEditHistory | None = None,
        file_session: NeutralFileSession | None = None,
        clipboard: NeutralClipboardSelection | None = None,
        search: NeutralSearchReplace | None = None,
    ) -> DocumentSnapshot | SelectionRange | MatchRange | ReplaceResult | None:
        """Process one validated in-memory command with optional undo history.

        Backward compatible: edit/insert/delete/read without a history behave
        exactly as in Round 3. Undo/redo require a bound, current history.
        Clipboard commands require an explicitly bound N-CLIPBOARD-SELECTION.
        """
        if not isinstance(intent, EditorIntent):
            raise CommandRejected("expected a captured EditorIntent")
        if not isinstance(document, NeutralDocument):
            raise CommandRejected("expected an N-DOCUMENT owner")
        action = intent.action
        route = route_action(action)
        if route == "reject" or type(action) is not str or action not in self.supported_actions:
            raise CommandRejected("unsupported editor command")
        contract = COMMANDS.get(action)
        if contract is None or route != contract["route"]:
            raise CommandRejected("native route disagrees with command contract")
        if history is not None and not isinstance(history, NeutralEditHistory):
            raise CommandRejected("expected N-EDIT-HISTORY")

        payload = intent.payload
        self._validate_payload(payload, contract["payload"])
        if contract["history"] == "required" and history is None:
            raise CommandRejected("command requires editing history")
        owners = {"files": (file_session, NeutralFileSession, "file session"),
                  "clipboard": (clipboard, NeutralClipboardSelection, "clipboard selection"),
                  "search": (search, NeutralSearchReplace, "search owner")}
        if route in owners:
            owner, kind, label = owners[route]
            if not isinstance(owner, kind):
                raise CommandRejected(f"{route} actions require an explicitly bound {label}")
            try:
                owner.validate_for(document, history)
            except ValueError as exc:
                raise CommandRejected(str(exc)) from exc

        def history_current():
            if history is not None:
                history.validate_for(document)

        def handoff(proposed, before):
            history_current()
            current = document.snapshot()
            try:
                return confirm_handoff(proposed, before.revision, current.revision,
                                       (before.text, str(before.dirty)), (current.text, str(current.dirty)))
            except ValueError as exc:
                raise CommandRejected("document changed during clipboard operation") from exc

        def selection(before, start, end, nonempty=False):
            if start > end or end > len(before.text):
                raise CommandRejected("invalid clipboard selection range")
            if nonempty and start == end:
                raise CommandRejected("copy/cut requires selected text")
            return SelectionRange(start, end)

        def require(condition, message):
            if not condition:
                raise CommandRejected(message)

        def edit(operation, required=False):
            return Operation(partial(operation, history=history),
                             ("document", "history" if required else "history-if-bound"))

        ops = {"snapshot": Operation(document.snapshot), "history-current": Operation(history_current)}
        if route == "document":
            ops.update({"replace-optional": edit(document.replace_text),
                        "insert-optional": edit(document.insert_text), "delete-optional": edit(document.delete_range)})
        if route == "history":
            ops.update({"undo": Operation(history.undo, ("document", "history")),
                        "redo": Operation(history.redo, ("document", "history"))})
        if route == "files":
            ops.update({"discard": Operation(lambda before, discard: require(
                            replacement_allowed(action, before.dirty, discard), "unsaved changes require confirmed discard")),
                        "path": Operation(NeutralFileSession.require_path),
                        "new": Operation(file_session.new_document, ("document-clean", "history-reset", "file-association-clear")),
                        "open": Operation(file_session.open_file, ("document-clean", "history-reset", "file-association", "file-read"), "file-read-returned"),
                        "save": Operation(file_session.save_file, ("document-baseline", "file-association", "file-write"), "file-replace-returned"),
                        "save-as": Operation(file_session.save_file_as, ("document-baseline", "file-association", "file-write"), "file-replace-returned")})
        if route == "clipboard":
            ops.update({"range": Operation(selection), "nonempty-range": Operation(partial(selection, nonempty=True)),
                        "select-all": Operation(clipboard.select_all),
                        "clipboard-read": Operation(clipboard.read_selection_text, ("clipboard-read",), "clipboard-read-returned"),
                        "clipboard-write": Operation(clipboard.write_selection, ("clipboard-write",), "clipboard-write-returned"),
                        "handoff": Operation(handoff), "delete-required": edit(document.delete_range, True),
                        "replace-range": edit(document.replace_range, True)})
        if route == "search":
            ops.update({"find": Operation(search.find), "selected-match": Operation(search.selected_match),
                        "require-match": Operation(lambda match: require(match, "selected text does not match the search query")),
                        "replace-all": Operation(search.replace_all_text), "first": Operation(lambda pair: pair[0]),
                        "second": Operation(lambda pair: pair[1]), "replace-range": edit(document.replace_range, True),
                        "replace-required": edit(document.replace_text, True), "replace-result": Operation(ReplaceResult)})

        values = {"empty": "", "one": 1, "payload": payload}
        if type(payload) is dict:
            values.update(payload)
        grants = set(contract["commit"])
        if contract["effect"]:
            grants.add(contract["effect"])
        result_types = {"DocumentSnapshot": (DocumentSnapshot,), "SelectionRange": (SelectionRange,),
                        "MatchRange|null": (MatchRange, type(None)), "ReplaceResult": (ReplaceResult,)}
        if contract["result"] not in result_types:
            raise CommandRejected("invalid declared result type")
        try:
            result = execute_plan(contract["plan"], values, ops, grants, result_types[contract["result"]])
        except PlanRejected as exc:
            raise CommandRejected(str(exc), exc.observed_effects) from exc
        return result

    @staticmethod
    def _validate_payload(payload, schema):
        def check(value, kind):
            expected = {"Text": str, "Path": str, "Index": int, "Bool": bool}[kind]
            if type(value) is not expected or (kind == "Index" and value < 0):
                raise CommandRejected(f"invalid {kind} payload")
        if schema is None:
            if payload is not None:
                raise CommandRejected("command takes no payload")
        elif type(schema) is str:
            check(payload, schema)
        else:
            if type(payload) is not dict or payload.keys() != schema.keys():
                raise CommandRejected(f"payload must have exactly {sorted(schema)}")
            for key, kind in schema.items():
                check(payload[key], kind)
