## RC1 review update

The versioned descriptions below document the 3.30 baseline. In the review build, explicit role bindings carry a document identity and the matching history reference. Read ignores an absent journal. Ordinary edits may omit it. All other routes require a current journal, and file, clipboard and search operations require a matching capability before dispatch. A missing or foreign owner cannot reach a host call in the paired admission tests.

Find and Replace now use distinct transient dialogs, with focus, mode changes, Escape and close handling. Compare test_admission_rc.py and test_dialog_rc.py in the companion. The tests exercise the specified observations with injected responses. Native dialog internals, cosmetic identity, arbitrary concurrency and general-purpose application generation remain outside demonstrated coverage. No approval is implied.

# Production adapter inventory — 3.29 pre-RC

Audit of unchanged production sources. This is a source-to-responsibility inventory, not evidence that all callbacks are reconstructed. AdapterContracts.md gives the operation-level pre/postconditions for the command, state and file registries. The 3.29 real-host specimen substitutes the actual file and clipboard primitives, without importing the production owners. All plans, bindings, native policies, Face declarations and production modules retain their 3.28 bytes.

| Boundary | Declaration and implementation evidence | Disposition |
| --- | --- | --- |
| Input and guard | EditorCommands.json, finite route, BlackHoleEditorInput.receive, WhiteHoleCommandGuard.execute/_validate_payload | Command sequence exercised on both hosts; optional/mismatched owner binding and direct trusted APIs still outside alternate fixture |
| Document and history | StatePlans.json, 17 pure bindings, NeutralDocument and NeutralEditHistory | Proposal and serial commitment exercised; original separate owner objects/identity checks not reconstructed |
| File owner | FilePlans.json, FileWritePolicy.anchor, ConfirmWrite and ConfirmHandoff, NeutralFileSession | Actual file I/O exercised by generic RealHost; descriptor/race and platform limitations remain; not production substitution |
| Clipboard | EditorCommands.json, SelectRange, ConfirmHandoff, NeutralClipboardSelection | Actual Tk clipboard via explicit read/write capability exercised; no toolkit event reconstruction |
| Search | FindLiteral, ReplaceLiteral, ConfirmSelectedMatch and command plans | All supported commands compared; no search-dialog reconstruction |
| Desktop Face | EditorFace.json, EditorEvents.anchor, ProjectDocument, TkNotepadWindow | Menus/shortcuts partially declared; widget construction, event suppression, payload/selection conversion, search cursor/direction, confirmation/cancel, save-as fallback, repaint/error/title/status/menu enablement and exit policy still Python; OPEN |
| Browser Face | logical_shell.py, logical_engine.py, shell.js/html/css | Separate reference implementation; event wiring, coordinates, asynchronous requests, status/error and rendering remain; OPEN |

## Exact source inventory

The following is an AST inventory of Python functions and methods in the relevant unchanged production modules, with hashes. The JavaScript/HTML/CSS reference files are listed by hash, not analyzed as Python. Names are not contracts by themselves. Each remaining callback must be reconstructed from declarations or explicitly accepted as a trusted boundary; this document does not grant such acceptance.

### notepad_input.py

SHA-256 `bf9ff5d43a25199487b5f2aa365b147f300fdaf6ed58902606a1b3df0b6a9c5f`

`BlackHoleEditorInput.receive` (L25)

### notepad_guard.py

SHA-256 `5982fd5757d3b57251fd997ad36ba4bb57700514a3763389461415288eb26128`

`CommandRejected.__init__` (L29), `WhiteHoleCommandGuard.execute` (L40), `WhiteHoleCommandGuard._validate_payload` (L159)

### notepad_document.py

SHA-256 `a49e5a4c94ce0b795867279f63003d8f790e0f4a1cdf6b4f2d8433d5c837e786`

`NeutralDocument.__init__` (L38), `NeutralDocument.snapshot` (L45), `NeutralDocument.replace_text` (L50), `NeutralDocument.insert_text` (L54), `NeutralDocument.delete_range` (L58), `NeutralDocument.replace_range` (L62), `NeutralDocument.load_clean_text` (L65), `NeutralDocument.mark_saved` (L69), `NeutralDocument._accept` (L77)

### notepad_history.py

SHA-256 `98e9e5f3f4189963377d4db1f8b91a4f48832260c9e20fea9b2f373084dc6c4a`

`NeutralEditHistory.__init__` (L35), `NeutralEditHistory.snapshot` (L46), `NeutralEditHistory.validate_for` (L49), `NeutralEditHistory.prepare_reset` (L56), `NeutralEditHistory.reset_for_document_load` (L64), `NeutralEditHistory.prepare_transition` (L67), `NeutralEditHistory.commit_prepared` (L80), `NeutralEditHistory.undo` (L85), `NeutralEditHistory.redo` (L89), `NeutralEditHistory._restore` (L93)

### notepad_files.py

SHA-256 `c75a8c0fbfeafcf86ac37f96fb5ddd3cb8a71600dfee8d99ead7939725f3a9d1`

`_regular_opener` (L34), `_read_regular` (L45), `FileSessionError.__init__` (L55), `NeutralFileSession.__init__` (L71), `NeutralFileSession.snapshot` (L82), `NeutralFileSession.validate_for` (L85), `NeutralFileSession.require_path` (L91), `NeutralFileSession._run` (L100), `NeutralFileSession._load_clean` (L109), `NeutralFileSession._associate` (L112), `NeutralFileSession._association` (L116), `NeutralFileSession._context` (L119), `NeutralFileSession.new_document` (L122), `NeutralFileSession.open_file` (L128), `NeutralFileSession._read` (L139), `NeutralFileSession._decode` (L146), `NeutralFileSession._digest` (L153), `NeutralFileSession._confirm_open` (L156), `NeutralFileSession.save_file` (L164), `NeutralFileSession.save_file_as` (L169), `NeutralFileSession._write` (L172), `NeutralFileSession._authorize_write` (L185), `NeutralFileSession._replace` (L210), `NeutralFileSession._readback` (L231), `NeutralFileSession._confirm_write` (L239), `NeutralFileSession._acknowledge` (L245)

### notepad_clipboard.py

SHA-256 `faf9fca71eb61869957282dde8781885214489762478bf4c8440b59a23a4f6c4`

`NeutralClipboardSelection.__init__` (L38), `NeutralClipboardSelection.validate_for` (L57), `NeutralClipboardSelection.select_all` (L63), `NeutralClipboardSelection.write_selection` (L68), `NeutralClipboardSelection.read_selection_text` (L75)

### notepad_search.py

SHA-256 `b060f07f4badd7ac25b96aa5599aa9eaaa6168d235de3179c8d87cd5ebeb668a`

`NeutralSearchReplace.__init__` (L36), `NeutralSearchReplace.validate_for` (L45), `NeutralSearchReplace._flag` (L51), `NeutralSearchReplace.find` (L57), `NeutralSearchReplace.selected_match` (L70), `NeutralSearchReplace.replace_all_text` (L88)

### notepad_surface.py

SHA-256 `90c0072cdac143c85a7fd5bfaa994ad8dda5d5d0de68a4a182922fe9c3fa10e6`

`NeutralEditorSurface.__init__` (L42), `NeutralEditorSurface.enable_files` (L77), `NeutralEditorSurface.enable_clipboard` (L82), `NeutralEditorSurface.enable_search` (L91), `NeutralEditorSurface.find` (L96), `NeutralEditorSurface.replace_one` (L102), `NeutralEditorSurface.replace_all` (L107), `NeutralEditorSurface.copy_selection` (L112), `NeutralEditorSurface.cut_selection` (L115), `NeutralEditorSurface.paste_at` (L118), `NeutralEditorSurface.select_all` (L121), `NeutralEditorSurface.new_document` (L124), `NeutralEditorSurface.open_file` (L127), `NeutralEditorSurface.save_file` (L130), `NeutralEditorSurface.save_file_as` (L133), `NeutralEditorSurface.dispatch` (L136), `NeutralEditorSurface.display` (L141), `NeutralEditorSurface.text_changed` (L149), `NeutralEditorSurface.undo` (L152), `NeutralEditorSurface.redo` (L155), `NeutralEditorSurface.can_exit` (L158), `TkNotepadWindow.__init__` (L188), `TkNotepadWindow._make_menus` (L242), `TkNotepadWindow._blocked_clipboard` (L282), `TkNotepadWindow._read_clipboard` (L285), `TkNotepadWindow._write_clipboard` (L289), `TkNotepadWindow._event_callback` (L295), `TkNotepadWindow._face_action` (L301), `TkNotepadWindow._selected_offsets` (L309), `TkNotepadWindow._selection_or_caret` (L321), `TkNotepadWindow._clipboard_action` (L328), `TkNotepadWindow.copy_selection` (L341), `TkNotepadWindow.cut_selection` (L347), `TkNotepadWindow.paste_clipboard` (L353), `TkNotepadWindow.select_all` (L371), `TkNotepadWindow._open_search_dialog` (L383), `TkNotepadWindow._close_search_dialog` (L420), `TkNotepadWindow.open_find` (L429), `TkNotepadWindow.open_replace` (L432), `TkNotepadWindow._find_in_direction` (L435), `TkNotepadWindow.find_next` (L461), `TkNotepadWindow.find_previous` (L464), `TkNotepadWindow.replace_selection` (L467), `TkNotepadWindow.replace_all` (L483), `TkNotepadWindow._on_text_modified` (L495), `TkNotepadWindow._paint` (L508), `TkNotepadWindow.undo` (L533), `TkNotepadWindow.redo` (L539), `TkNotepadWindow._confirm_discard` (L545), `TkNotepadWindow._file_action` (L552), `TkNotepadWindow.new_file` (L561), `TkNotepadWindow.open_file` (L566), `TkNotepadWindow.save_file` (L575), `TkNotepadWindow.save_file_as` (L581), `TkNotepadWindow.request_close` (L593), `TkNotepadWindow.run` (L605), `main` (L609)

### logical_engine.py

SHA-256 `8f690b9e917ef6e58d97a3b639768ea9c4c605d024ead82a5e5a0f09c141a0b7`

`require` (L31), `exact_object` (L36), `index` (L41), `virtual_path` (L46), `digest` (L53), `ViewResult.as_dict` (L63), `LogicalMachine.__init__` (L79), `LogicalMachine._check_contract_integrity` (L105), `LogicalMachine.dirty` (L119), `LogicalMachine.state` (L122), `LogicalMachine.logical_state` (L134), `LogicalMachine._set` (L149), `LogicalMachine._history_current` (L164), `LogicalMachine._range` (L167), `LogicalMachine._clipboard_read` (L175), `LogicalMachine._clipboard_write` (L180), `LogicalMachine._read_file` (L185), `LogicalMachine._write_file` (L195), `LogicalMachine._match_pattern` (L201), `LogicalMachine._dispatch` (L206), `LogicalMachine.send` (L327), `LogicalMachine.reasoning_prompt` (L367)

### logical_shell.py

SHA-256 `575d53f32dcc8816d3f31770aba7db2ff09d5db62bc83f47754bd8bd2b0640cd`

`LocalHost.__init__` (L28), `Handler.log_message` (L36), `Handler._send` (L39), `Handler._json` (L51), `Handler._body` (L58), `Handler.do_GET` (L71), `Handler.do_POST` (L94), `main` (L123)

### shell.js

SHA-256 `be3d65edd6d7438263db1f76e4aa9b521c04d6e8d2fe1cdbbe387fdd649f1d1c`

### shell.html

SHA-256 `20f2b7aee6195f12cb63db67ef07e06ca177ce750ee3cbd89655300b3a5b490b`

### shell.css

SHA-256 `faf0c69234fdc69fad8b9d828618563feef56b9817a87b08434f3212cbd172ac`
