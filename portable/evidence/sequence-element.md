# MantleOS 3.8 · Sequence Element evidence

2026-12-16. Base: corrected portable 3.7 (`ea28cfcb6f245821a6de19d4a6da8d6b02794500efcf1638451902da1a852331`). This experimental release promotes `splice/1` as a reusable pure data Element, not an additional Genesis law, Gate, Anchor opcode, or automatically admitted Organ. Blueprint §6 is its domain contract. The function composes existing sequence operations without new runtime machinery.

## Evidence and scope

The independent enumerating oracle traverses surviving positions and inserts the replacement at the declared boundary. The bounded suite exercises 2,457 legal cases each for text and token tuples (alphabet size 2; source lengths 0–4; replacement lengths 0–2), 2,000 seeded randomized larger transitions, and explicit negative, Unicode, inverse, length, untouched-prefix/suffix, identity, large-text and caller-resource tests. All six test methods passed. The general relationship follows from decomposing a valid sequence into prefix, removed range and suffix; concatenating the replacement between the unchanged segments yields the length law and replacing that inserted segment with the removed range yields the original. This is a mathematical argument over the declared sequence domain, not an exhaustive proof of Python or resource availability.

Composition: the Notepad 3.8 companion centralizes Insert, Delete, Replace One and Paste at N-DOCUMENT. Its WhiteHole still validates and authorizes; state owner, revision, baseline, history and effect semantics are preserved. All 271 tests passed (270 inherited with two trace-workaround tests replaced by native checks, plus one new range replacement test). Its virtual-host interpreter remains independently implemented. The ordered token work queue fixture uses the same function without Notepad-specific code. That second use demonstrates generality, not a deployed work-queue application. No independent model benchmark or formal KPP/Baker certification is claimed.

Economy: the entire Element is 572 ASCII characters in 11 lines including its docstring. The companion's document and guard modules remove 618 characters combined; including the Element they are 46 characters smaller. Heart, TheCompiler, all Genesis sources, existing finite Anchor contracts and constitutional laws are unchanged. No dependencies or permissions added. The previous Notepad local trace workaround is removed in favor of the already corrected Heart. The fresh disposable NEST admitted the Notepad policy with a live host falsifier, executed two routes locally with MIND offline and zero tokens, validated 72 actual compiled outputs, and rejected a corrupted output at tick 1. This is a finite-policy test, not equivalence over arbitrary text.

## Reproduction

From a fresh extracted copy:

    python -m unittest discover -s tests -p test_sequence_element.py -v
    python scripts/sync_genesis_core.py --check
    python -m unittest discover -s tests -p test_genesis_foundation.py
    python -m unittest discover -s tests -p test_rh_verification.py
    python -m unittest discover -s tests -p test_tensor_geometry.py
    python -m unittest discover -s tests -p test_acceptance_38.py

The corrected baseline and new source pass Genesis sync; 45/45 Genesis, 7/7 verification, 14/14 tensor geometry, 6/6 new Element tests passed. The regenerated LLM artifact retains two extractable standalone Python blocks; both executed successfully, and Block 2 includes the exact Element implementation and text/token smoke checks. Framework offline check passed. **Acceptance: 37/38 passed. T17 failed because the bundled historical Hermes report pins Heart SHA-256 `300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07`, whereas corrected 3.7 and 3.8 both contain `b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01`.** The report, historical receipts and test remain unaltered. A fresh provisioned Hermes host is not supplied; no live Hermes rerun. Full runtime/protocol qualification is not claimed. See the original acceptance report only as historical evidence, not as a current 38/38 result.

Stopping decision: the first promotion option suffices for this relationship. Stop without extending the finite grammar, modifying Heart, adding a generic VM, or claiming arbitrary rich-state compilation. Native policy and Element data transformations compose at the application layer. Further changes must be justified by another witnessed limitation and tested reuse.
