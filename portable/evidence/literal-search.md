# MantleOS 3.20 · Native literal search and replacement

## Scope and change

Find and Replace All now delegate to native `find/1` and `replace/1`. Find returns two Index values (a half-open match, `(0,0)` for absence); Replace All returns Text and Index count, including unchanged replacements. The compiler accepts typed multiple-result `let first,last ...` declarations and supports downstream composition. Selected-match verification uses native span and find; its full-span acceptance remains in the search owner. Search semantics preserve non-overlapping literal matches, forward/backward direction, wrap, escaped literal replacement, Python Unicode simple case matching and code-point offsets. No regex syntax exposed to callers; no Unicode normalization or cross-version Unicode-table guarantee. Find iterates matches without collecting a full match list. No new port type or permission. The guard, history and document owners retain authority and commitment.

Two new Elements express independent reusable computations (also exercised on log redaction). No new design Anchor or Gate, runtime subsystem, dependency or compatibility alias. Seven Elements, twelve pure bindings and two finite contracts; the existing nine design Anchors and 19 Gate conditions remain unchanged.

## Executed evidence

- 34/34 compiler tests, including 6,192 independent Find comparisons and 1,488 replacement comparisons against a position-by-position oracle, plus Unicode, literal metacharacter/replacement, output arity, invalid-port and composed revision tests.
- 302/302 Notepad tests, zero skips (299 inherited and three new), on the working tree. Actual guarded Find, selected-match, replacement count, no-op, Undo/Redo and rejected-payload cases exercised. Static blueprint check passed. Final archive members checked byte-for-byte against working source; see archive section for packaging evidence.
- Sequence 6/6; Genesis 45/45; geometry 14/14; verification 7/7; Face events 2/2. Genesis synchronization check passed. Fresh Heart admission and live falsifier verified, 72/72 original finite trace steps, corrupted trace rejected at tick 1, two offline evaluations with zero cognitive tokens. Pure 2.1 bindings are not Heart-certified Organs.
- Both extracted standalone LLM suites passed. Portable compiler, standalone LLM compiler and companion generated twelve-binding module byte-identical. Browser independent virtual interpreter and frozen benchmark unchanged; dedicated browser smoke not rerun.
- Historical T17 Hermes report mismatch reproduced (old report Heart hash 300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07 vs actual b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01). Evidence and assertion preserved. Full acceptance/runtime-protocol suites not rerun, external-model score and formal KPP Satisfaction/Baker acceptance not obtained. No upstream changes.

## Byte accounting

Sequence Element source +1,251 bytes; binding compiler +649 bytes; reusable implementation +1,900 bytes. Heart, TheCompiler and Genesis unchanged. Notepad handwritten search source -602 bytes; generated module +2,016 bytes (5,591 → 7,607). Counting companion copies of the reusable implementation, companion executable source +3,314 bytes; combined two archives +5,214 executable source bytes, excluding tests, documentation and packaging. This is a capability gain, not a net reduction or proof of global minimality.

## Remaining closure

1. Bounded history stack policy (record, transfer, reset and no-op semantics); try existing Elements first. Preserve history/text/revision consistency and reject stale history.
2. Explicit command ownership, effect observations, commitment and result envelopes; preserve real external effects even when a later internal commit is refused. Complete selected-match acceptance and all remaining command/payload declarations. Host calls remain host adapters.
3. Generate the complete declared application from native sources and shared primitives, without importing app-specific Python behavior; verify desktop and browser scope against original and negative controls.
4. Independently execute the logical contracts, run full release qualification, refresh Hermes via a real provisioned host run and obtain formal KPP/Baker acceptance. Stop when scope and evidence are satisfied. See completion ledger for per-command gaps. Version numbers are suggestions, not mandatory steps.
