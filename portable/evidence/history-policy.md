# MantleOS 3.21 · Native bounded reversible journals

## Scope

Bounded reversible history computation now uses four native pure bindings: RecordHistory, UndoHistory, RedoHistory and ResetHistory. Two reusable Elements record/1 and transfer/1 accept a new immutable Pairs port type (ordered tuple of exact two-Text tuples). Recording a no-op preserves both stacks; a changed value appends the pair, retains the newest limit entries and clears redo. Transfer moves the last pair to the destination and returns its before/after values. Both validate types, capacity and source availability as applicable. The bindings reuse existing match/1 and revision/1 for observation agreement and revision calculation; reset uses typed zero. A workflow-status journal independently exercises the same contracts. Pairs are not accepted by existing Text/Tokens operators. No compatibility aliases or new design Anchors/Gates. Nine Elements, sixteen pure bindings and two finite contracts.

The existing owners still validate identity/current snapshots, convert their ordered pair lists to immutable tuples for pure computation, and commit proposals. Undo/Redo calculates all proposed values before calling the document owner. Recording still happens after a document edit, as in the inherited owner sequence; a record refusal is not a general rollback. A valid journal is derived from prior accepted operations; full-chain corruption detection, atomic cross-owner transactions, concurrent mutation, persistence and reversal of real external effects are not guaranteed. The browser reference interpreter and frozen benchmark remain independent and unchanged.

## Executed evidence

- 37/37 binding tests (34 inherited + three new), including 7,500 independently calculated state/stack/revision comparisons over 1,875 four-step journeys and capacities 1–3, including empty-stack refusals. Tests cover stale revisions, mismatched recorded values, malformed pairs, invalid capacity, wrong types, reset and workflow status reuse.
- 304/304 Notepad tests, zero skips, on the working tree (302 inherited + two new). The new integration tests exercise actual guard/owner paths, record/transfer/reset entrypoints, bounded eviction, no-op preservation of redo, divergent edit clearing redo, and a forced native Undo refusal preserving the document/history. Static blueprint gate passed.
- Sequence 6/6, Genesis 45/45, geometry 14/14, verification 7/7, Face events 2/2. Embedded Genesis synchronization check passed. Fresh Heart admission and host falsifier verified, original 72/72 trace steps valid, deliberate drift detected at tick 1, two offline evaluations with zero tokens. The 2.1 journal bindings are not Heart-certified Organs.
- Both standalone LLM suites passed; portable compiler, extracted standalone compiler and companion sixteen-binding module byte-identical (SHA256 da419634a5f0539de89803675220c4dda8b57dec029e15946a16066c995ed2c4).
- T17 historical Hermes checksum mismatch reproduced: old report hash 300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07 vs current Heart b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01. No assertion or report modified. Full acceptance/runtime-protocol suites and dedicated browser smoke not rerun. No external-model score or formal KPP Satisfaction/Baker acceptance. No upstream changes.

## Byte accounting

Element source +1,148 bytes, binding compiler +731 bytes: reusable implementation +1,879 bytes. Heart, TheCompiler, Genesis unchanged. Handwritten Notepad history -60 bytes, generated module +3,047 bytes (7,607 → 10,654). Including companion copies of the reusable implementation, companion executable source +4,866 bytes; combined archives +6,745 executable source bytes excluding test/document/packaging sources. Capability gain, not net code reduction or proof of minimality.

## Remaining closure

1. Complete command declarations: exact payloads, owner identity, selected-match acceptance, host authorization and observations, all outcome envelopes, commitment of document/history and file-session proposals. Explicitly preserve real observed effects on later refusal. Do not pretend general rollback or concurrency guarantees.
2. Generate the full declared application from authoritative native sources and shared primitives, using generic host adapters only. Reconstruct and compare desktop/browser behavior, with negative cases.
3. Independent logical execution and full release qualification, real provisioned Hermes rerun, formal KPP Satisfaction and Baker acceptance. Stop at agreed scope and verified evidence. See COMPLETION.md for command inventory; proposed version numbers are not mandatory.
