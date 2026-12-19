# MantleOS 3.18 · Native owner/effect handoff

## Change

`examples/ConfirmHandoff.anchor` composes two `match/1` applications: the proposal is returned iff valid expected/observed revisions and captured/current token contexts agree. This is a pure relation, not a host callback, effect receipt, state owner, permission or transaction. Text and Tokens use the same existing Element. The new binding is compiled into the existing standalone Notepad bundle; no generated wrapper or additional Element body is needed.

The companion Notepad now captures its document revision, dirty status and file association (path and expected digest) before reading Open's target; after read/decode, it verifies history freshness and the captured/current context before clean-load commitment. Two injected reentrant host-read cases failed on unchanged 3.17: an intervening edit was overwritten, and a same-revision Save As association was overwritten. Both now refuse the outer Open while preserving the intervening state. The clipboard guard uses the same handoff to check the prior text/revision/dirty snapshot after its existing host callback and history check; a third regression confirms a completed clipboard write is not undone when the subsequent Cut is refused. No new clipboard-read permission, host effects or state owner.

These observations do not prove continuous identity or arbitrary concurrency/ABA safety. The Open checks protect the captured values, not a complete history-epoch or lifetime token; actual host I/O, permissions, synchronization and owner commit stay outside the pure binding. This is not a full native application or an atomic transaction engine. The independent virtual interpreter and frozen challenge/key are unchanged and do not model these injected host interleavings.

## Verified in this run

- 27/27 binding tests, including 324 independently enumerated text/token proposal/revision/context cases plus invalid Boolean, negative revision and token type rejection. Eight-binding standalone bundle byte-identical across portable, extracted LLM and companion compiler implementations.
- Notepad 296/296 with zero skips; all 27 draft obligations and 181 pinned test IDs pass the static build WhiteHole. Three new tests (two baseline failures corrected, one clipboard-effect preservation regression). Browser smoke and stale Open UI negative control pass using the independent virtual backend.
- Sequence 6/6; Genesis 45/45; tensor geometry 14/14; reference verification 7/7; Face events 2/2. Genesis core synchronization passes. Fresh Heart admission with live falsifier, original finite trace 72/72, intentional drift detected at tick 1, two MIND-offline finite evaluations with zero cognitive tokens. The native rich-data handoff has no Heart admission or finite-state certificate.
- Both extracted standalone LLM verification suites pass. The isolated historical Hermes T17 checksum test still fails: the preserved report's Heart digest differs from the actual Heart digest. Neither the evidence nor the acceptance check was rewritten. Full acceptance/runtime-protocol suites not rerun; no full release qualification, formal KPP Satisfaction, Baker acceptance, independent LLM score or universal native application claim.

## Economy

Zero implementation bytes added to Heart, TheCompiler, Genesis, Element library or binding compiler. One 236-byte pure native example within existing responsibilities (eight total pure bindings; nine design Anchors, 19 Gate conditions, three Elements unchanged). Companion handwritten execution source +1,026 bytes (+594 file-session, +432 guard), generated code +392 bytes (4,087 → 4,479 bytes); total +1,418 executable bytes, excluding tests, docs, packaging and evidence. This is a scope/behavior gain, not a net byte reduction. No dependency, compatibility layer or new runtime subsystem. Original releases and repositories untouched.

Next: close remaining pure history/search/selection behavior and then owner/effect/Face expression using the smallest verified existing relationships. Prefer a coverage-driven end state over one new subsystem per release. A working editor and a complete native specification are separate deliverables.
