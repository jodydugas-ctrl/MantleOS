# MantleOS 3.15 · Native Face event routing

## Existing relationship, new composition

`examples/EditorEvents.anchor` is a total, single-state Anchor 2.0 contract over 20 normalized event tokens (including explicit unsupported), mapping to six editing commands or rejection. No changes to the native parser, compiler, Heart, Genesis, or any Element implementation. `z` and Undo converge on `undo`; `shift-z`, `y` and Redo converge on `redo`. Clipboard aliases and selection converge similarly. The application-specific vocabulary is a refinement of N-EDITOR-SURFACE, not a tenth design Anchor. In the Notepad companion, the already bundled compiler's pure parser interprets this contract; the native standalone compiler also independently compiles the contract to a standalone finite policy. No claim of new Heart admission for the event policy.

The Tk host normalizes known toolkit events and dispatches only through its fixed six-handler allowlist. The browser routes six editing buttons and its existing Undo/Redo shortcuts via `/api/event`; `/api/command` remains the independent canonical-command interface. Both ultimately invoke the existing guard, preserving payload, state, and host-effect checks. Invalid event tokens normalize to reject. Unknown event classification does not authorize an effect. File and search dialogs, draft capture, native browser clipboard handling, and rendering remain host-specific. No new model call, compatibility layer, state owner, permission, design Anchor or Gate.

## Evidence from this run

- 2/2 new finite event tests pass: independent expectations for all 20 tokens, plus independently compiled policy evaluated on all 20. The finite contract has one state and seven outputs. Compiled artifact is a test output, not a new checked-in runtime subsystem.
- Notepad cumulative suite 289/289, zero skipped. New tests cover the complete event domain, wrong-type and unsupported tokens, HTTP event aliases, invalid selections/payloads, unchanged state after refusal, real Tk menu invocation and virtual clipboard event. Inherited suite initially flagged a callback-name assertion; the named callback was restored without changing that test. The independent interpreter and sealed public/private benchmark remain byte-identical.
- Real browser smoke using the inherited Playwright loopback transport adapter passed editing, replace-all, button Undo/Redo, Ctrl+Z/Ctrl+Shift+Z, packet generation, virtual Save As, download request, and rejected Open negative control. Browser file/clipboard effects are virtual; OS clipboard keyboard behavior is not redefined by this experiment.
- Existing 20/20 binding, 6/6 sequence, 45/45 Genesis, 14/14 geometry and 7/7 reference verification tests pass. Both extracted standalone LLM Python suites pass; the second now checks the 20 native event outputs. Embedded Genesis synchronization passes.
- Fresh Heart admission and 72/72 original command-policy trace steps pass; corrupted output detected at tick 1. Two MIND-offline evaluations with zero tokens. These certify only that original finite policy, not the new event contract or entire application.
- Historical Hermes acceptance T17 still fails at the Heart checksum. Full acceptance/runtime-protocol suites not rerun. No full qualification, independent LLM score, formal KPP Satisfaction, Baker acceptance, generic transaction/effect contract or full native Face claimed.

## Code economy

Reusable implementation +0 bytes. Native event contract +874 bytes; portable copy and companion copy identical. Notepad Tk surface −635 bytes, HTTP adapter +321, JS +117, shared pure event adapter +390: net executable application source +193 bytes, excluding the native contract (+1067 bytes including it). The application-specific map consolidates aliases across the two hosts. It does not eliminate toolkit-specific normalization or payload collection. Added tests, evidence, documentation and packaging changes are counted separately. No new dependencies.

Next: investigate declarative binding of typed command payloads to owner-state transitions and effect prerequisites, beginning with a pure operation and preserving the independent oracle. First test whether existing relationships suffice; stop before any needless new grammar. No GitHub changes.
