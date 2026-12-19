# MantleOS 3.12 · Native observation agreement

Experimental continuation of 3.11 (2026-12-16). `match/1` replaces `fresh/1`: for a valid Text or Tokens proposal S and same-typed expected and observed values e,o, return S iff e=o. Observations may be Text, Tokens or nonnegative exact integer Index. Strict types and valid token contents are required; disagreement or invalid values refuse. Revision freshness is the Index case. No old opcode alias. Three reusable Elements remain; no new type, grammar, Anchor, Gate, runtime or dependency. Native pure bindings do not gain Heart admission, authority, a finite certificate or persistent state. `ConfirmDocument.anchor` and `CommitQueue.anchor` are migrated; `ConfirmWrite.anchor` demonstrates the same relationship with content digests. Caller supplies independently observed evidence from the same target/context and the required host success. A matching value is not proof of a particular effect, authenticated receipt, lock, atomic commit or durability.

## Witnessed defect and correction

Four new tests against the original 3.11 runtime independently reproduced a false save acknowledgement after a genuine `os.replace` returned but the target was then overwritten, removed, or replaced by a symlink (including same-path external change). All four failed on the original implementation because it accepted the save. The controlled interleavings do not require a real concurrent process. In 3.12 N-FILE-SESSION checks for a regular nonsymlink target, reads at most intended byte length plus one, computes a fresh SHA-256 digest and compares it with the intended digest through the native binding. Only on agreement does N-DOCUMENT acknowledge the captured revision. Baseline, association and history remain unacknowledged after a mismatch, missing observation or stale revision. Distinguish the host-reported write success from the later observation; never assert rollback. Actual readback is a point-in-time observation (digest equality, subject to cryptographic assumptions), not causal proof of write occurrence or durability. Checks are not atomic against hostile path changes, nor is this a general multi-owner or crash-safe transaction protocol. Readback adds bounded I/O to the authorized save target. The existing clipboard adapter and snapshot checks remain unchanged; no new clipboard reads are authorized. The frozen virtual-host interpreter, model-only challenge and sealed key are unchanged; their scope excludes the injected post-write failures.

## Verification

- Native binding suite 16/16, including the 14 inherited tests migrated to the new opcode; 1,922 independent Text/Tokens observation pairs (62 matches and 1,860 refusals); previous revision and splice cases retained. Invalid, unknown, mixed and negative observations refuse. Old opcode refusal tested.
- Sequence Element 6/6, Genesis 45/45, reference verification 7/7, tensor geometry 14/14; embedded core sync check passed. Heart, TheCompiler and Genesis byte-identical to 3.11.
- Notepad cumulative build WhiteHole and regression 282/282, zero skips (277 inherited, five new). Four original-defect cases reproduced on unmodified 3.11 before correcting them; new test verifies generated write binding. No additional Anchor or Gate. Existing revision and history behavior retained.
- Fresh disposable Heart: admitted finite Notepad route with host probe; 72/72 trace steps valid; deliberate wrong output rejected at tick 1; MIND offline, zero tokens for both route evaluations. Finite policy only.
- Both standalone LLM artifact Python suites passed; `ConfirmDocument` and `ConfirmWrite` compile byte-identically through the standalone, portable and companion binding compilers.
- T17 historical Hermes report check rerun and failed at the known Heart checksum mismatch (recorded `300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07`, actual `b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01`). No historical receipt changed. The full acceptance and runtime/protocol suites were not rerun. No independent LLM benchmark score, formal KPP Satisfaction, Baker acceptance or full release qualification claimed.

## Economy and reproduction

Net 103 bytes in sequence.py + 10 in binding.py = 113 additional reusable implementation bytes. N-FILE-SESSION adds 606 bytes; generated bindings add 975 bytes in the companion. This is not a total-code reduction: a small generalization and bounded host observation eliminate a false acknowledgement while preserving the Element inventory. Source byte deltas exclude tests, docs and packaging. No compatibility layer.

    python -I runtime/TheCompiler.py compile-element --anchor examples/ConfirmWrite.anchor --out-code ConfirmWrite.py
    python -c "from ConfirmWrite import apply; assert apply('digest','digest')=='digest'"
    python -m unittest discover -s tests -p test_element_binding.py
    python scripts/sync_genesis_core.py --check

In Notepad: `python notepad_blueprint_gate.py --verify`, `python mantleos37/reproduce_heart.py`. Next investigate declarative commit coordination without inventing effects or duplicate state owners. The original portable and Notepad releases and upstream repositories remain untouched.
