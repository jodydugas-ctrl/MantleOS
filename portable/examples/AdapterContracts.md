## RC1 review update

The versioned descriptions below document the 3.30 baseline. In the review build, explicit role bindings carry a document identity and the matching history reference. Read ignores an absent journal. Ordinary edits may omit it. All other routes require a current journal, and file, clipboard and search operations require a matching capability before dispatch. A missing or foreign owner cannot reach a host call in the paired admission tests.

Find and Replace now use distinct transient dialogs, with focus, mode changes, Escape and close handling. Compare test_admission_rc.py and test_dialog_rc.py in the companion. The tests exercise the specified observations with injected responses. Native dialog internals, cosmetic identity, arbitrary concurrency and general-purpose application generation remain outside demonstrated coverage. No approval is implied.

# Notepad adapter boundary / 1 — headless qualification scope

This contract supplements the exact `EditorCommands.json`, `StatePlans.json`, `FilePlans.json`, finite `NotepadCommandRoute.anchor` and `FileWritePolicy.anchor`, and seventeen pure bindings. Those declarations specify ordering, typed payloads, and pure computations; the following specifies remaining trusted operations. No new canonical Anchor, Element, Gate, compiler profile or authority. The alternate implementation `reconstruct_editor.py` is an executable qualification specimen authored with knowledge of the current application, not an independent model response or a generic app generator. Production sources remain unchanged.

## State and admission

One serialized editor lifetime starts with empty text and clean baseline, revision 0, empty undo/redo and expected journal revision 0, no associated path or digest. Limit 100 unless explicitly configured positive. Document text, baseline and revision are authoritative; dirty is projected by ProjectDocument. Journal owns ordered pairs and expected revision; association owns path and last accepted SHA-256 of UTF-8 bytes. The virtual host owns byte files and clipboard. All owners explicitly opted in and bound to this single lifetime. In production, optional history is permitted on ordinary edits and read; file, clipboard, search and history require their respective bound owners. Owner identity, actual host permissions and user confirmations are not inferred from a successful pure calculation.

Accept only known action strings and exactly declared payload types/keys (Index exact nonnegative integer, never Boolean). Route using the finite policy for clean/no solely for classification, then require route agreement. New/Open separately evaluate actual dirty/discard. Validate owner identity and journal freshness where required. No unsupported action or malformed payload invokes an effect. The trusted plans are preflighted for references, arities and grant agreement, not a semantic proof. Errors refuse; completed known effect observations survive a later typed refusal. Success means the declared result, not external durability.

## Capability contracts

Operation names below are the names in the three executable plan registries. In this fixture a single bound object represents one serialized lifetime. Host callbacks do not mutate editor state unless deliberately injected by a test. All ranges use Unicode code-point half-open indices. Exact result fields: DocumentSnapshot(text, revision, dirty), SelectionRange/MatchRange(start,end), ReplaceResult(snapshot,count); no match is null.

| Command registry operation(s) | Precondition and consequence |
| --- | --- |
| snapshot; history-current | ProjectDocument over authoritative text, baseline, revision and zero. For history-current require bound history and matching expected revision (if history bound for optional edit); no mutation. |
| replace-optional; insert-optional; delete-optional; replace-required; delete-required; replace-range | Invoke ReplaceDocument, InsertDocument, DeleteDocument or EditDocument using current text, specified payload and current revision. Prepare edit plan; no mutation before successful native proposal and journal preparation. Required modes need bound history. |
| undo; redo | Require current history; invoke restore plan and corresponding native UndoHistory/RedoHistory using source/destination stacks, limit, current text, expected/current revisions. |
| discard | Evaluate actual New/Open dirty and Boolean discard via finite route policy; refuse unless files route. |
| path | Explicit absolute nonempty path, no NUL, not directory. Production normalizes through host; fixture uses absolute POSIX normalized paths with no parent traversal. |
| new; open; save; save-as | Run file new/open/write subplan. Save requires existing association and passes overwrite=true; Save As receives explicit overwrite flag. |
| range; nonempty-range | Valid span within captured text; nonempty mode refuses equal endpoints. Return range, not editable text. |
| select-all | SelectAll(snapshot.text) gives full range. |
| clipboard-write | SelectRange of captured text and range; authorized host write, receipt clipboard-write-returned after successful call. Does not mutate document. |
| clipboard-read | Authorized host returns exact plain-text string; receipt clipboard-read-returned after valid text returned by bound operation. |
| handoff | Check history current; ConfirmHandoff with proposed text, captured/current revision, tokens (text, string form of dirty). No mutation. |
| find | FindLiteral over captured text, query, start and Boolean flags represented as Index 0/1; equal endpoints -> null, otherwise range. |
| selected-match; require-match | Require nonempty valid selected span, FindLiteral within it from zero without wrap/backwards, then ConfirmSelectedMatch checks entire selected span; false refuses replacement. |
| replace-all | ReplaceLiteral on captured text/query/replacement/case; yields new text and count, not a commit. |
| first; second; replace-result | Extract tuple fields or construct result (snapshot,count). |

| State registry operation(s) | Precondition and consequence |
| --- | --- |
| snapshot; text; project | Project current snapshot; extract proposed text; project proposed text/revision with indicated baseline. No mutation. |
| record | Require identity/current journal and captured snapshot; RecordHistory with before/after, both stacks, limit, expected/start/after revisions. Returns stacks and expected revision. |
| reset | ResetHistory at proposed revision, even if text unchanged; no mutation. |
| commit (edit/clean) | Commit prepared text/revision/baseline and prepared journal (if bound). No additional calculation. |
| transfer | UndoHistory or RedoHistory with current snapshot, selected stacks and limit. Empty/mismatched history refuses. |
| commit (restore) | Commit prepared target and revision preserving baseline; commit proposed remaining/moved stacks and expected revision in direction order. |

| File registry operation(s) | Precondition and consequence |
| --- | --- |
| snapshot; association; context | Capture snapshot; (path or empty, digest or empty); append string form of captured dirty to association tokens. |
| read; decode; digest | Read actual regular-file bytes, receipt file-read-returned after host read; decode strict UTF-8 (may refuse after read); SHA-256 lowercase hex of bytes. |
| confirm-open | Current journal; ConfirmHandoff with text, captured/current revisions, captured/current association+dirty. |
| load-clean | ReplaceDocument then clean state plan; baseline equals loaded text, journal reset. |
| associate; associate-pair | Set path/digest to indicated prepared values (both null for New), return accepted snapshot. |
| encode | Strict UTF-8 encoding of captured text, no mutation. |
| authorize-write | Observe target kind, overwrite and association; evaluate FileWritePolicy. `digest` requires actual existing bytes hash equal prior accepted hash; `allow` is eligibility only. Require existing parent. Other outcomes refuse. |
| replace | Authorized host writes captured bytes to target, returns path. Receipt file-replace-returned after successful return; production uses sibling temp, flush/fsync, replace, cleanup. |
| readback; confirm-write | Observe target bytes again, compare digest and captured/current association using ConfirmWrite; return path/digest pair. Production reads at most intended length+1 and refuses substituted links at readback check. |
| acknowledge | ConfirmDocument over current text and captured/current revisions; set baseline only on agreement and return snapshot. |

## Real host and Face still outside reconstruction

The virtual host is an in-memory map of regular files and known directories and a text clipboard. It models successful returns and explicit missing/malformed data, not symlinks, permissions, pipes, descriptor races, fsync/durability, platform path aliases, partial I/O, external clipboard contention or arbitrary concurrency. Production retains regular-file descriptor checking, path validation, temporary replacement and actual opt-in. Known host-return receipts are observations, not authenticated proof, and failed operations may leave unknown effects. Desktop/browser widgets, keyboard/selection coordinate conversion, dialog confirmations, clipboard toolkit behavior, result presentation and exit decisions remain host-specific. `EditorFace.json` and `EditorEvents.anchor` declare some wiring but are not a complete generic renderer. Fixture omits absent/different owner objects and direct trusted internal APIs. Error wording is not a differential criterion. The same compiler and pure Elements are used on both sides; agreement is not independent proof of those Elements. Full source-free application reconstruction and independent external LLM execution remain release gates; do not relabel this test as either.

## Real host substitution / 3.29 qualification extension

The reconstruction can now bind either VirtualHost or RealHost without changing application policy or the native declarations. This extension supersedes the virtual-only host limitation above for the exercised real operations. The fully bound serialized lifetime limitation remains. Host interface: `path(name)` validates and normalizes an explicitly supplied absolute non-directory path; `kind(path)` observes link/regular/other/missing, with link precedence; `parent_exists(path)` observes directory availability; `read(path)` returns actual regular-file bytes; `write(path,data)` returns the path after sibling-temp write, flush/fsync and replacement; `readback(path,size)` checks regular non-link target and returns at most size+1 bytes; `copy(text)` and `paste()` call explicitly bound text clipboard capabilities. Read checks regular-file status before and on the opened descriptor, using nonblocking open where supported. OS errors become typed refusals. Open may follow a link to a regular file; the write policy rejects link targets. Neither eligibility nor the host interface supplies authority; callers must enforce the declared plans and grants. Receipt scope remains known host returns only. No race-free authorization, rollback or durability guarantee. Actual file and Tk clipboard comparisons are exercised on Linux/Xvfb; no GUI reconstruction or cross-platform claim.

See ProductionAdapterInventory.md for the source-to-obligation inventory. The independent public model trial is unchanged: this extension concerns real host substitution, not a change in its virtual semantics. The Face and owner admission remain open.
