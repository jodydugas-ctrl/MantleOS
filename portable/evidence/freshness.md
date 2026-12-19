# MantleOS 3.11 · Native revision freshness

Experimental continuation of 3.10. One pure Element, `fresh/1`, returns an immutable Text or Tokens value if the expected and observed nonnegative exact integer revisions match; otherwise refuses. It has no authority, mutable state, host receipt, or atomicity claim. Both revisions must come from the same owner/lifetime. Missing observations cannot be guessed. `ConfirmDocument.anchor` binds the Element; `CommitQueue.anchor` composes it with splice/1 and revision/1. No new grammar construct, port type, Anchor type, design Anchor, Gate, Heart command, dependency or compatibility layer. The Element is not admitted to Heart and has no finite-state equivalence certificate.

## Witnessed defect and correction

In 3.10, replace a file using Save As, then inject an authorized edit immediately after `os.replace` returns (a controlled host interleaving). The write completes, `mark_saved` refuses the stale captured revision, but `_path` and `_expected_hash` have already changed and raw ValueError escapes the command boundary. In 3.11, N-DOCUMENT acknowledges a write via the compiled freshness binding; N-FILE-SESSION updates path/digest only after that acknowledgement. If stale, a typed rejection reports `file written; document changed during save`. The prior association and clean baseline remain, the newer edit and its history remain, and actual disk bytes written are not concealed or rolled back. A stale write to the same path leaves the original expected digest; if bytes changed, the next Save refuses the disk conflict and requires Save As to another path. The user must reconcile the external effect. This is conservative under the existing serialized owner contract; no locks, general reentrant-session protection or durable multi-owner transaction guarantee. File and clipboard authority, host verification and resource bounds remain separate. The frozen virtual-host model challenge does not simulate this post-write interleaving.

## Verification

- 3.10 baseline: 11/11 binding tests, 274/274 Notepad tests; stale Save As defect independently reproduced before patch.
- 3.11 binding tests: 14/14 (11 inherited, 3 new). 2,331 accepted queue transitions and 4,662 stale refusals against a separate positional oracle, plus equal/unequal text revisions, invalid types, negatives, Unicode, large revisions, ABA value return, static signature and standalone compilation tests. All previous binding/state tests retained.
- Sequence Element 6/6, Genesis 45/45, verification 7/7, geometry 14/14; embedded core sync check passes. Heart, TheCompiler and Genesis unchanged.
- Notepad 277/277 (274 inherited, 3 new), zero skips; build WhiteHole structural check passed. New tests cover native baseline acknowledgement, stale Save As to a different path, stale Save at current path, preservation of history and truthful external-effect reporting.
- Fresh disposable Heart: admitted finite Notepad route with host falsifier, 72/72 trace validation, deliberate drift detected at tick 1, MIND offline and zero tokens. Finite policy scope only.
- Blueprint offline appendix run with its required sibling Blueprint document passes. Standalone LLM artifact Block 2 passes; compiled freshness output matches portable output byte for byte.
- T17 Hermes check rerun and fails at the known historical Heart checksum mismatch: recorded `300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07`, current `b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01`. 3.10 acceptance result 37/38 is historical; full acceptance and runtime/protocol suites not rerun for 3.11. Historical receipts unchanged. No independent model score, formal KPP Satisfaction or Baker acceptance.

## Economy

437 added bytes in sequence.py and 122 in binding.py (559 reusable implementation bytes). Notepad changes add 104 owner bytes and 163 file-session bytes (267 application bytes); generated freshness module 796 bytes. Total added implementation cost is not a net reduction. The gain is a reusable native freshness prerequisite plus a demonstrated state-consistency correction. Existing elements, binding syntax and generated EditDocument code are unchanged. No new state owner or runtime subsystem. Test and documentation bytes excluded from code-economy figures.

## Reproduce

    python -I runtime/TheCompiler.py compile-element --anchor examples/ConfirmDocument.anchor --out-code ConfirmDocument.py
    python -c "from ConfirmDocument import apply; assert apply('saved',4,4)=='saved'"
    python -m unittest discover -s tests -p test_element_binding.py
    python scripts/sync_genesis_core.py --check

In the companion: `python notepad_blueprint_gate.py --verify` and `python mantleos37/reproduce_heart.py`. The profile computes a freshness prerequisite, not a native persistent-state transaction or effect protocol. Next investigate how to represent separately observed host outcomes and acceptance without treating arbitrary supplied flags as proof.
