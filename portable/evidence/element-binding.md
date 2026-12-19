# MantleOS 3.9 · Native Element binding evidence

2026-12-16. Experimental base: `MantleOS_Portable_3.8_experimental.zip`, SHA-256 `d3fad35bd426e66b92c309baf9bc493ccc64c0e731eeba911a04bb28e5548e07`. Purpose: make an existing pure relation natively expressible and composable without increasing Heart's responsibilities. This release adds a narrowly scoped Anchor Code 2.1 **binding profile**, not a replacement for the finite 2.0 profile or a universal rich-state interpreter. The profile is proposed and exercised in this experimental build; it carries no independent admission or effect authority.

## Contract and execution

Blueprint §6 defines the typed, acyclic binding grammar and `splice/1` domain. `examples/ReplaceRange.anchor` binds text and two indices to a replacement; `examples/ReviseQueue.anchor` binds two dependent operations over ordered string tokens. Declarations use earlier values only; all values contribute to one output. `elements/binding.py` resolves types and names before emitting straight-line standalone Python. The only allowed Element is the existing splice relation; no user-supplied expressions, imports, loops or execution dispatch. The generated Micro Code embeds the exact function source and SHA-256 of the Anchor source text and Element function text. These are integrity identifiers, not proofs. The compiler writes only a new destination file. It never runs the result. Generated `apply` is a pure value function; the caller owns limits, authorization, state commits and external effects. `compile-element` does not issue an Engram or a native finite-equivalence/admission certificate. The existing Heart admission path does not support 2.1.

Notepad 3.9 routes the existing N-DOCUMENT range edit through regenerated Micro Code (`elements/range_edit.py`) compiled from the identical `ReplaceRange.anchor`. The existing guard, revision/baseline commit, history, file, clipboard and UI logic remain in their previous owners. The independently authored virtual-host reference interpreter and frozen blind benchmark are unchanged. The queue fixture demonstrates a reusable dependent composition, not a complete second application. The nine design Anchors and 19 Gate conditions are unchanged; the two new source fixtures do not add design responsibilities or Gates.

## Verification and falsifiers

- Existing Sequence Element: 6/6 methods, including 4,914 small cases and 2,000 seeded transitions. No source changes to that Element.
- New binding compiler: 6/6 methods; 2,457 exhaustive small text edits and 1,053 two-stage token-queue compositions agree with an independent position-enumerating reference. Includes Unicode, type and range errors, invalid declarations, forward/unknown references, dead bindings, duplicate names, bad identifiers, unknown Element, finite-profile rejection, real compiler CLI, isolated standalone output and refusal to overwrite a generated target.
- Genesis sync: Heart and TheCompiler embed the unchanged canonical core. Genesis 45/45, verification 7/7, tensor geometry 14/14 passed.
- Notepad: 273/273 tests, zero skips, with 271 inherited tests and two new checks (generated-code currency and document-owner commit/no-op/refusal/baseline). Build-time WhiteHole structural check passed. Live disposable Heart NEST admits the finite policy, evaluates permitted and rejected routes with MIND offline, validates all 72 actual compiled policy trace steps and detects a deliberately incorrect tick 1. The rich binding itself executes locally as standalone Micro Code; no rich-state Heart trace claim.
- The regenerated standalone LLM artifact contains two Python blocks; both ran successfully in isolation. Its extracted compiler emitted byte-identical Python for both binding examples, compared to the portable compiler. Portable compiler also worked with `python -I`. The standalone Block 2 runs a binding smoke assertion. The final Markdown regeneration left both tested Python blocks byte-identical.
- Acceptance: 37/38 passed; T17 fails at the previously known stale Hermes Heart checksum (`300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07` vs current `b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01`). Historical Hermes and acceptance receipts are unchanged. No provisioned live Hermes rerun. The wider 17-test runtime/protocol run was stopped after four completed passing tests; the fifth was in progress. No full runtime/protocol qualification or independent frontier model score, KPP Satisfaction or Baker acceptance is claimed.

These are bounded and regression results, not a proof of Python semantics or general resource availability. The binding proof argument is compositional: each accepted `let` denotes the declared splice relation over earlier typed values, so the output follows by induction over declarations if each call is defined. A failing intermediate returns no output. This does not establish any external effect or whole application equivalence.

## Economy and stopping point

The only MantleOS implementation changes are `elements/binding.py` (2,521 ASCII bytes) and a 582-byte CLI addition in TheCompiler: 3,103 new source bytes, no new dependencies. No Heart, Genesis, original splice, finite grammar, protocol or constitutional law changes. Of the 61 base archive files, 55 remain byte-identical; six modified files include the compiler, documentation and packaging/generation scripts. Five new files include the compiler module, two example sources, test and evidence. Notepad's document module grows by 19 bytes; the generated Micro Code is 881 bytes (including provenance and the embedded splice function). This step does **not** reduce aggregate source size; its return is natively declared reusable data composition, portable compilation, and a working second domain without a second interpreter. No claim of mathematically minimal code. The new binding profile is intentionally bounded rather than a generalized VM or scripting engine. Stop here before admitting more Elements or defining state/effect semantics; demand a new witnessed need. No compatibility translation or duplicate runtime has been added.

## Reproduce

From the extracted release root:

    python -I runtime/TheCompiler.py compile-element --anchor examples/ReplaceRange.anchor --out-code ReplaceRange.py
    python -c "from ReplaceRange import apply; assert apply('abc',1,2,'X')=='aXc'"
    python -I runtime/TheCompiler.py compile-element --anchor examples/ReviseQueue.anchor --out-code ReviseQueue.py
    python -c "from ReviseQueue import apply; assert apply(('a','b'),1,2,('x','y'),0,1,())==('x','y')"
    python -m unittest discover -s tests -p test_element_binding.py -v
    python -m unittest discover -s tests -p test_sequence_element.py
    python scripts/sync_genesis_core.py --check
    python -m unittest discover -s tests -p test_genesis_foundation.py
    python -m unittest discover -s tests -p test_rh_verification.py
    python -m unittest discover -s tests -p test_tensor_geometry.py
    python -m unittest discover -s tests -p test_acceptance_38.py

Targets must not already exist. In the Notepad companion run `python notepad_blueprint_gate.py --verify` and `python mantleos37/reproduce_heart.py`. Tk tests need a display (Xvfb on Linux). The current release remains experimental.
