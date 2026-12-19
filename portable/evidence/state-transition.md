# MantleOS 3.10 · Native state-transition values

2026-12-16. Experimental base: `MantleOS_Portable_3.9_experimental.zip`, SHA-256 `7602483872843d3df4952a6126e75ed9bc85db4a15ca5759f9cfe3a277f0b202`. Scope: extend the pure 2.1 binding profile with one sequence-revision relationship and ordered multiple outputs. No change to finite Anchor 2.0, Heart, Genesis, admission or authority.

## Contract

`revision/1` over matching valid Text or Tokens and a nonnegative exact integer r returns r + (before != after). It checks its own input domain, including string-token types. Equal values leave the revision unchanged; changed values advance it exactly once, even when returning to an older value. `output NAME...` returns distinct computed values in declared order (one value or a tuple). All bindings must contribute to outputs; earlier-only references preserve acyclic computation. A refusal produces no value. Generated code embeds only used Element implementations and their combined fingerprint. No mutable state, host effects or authorization are introduced. The owner supplies observed state and commits the result under existing guards. Resource bounds, concurrency, stale-state detection, persistence and transaction boundaries are still the caller's responsibilities. See Blueprint §6.

`examples/EditDocument.anchor` composes `splice/1` and `revision/1` and yields the next text and revision. `examples/EditQueue.anchor` reuses the same relationships for ordered string tokens. The Notepad reference owner delegates every range, full replacement and clean-load content update to the generated `elements/range_edit.py`. Undo/redo continue to use the document owner; baseline, history, guard and effect code remain independent. This is a pure next-state computation, not a persistent-state or cross-owner transaction language. Notepad remains at project Fidelity 9, with nine design Anchors and 19 Gate conditions. The frozen blind trials and private key are unchanged; the independent virtual-host interpreter remains separate.

## Results

- Binding compiler 11/11 (six inherited plus five new methods): 7,371 small text-state and 777 token-queue state transitions agree with an independent positional oracle, including revision zero, large revisions, no-ops and subsequent changes. Static checks reject wrong types, unknown or forward references, duplicate/unknown outputs, dead bindings and invalid Element signatures. Runtime checks refuse invalid revisions, wrong types, and invalid ranges. Existing 2,457 text transformations and 1,053 two-stage queue compositions remain covered. Sequence Element 6/6 passed.
- Genesis 45/45, verification 7/7, tensor geometry 14/14 passed; embedded Genesis sync check passes. Heart and TheCompiler source are byte-identical to 3.9.
- Notepad 274/274, 0 skips, build WhiteHole structural check passed. Fresh disposable Heart NEST: 72/72 finite trace steps valid, deliberate corruption at tick 1 detected, two LOCAL policy evaluations with MIND offline and zero cognitive tokens. These verify the finite boundary, not the rich binding in Heart.
- Both standalone LLM artifact suites pass; generated document transition from extracted Block 2 is byte-identical to the portable compiler's output. No model call required for compiled execution. No independent LLM interpretation score claimed.
- Acceptance suite 37/38. T17 retains the known historical Hermes mismatch (`300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07` versus current `b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01`). No live Hermes refresh and no full runtime/protocol suite run in this step. Historical receipts are unchanged. Full release qualification, formal KPP Satisfaction and Baker acceptance remain unestablished.

## Economy

399 additional ASCII source bytes in `elements/sequence.py`; 496 in `elements/binding.py`, 895 total. The original splice function is unchanged. No additional compiler entry point, runtime subsystem, dependency, state owner, design Anchor or Gate. Notepad document source shrinks by 202 bytes; generated code grows by 460 bytes. This is an expressive-power gain, not a net reduction in aggregate code. Tests and docs are excluded from implementation-byte figures. The declared finite profile and existing single-output bindings retain their natural meanings; no compatibility shim. Stop before adding persistence or effects until a separate witnessed need justifies them.

## Reproduce

    python -I runtime/TheCompiler.py compile-element --anchor examples/EditDocument.anchor --out-code EditDocument.py
    python -c "from EditDocument import apply; assert apply('abc',1,2,'X',4)==('aXc',5)"
    python -m unittest discover -s tests -p test_element_binding.py -v
    python -m unittest discover -s tests -p test_sequence_element.py
    python scripts/sync_genesis_core.py --check
    python -m unittest discover -s tests -p test_genesis_foundation.py
    python -m unittest discover -s tests -p test_rh_verification.py
    python -m unittest discover -s tests -p test_tensor_geometry.py
    python -m unittest discover -s tests -p test_acceptance_38.py

Output files must be new. In the Notepad companion: `python notepad_blueprint_gate.py --verify` and `python mantleos37/reproduce_heart.py`. Tk tests need a display or Xvfb. These are bounded checks, not general proof of Python semantics.
