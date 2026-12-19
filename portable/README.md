# MantleOS · Single Unified Organism System & Autonomic Runtime (4.0 RC1 review build)

**MantleOS** is one continuous, law-governed 4-layer computing system (`L1`–`L6`) where mathematical contracts at **Layer 0 (`MantleOS-Genesis · Immunity`)** flow cleanly upward into autonomous **AppAIs**, **BioSoftware Organs**, portable **Engrams** (`Passive`, `Diplomat`, `Pseudopod`), **`TheCompiler`**, and independent **`NetAI`** observers.

- **Layer 0 · Mathematics & Contracts ([`genesis/`](genesis/), [`anchors/`](anchors/)):** Total deterministic **Anchor Code 2.0** (`13` `.anchor` contracts), exact `G(a,b) = a*(1-b)` / `G+H` synthesis, **Continuity** outage hold & `0..3`-flip Hamming repair (`wrong == 0`), **Immunity** portfolio planning + generalized sunflower fragility core detection, planar shared-index prices, and dual-kernel zero-trust audit (`genesis/audit.py` + standalone [`lab/verify_immunity.mjs`](lab/verify_immunity.mjs)).
- **Layer 1 · BioSoftware & Organs:** Finite 2.0 `.anchor` files (`anchor-check` → `anchor-admit --falsifier`, or dispatched via `TheCompiler`) compile to dependency-free Python verified by BFS equivalence, AST axiom hygiene (`ALLOWED_ORGAN_IMPORTS`), and host-receiver falsifiers.
- **Layer 2 · BODY, Heart, VCW & Economy (`H=0` = `MIND` Offline):** Planting single-file [`runtime/Heart.py`](runtime/Heart.py) binds the host install directory (**NEST**), reuses **BODY → NEST → Ecosystem** capabilities without transferring authority, keeps the host `BODY`/Face 100% live when `MIND` is offline (`mind-state --offline`), seals API keys dropped into `NOTE.txt` via the **Startle Reflex**, and prices multi-organism coordination via `sharing-check`.
- **Layer 3 · Organisms:** Construct full **AppAIs** from *any* directory—tested across unmodified `NousResearch/hermes-agent`, standalone `notepad.py` CLIs, `tkinter` / Windows `.exe` GUI Notepads (static non-blocking adaptation), Node.js `package.json` apps, freshly cloned unprovisioned repos (`unavailable -> defer` upgraded via `requalify-nest`), and plain document folders—alongside standalone **BioSoftware**, unified `mantle-engram-v1` **Engrams**, and **NetAI** observers.

## 4.0 RC1 review build

Release decision pending. This build retains the 3.30 Heart, compiler, nine Elements and 17 bindings. Use the accompanying qualification report to distinguish fresh measurements from archived milestones. Independent interpretation, scope review and Baker acceptance remain separate.

The pinned offline Hermes run uses the current Heart. The demonstration now measures the three binary edge costs with the supported coordination-plan command and checks their half-perimeter and overhead. It also checks the admitted two-field 3–4–5 case, plugin, challenge, actual config file and clean detach. Historical reports are retained separately. For a new run prepare the pinned disposable checkout at demos/hermes-agent, install its frozen Python 3.14 environment, and use a separate copy to retain evidence.

The reconstructed editor now tests optional history and explicit owner identity. The Tk reconstruction distinguishes Find and Replace modes. The companion carries the paired tests. Host callbacks, rendering and platform integration remain trusted code. The following versioned sections describe earlier milestones.

## 3.30 · Desktop Face reconstruction and deterministic acceptance

`examples/reconstructed_face.py` binds a qualification-only Tk Face to the reconstructed editor, explicit real host and existing menu/event declarations. `examples/DesktopFaceContract.md` states the remaining trusted callbacks. Run `python -m examples.reconstructed_face` for the specimen or `xvfb-run -a python -m unittest discover -s tests -p test_reconstructed_face.py -v` for a portable-only smoke test. The companion Notepad compares 20 actual widget checkpoints against production. Dialog responses are injected; complete browser/owner admission and generic Face generation remain open. T07 now pins its synthetic cadence origin and additionally checks the exact boundary and gap count; Heart and the existing acceptance requirements are unchanged. See `evidence/desktop-face-qualification.md`.

## 3.29 · Real host reconstruction qualification

The headless specimen now uses a substitutable host interface, including the qualification-only `examples/real_host.py` real regular-file and explicitly bound text clipboard adapter. Actual filesystem and Tk clipboard differential tests exercise every command in the companion Notepad package. `examples/ProductionAdapterInventory.md` records remaining production owner and Face obligations. The original production implementation, plans and mathematical foundation remain unchanged. This is not full GUI or owner reconstruction; no RC approval. See `evidence/real-host-qualification.md`.

## 3.28 · Headless reconstruction qualification

`examples/AdapterContracts.md` specifies the trusted callback obligations of the existing command, state and file plans. `examples/reconstruct_editor.py` reconstructs a serialized, fully opted-in editor over an in-memory host from the same seventeen pure bindings and two finite policies, with no import of the original Notepad owners. Run `python -m unittest discover -s tests -p test_reconstructed_editor.py -v` from the portable root. This is an additional qualification specimen, not a replacement production implementation or independently authored external-model answer. The original owners, Face and foundational runtime are unchanged. The standalone guide now includes the full seventeen binding declarations and the finite route, alongside the explicit adapter contracts. Actual desktop reconstruction, host authorization, live Hermes qualification and independent acceptance remain open. See `evidence/reconstruction-qualification.md`.

## 3.27 · Prepared state-owner plans

`examples/StatePlans.json` declares edit, clean-load and history-restore preparation/commit sequences. Existing owner capability registries select the permitted record or reset operation; the shared executor preflights the plan. Undo and Redo pass the target text and revision already calculated by the native history binding into the document owner without a second replacement calculation. Native proposal results, host callbacks, object identity and serialized commitment remain trusted. This is not a general transaction or complete application generator. See `evidence/state-owner-plans.md`; current qualification remains pre-RC.

## 3.26 · File eligibility and host-boundary qualification

`examples/FileWritePolicy.anchor` expresses the existing write eligibility decision as a finite 2.0 refinement over observed target kind, overwrite confirmation and whether the destination is the previously associated file. `digest` requests an actual receiver comparison using `match/1`; `allow` is eligibility only, not authority. The Notepad file owner interprets this fixture with the existing parser, retains the parent-directory check, and checks regular-file status before reading and again on the opened descriptor. POSIX nonblocking open prevents the exercised named-pipe substitution from hanging. Open continues to permit links to regular files; writes still reject a symbolic-link target. This is not general race-free filesystem authorization or durability. No new Element, design Anchor, Gate or compiler profile. See `evidence/file-eligibility.md` and `evidence/rc-handoff.md`. Full native owner/Face reconstruction and independent acceptance remain open.

## 3.25 · Desktop Face assembly and release readiness

`examples/EditorFace.json` declares desktop File/Edit menus and the file/search keyboard bindings. The Tk adapter uses a closed callback registry and retains the native editing event route and independently blocked clipboard events. It preflights the menu and shortcut references before installing them. The declaration is trusted, not a security sandbox, generic rendering engine or proof of complete native application generation. Existing command guards, owner logic and host dialogs remain. The portable ZIP builder writes fixed ZIP timestamps and permissions so unchanged member bytes yield identical archives in the same Python/zlib environment. See `evidence/release-readiness.md` for qualification status; a pre-RC is not a qualified release candidate.

## 3.24 · Nested file-owner plans

`examples/FilePlans.json` declares the three internal file-session sequences used by New, Open, Save and Save As. The unchanged shared plan executor preflights each nested plan against the file owner's closed capability registry and independent grant set. Open separates byte read, UTF-8 decode, digest, context agreement, clean-load/reset and association commitment. Save separates snapshot, association capture, encoding, destination authorization, replacement, readback, observation agreement, baseline acknowledgement and association commitment. The read-return observation survives a decode refusal; a missing file has no read-return observation. These are trusted declarations, not a sandbox or proof of semantic completeness. The owner still implements path/overwrite policy, host I/O and serial commitment; native application reconstruction and Face generation remain open. See `evidence/file-owner-plans.md`.

## 3.23 · Executable command assembly

`elements/plan.py` executes a trusted straight-line command plan against a closed registry of already authorized callables. Each step names a fresh output, a registered operation and earlier input/output references. The entire plan is preflighted for reference integrity, callable arity, exact non-repeated declared grants and return reference before any operation runs. Runtime checks/refusals remain in the bound operations; result type is checked on return. Known host-return observations survive a later typed refusal. `examples/EditorCommands.json` version 2 supplies the actual plans for all 17 existing commands; the Notepad guard directly uses route, payload, history requirement, plan, effect/commit grants and result type. No new Element, Anchor grammar, authority or Genesis change. This is command-level assembly, not full application generation: owner-specific file and state implementations, capability binding, and Face rendering remain necessary. Trusted plans and registry are not a sandbox; preflight cannot establish semantic completeness, atomicity, durability or arbitrary host behavior. See Blueprint §6 and `evidence/command-assembly.md`.

```sh
python -m unittest discover -s tests -p test_command_plan.py -v
```

## 3.22 · Declarative command and prepared owner handoffs

`examples/EditorCommands.json` declares all 17 existing Notepad commands, their finite route, exact typed payload, owner/history needs, proposal, effect, commitment and result. The Notepad guard uses the route and payload columns directly and rejects route disagreement before any dispatch. Other columns describe the existing owner paths; this is not a new Anchor grammar or generic effect interpreter. `ConfirmSelectedMatch.anchor` composes extent and match to accept full-span agreement for a caller-validated nonempty selection. Document/history prepare their pure proposals before either commits, including New/Open reset. Host return observations on covered post-effect refusals distinguish rejected state from an already returned external operation. Serial owner order, not atomic concurrent transactions, durability or rollback. See Blueprint §6 and `evidence/command-contracts.md`.

## 3.21 · Native bounded reversible journals

`Pairs` is an ordered immutable sequence of two-Text entries. `record/1` preserves redo for a no-op, otherwise appends the transition, retains the newest bounded entries and clears redo. `transfer/1` moves the latest pair from source to destination and returns both values. `RecordHistory`, `UndoHistory`, `RedoHistory`, `ResetHistory` compose these with revision/observation agreement and typed zero. Notepad delegates bounded history computation to these bindings; existing owners still verify identity and current snapshots, and perform commitment. No cross-owner atomicity, host effect reversal, new runtime or authority. See Blueprint §6 and `evidence/history-policy.md`.

```sh
python runtime/TheCompiler.py compile-element --anchor examples/RecordHistory.anchor examples/UndoHistory.anchor examples/RedoHistory.anchor examples/ResetHistory.anchor --out-code Journal.py
python -c "from Journal import apply_RecordHistory; assert apply_RecordHistory('a','b',(),(),2,0,0,1)==((('a','b'),),(),1)"
```

## 3.20 · Native literal search and replacement

`find/1` returns a checked half-open literal match (two Index values; `(0,0)` means absent). `replace/1` returns transformed Text and the number of non-overlapping literal occurrences. `let first,last ...` binds typed multiple results, including for downstream composition. Existing Notepad search delegates Find, selected-match verification and Replace All to these bindings and the existing checked span. Literal matching, exact code-point positions, case/direction/wrap and no-op count semantics are preserved. The existing guard and document/history owners retain commitment. See Blueprint §6 and `evidence/literal-search.md`. No new runtime, port types, compatibility aliases or authority.

```sh
python runtime/TheCompiler.py compile-element --anchor examples/FindLiteral.anchor examples/ReplaceLiteral.anchor --out-code Search.py
python -c "from Search import apply_FindLiteral, apply_ReplaceLiteral; assert apply_FindLiteral('a.b a.b','a.b',1,1,0,0)==(4,7) and apply_ReplaceLiteral('aa','a','a',1)==('aa',2)"
```

## 3.19 · Native sequence observation

`extent/1` measures Text or Tokens; `span/1` extracts a checked half-open range. Existing `splice/1` can reconstruct the range via two replacements but creates a large intermediate prefix; direct extraction is retained for execution economy. `examples/SelectAll.anchor` and `examples/SelectRange.anchor` drive the Notepad clipboard and selected-match extraction. History reuses `ConfirmHandoff` for restoration agreement and one shared owner path. No new grammar, type, authority, Heart change or compatibility alias. Search matching and history stack rules remain owner-side. See `evidence/sequence-observation.md`.

```sh
python runtime/TheCompiler.py compile-element --anchor examples/SelectRange.anchor examples/SelectAll.anchor --out-code Selection.py
python -c "from Selection import apply_SelectRange, apply_SelectAll; assert apply_SelectRange('a📝b',1,2)=='📝' and apply_SelectAll('a📝b')==(0,3)"
```

## 3.18 · Native owner/effect handoff

`examples/ConfirmHandoff.anchor` composes two existing `match/1` calls: release a proposed sequence only when its captured revision and context match their current observations. The Notepad uses it after Open's read and the clipboard's host operation, before requesting a document-owner commit. Open captures its path/digest association and dirty status; clipboard preserves its prior full document snapshot comparison. History identity/revision, host success, discard grants, path validation and commitment remain with the existing guard/owners. No new Element, syntax, authority or runtime. A successful external operation is not reversed by a refused handoff. The observations are not an atomic transaction or a lifetime/ABA proof. See `evidence/owner-handoff.md`.

```sh
python runtime/TheCompiler.py compile-element --anchor examples/ConfirmHandoff.anchor --out-code Handoff.py
python -c "from Handoff import apply; assert apply('loaded',4,4,('file',),('file',))=='loaded'"
```

## 3.17 · Consolidated native bindings

Compile several pure Anchor 2.1 sources into one standalone module. Each distinct Element implementation appears once; named entrypoints `apply_NAME` retain each binding's own typed validation and ordered outputs. The compiler sorts by Anchor name and rejects duplicates or more than 64 sources. Single-source compilation remains a distinct standalone deliverable (`apply`). No grammar, Element, state owner, effect authority or Heart change. The Notepad groups all seven pure bindings, and its existing WhiteHole explicitly maps edit/insert/delete to the authorized owner method and exact payload shape. Unknown or inconsistent routes refuse. This is not general native dispatch. See `evidence/binding-consolidation.md`.

```sh
python runtime/TheCompiler.py compile-element --anchor examples/InsertDocument.anchor examples/DeleteDocument.anchor --out-code Edits.py
python -c "from Edits import apply_DeleteDocument; assert apply_DeleteDocument('a📝b',1,2,4)==('ab',5)"
```

## 3.16 · Native typed editing payloads

`ReplaceDocument.anchor`, `InsertDocument.anchor` and `DeleteDocument.anchor` express next text and revision directly over typed edit payloads and the owner's current state. Whole replacement uses `revision/1`; insertion supplies one offset to both splice endpoints; deletion declares `zero empty Text`, with no replacement input. A `zero NAME TYPE` declaration binds the unique empty value of Text (`''`), Tokens (`()`) or Index (`0`), not an Element, effect or permission. No additional Element. The existing guard checks command shape and history ownership; compiled pure bindings reject invalid values/ranges before the document owner commits either output. Exact rejection message/priority may differ when more than one prerequisite is invalid. The independent virtual interpreter, finite command policy and sealed challenge are unchanged. The Tk application uses these bindings; the browser still uses its independent virtual interpreter. See `evidence/command-payloads.md` for scope.

```sh
python runtime/TheCompiler.py compile-element --anchor examples/DeleteDocument.anchor --out-code Delete.py
python -c "from Delete import apply; assert apply('a📝b',1,2,4)==('ab',5)"
```

## 3.15 · Native Face event routing

`examples/EditorEvents.anchor` uses the existing total finite Anchor 2.0 profile to map 20 normalized event tokens to six command names or rejection. Menu/buttons, keyboard aliases and toolkit clipboard events converge on one contract. Unsupported or non-string event observations normalize to `unsupported`; the result is a command candidate, never permission. Host adapters collect payloads and invoke the existing guard; the finite map does not mutate state or perform effects. Notepad applies this contract at its Tk editing callbacks and virtual HTTP event boundary; browser buttons and Undo/Redo shortcuts use it. File/search dialogs, text drafting and toolkit rendering remain host-owned. The separate `/api/command` boundary accepts already-canonical intents; `/api/event` accepts raw normalized event tokens. Neither bypasses the guard. No new Element, compiler instruction, dependency, design Anchor or Gate.

```sh
python runtime/TheCompiler.py compile --anchor examples/EditorEvents.anchor --capability editor_events --out-code Events.py --out-engram Events.json
python -c "from Events import evaluate_anchor; assert evaluate_anchor('z')=='undo' and evaluate_anchor('unsupported')=='reject'"
```

The companion interprets the same finite contract with the existing embedded parser; standalone compilation is verified independently. See `evidence/face-events.md`.

## 3.14 · Native Face projection

Anchor 2.1 can return input values unchanged, including a binding with no Elements. The compiler still requires all declared nodes to contribute to the output and validates direct Index and Tokens ports. `ProjectDocument.anchor` returns document text, current revision and a derived dirty indicator; the host supplies zero to `revision/1` to express `int(text != baseline)`. `ProjectQueue.anchor` uses the same relationship for work tokens. The existing owner retains baseline and history; the Face receives only the projection, not the baseline. Native projection is pure and read-only, not proof of actual rendering, freshness, authorization or effect completion. The Notepad companion uses it in its desktop snapshot and browser HTTP boundary; its independent logical oracle remains unchanged. The browser also no longer announces Open success when the guard refuses the operation. See `evidence/face-projection.md`. No new Element, dependency, state owner, design Anchor or Gate. Heart, Genesis and TheCompiler entry point are unchanged.

```sh
python runtime/TheCompiler.py compile-element --anchor examples/ProjectDocument.anchor --out-code View.py
python -c "from View import apply; assert apply('draft','saved',4,0)==('draft',4,1)"
```

## 3.13 · Native conditional commitment

Compose the existing `match/1` relation twice: validate the target observation and the captured/current association, then return both proposed association values. All checks complete before any output is returned. No Element, compiler or grammar change. `ConfirmWrite.anchor` now takes five inputs and returns two values; no old signature adapter.

```sh
python runtime/TheCompiler.py compile-element --anchor examples/ConfirmWrite.anchor --out-code ConfirmWrite.py
python -c "from ConfirmWrite import apply; assert apply('path','digest','digest',(),())==('path','digest')"
```

In Notepad the captured/current associations are `(path, expected_hash)` with empty strings denoting an unassociated document. The file-session owner computes the proposed path and digest after reported write success and target readback. The document owner checks its own revision and acknowledges the baseline before the file-session owner commits the pair. If association or content differs, refuse the outer acknowledgement and preserve the actual current owner state, including any completed nested operation. No rollback of an external effect is claimed. The binding is pure: it cannot commit, authorize, authenticate or guarantee atomicity. This covers observed association changes, not equal-value ABA, arbitrary concurrent access, crash durability or every host failure. See Blueprint §6 and `evidence/commit-plan.md`; prior evidence in `evidence/observation-match.md` is historical. Heart, Genesis, TheCompiler and both Element implementation files are unchanged; 2.1 remains outside Heart admission.

## 3.10 · Native state-transition values

Anchor 2.1 now composes `revision/1` with the unchanged `splice/1` and returns multiple ordered computed values. This expresses the next text (or token sequence) and revision together; the owner still commits them under its existing boundaries. No mutable state or effect authority is introduced into the compiler. Example:

```sh
python runtime/TheCompiler.py compile-element --anchor examples/EditDocument.anchor --out-code EditDocument.py
python -c "from EditDocument import apply; assert apply('abc',1,2,'X',4)==('aXc',5)"
```

`examples/EditQueue.anchor` applies the same relation to ordered work tokens. Run `python -m unittest discover -s tests -p test_element_binding.py`. See Blueprint §6 and `evidence/state-transition.md`. Heart, Genesis and TheCompiler entry point are unchanged. The profile remains pure and is not eligible for a finite certificate or Heart admission.

## 3.9 · Native Element binding

Experimental Anchor Code 2.1 declares typed ports and ordered, pure `splice/1` relationships. `TheCompiler` emits standalone Python from that source, with no MIND calls, state ownership or effect authority. The finite 2.0 grammar, Heart admission and Genesis verification are unchanged. Example (output must be a new file):

```sh
python runtime/TheCompiler.py compile-element --anchor examples/ReplaceRange.anchor --out-code ReplaceRange.py
python -c "from ReplaceRange import apply; print(apply('abc',1,2,'X'))"
```

The extracted LLM artifact Part VII uses the same `compile-element` arguments. `examples/ReviseQueue.anchor` composes two replacements over token tuples. Notepad uses the compiled text binding inside its existing authorized document owner. See Blueprint §6 and `evidence/element-binding.md` for semantics, results and limits. No finite equivalence certificate or automatic Organ admission is issued for 2.1.

## 3.8 · Sequence Element

`elements/sequence.py` implements the checked `splice/1` relation in Blueprint §6. One pure relationship expresses insertion, deletion, append and replacement over text or immutable string-token tuples. Use it after authorization; ownership, revision, history and effects remain in the application. Run `python -m unittest discover -s tests -p test_sequence_element.py`. The Notepad companion applies it to document edits; a separate token-work-queue fixture tests reuse. 3.8 added no Heart or compiler logic; finite Anchor 2.0 verification remains finite. See `evidence/sequence-element.md` for the measured scope, economy and limitations.

## Try the 3.7 coordination planner

From the extracted release root, run these commands in a fresh copy. The first installs Heart in the sample calculator. The next two only read the installed host and the example files.

```sh
python -I runtime/Heart.py --nest hosts/calculator_app install
python -I runtime/Heart.py --nest hosts/calculator_app coordination-plan --plan-file demos/parity-plan.json
python -I runtime/Heart.py --nest hosts/calculator_app replay-cut --capability parity --word 1101 --ticks 1 3 4
```

**What to look for.** The example places the host at (0,0) and two recipients at (3,0) and (0,4). Parity's next state and output identify the same bit. Treating them separately counts it twice. A joint index takes just two possible values. The table covers ten uses.

| Representation | Geometric price (bit-distance) | Fixed-width direct copies (bit-distance) |
| --- | ---: | ---: |
| Separate state and output | 120 | 140 |
| Joint state and output | 60 | 70 |

The example recommends `PASSIVE_ENGRAM` at 60 estimated tokens against 120 for `LOCAL_REFLEX`. The equality between 60 tokens and 60 geometric units is coincidental. In a copy of the JSON, lower `geometric_budget` to 59 to select local execution. Also lower `token_budget` to 119 to see `HOLD`.

### What the four layers compute

| Layer | Data and decision |
| --- | --- |
| 0 · Genesis | `anchor_tensor` enumerates reachable transitions, including boundary inputs, as entries of T[current state, input, output, next state]. The profile reports shape, nonzero count, distinct next states, outputs and joint pairs. It fingerprints the traversal and alphabet. |
| 1 · BioSoftware | TheCompiler and Heart embed the policy profile in generated Organs. The returned Engram carries the same profile. Heart compares it with the policy and code before reconciling profiled returns. A symbolic policy keeps its own profile even if an auxiliary binary circuit handles continuity. |
| 2 · Heart | The planner resolves each capability to an admitted Organ or bundled fixture, checks admitted code against its saved digest and profile, and reports separate and grouped costs. It preserves the original representation if grouping would increase the direct model cost. |
| 3 · Organisms | The planner evaluates a local alternative and a purpose-specific remote alternative under independent budgets. It checks NetAI role permission and revocation for observation, activation for delegation, and available energy above the recovery floor. No packets, grants, reservations or projections are created. |

### Inputs and scope

- **Sites** use two integer coordinates in a shared planar unit, each within ±10¹². Hull orientation uses integer arithmetic. Lengths and logarithms use floating point. Colocated points and interior points do not enlarge the hull.
- **Indices** name a capability, source, targets, field (`state`, `output` or `joint`) and stream. A stream ID asserts identical reset, inputs and tick. Use distinct IDs for independent runs. Matching source, stream and transition fingerprint permit grouping. Equal target sets permit joint encoding. Repeated uses model separate deliveries.
- **Routes** are alternatives you judge functionally sufficient. Supply `setup` and `per_use` token estimates for each. Use `snapshot` with `PASSIVE_ENGRAM`, `observe` with `NETAI_ONE_WAY` and `role` set to `BODY` or `MIND`, or `delegate` with `ACTIVE_PSEUDOPOD`. Include `LOCAL_REFLEX` only if local execution meets the actual goal. Omit it when independent observation is required.
- **Budgets** are optional. `geometric_budget` caps the modeled price. `wire_budget` caps fixed-width fan-out. `token_budget` limits estimated lifetime tokens alongside Heart's energy ceiling. The planner minimizes tokens, then direct cost, then prefers local execution. `HOLD` means no supplied option passed. Inspect `candidates[].excluded` for the reasons.
- **Limits** include unverified caller estimates and stream identity. The planner assumes the listed fields are the payload and excludes packaging, encryption, retransmissions, headers and host latency. A fixture illustrates a model. A recommendation confers no authority. Execution still requires normal runtime checks and receiver evidence.

### Why two geometry figures?

For a shared index with d possible values on sites S, the model uses half the perimeter of the convex hull of S times log₂(d). A point has price zero. A segment contributes its length times log₂(d). The second calculation sends ⌈log₂(d)⌉ bits directly from the source to each recipient, weighted by distance. Adding prices across different streams treats them as separate indices. Actual entropy, code distribution, compression and network performance can differ.

The geometric term comes from [Arithmetic tensor geometry](https://github.com/openai/math/blob/main/preprints/Arithmetic-tensor-geometry-December-11-2026/README.md) and [Feng's discussion of sharing information](https://arxiv.org/abs/2612.21913). Their tensor models and asymptotic statements have specific assumptions. MantleOS implements a finite planning model. It makes no claim about an optimal real-world transmission protocol. 
### Verification changes

- **Learning.** A resettable callable now uses the [W-method](https://arxiv.org/abs/2411.13412) by default. Coverage requires a total deterministic resettable teacher with at most the declared number of reachable states. The search can grow exponentially. Reaching `query_budget` stops the run. A finite trace file retains bounded probing by default. Set `require_complete` to true to require sufficient traces for the full bound. Inspect `learning.conformance`. Missing traces are refused. The Python learner recovers a six-state trigger. Binary hardware admission remains limited to four states.
- **Semantic checks.** Add `--reference path.anchor` to `anchor-check` or `anchor-admit` to compare output behavior on every reachable pair from reset. A mismatch has a shortest witness and prevents admission. Supply a reference with the same ordered inputs and boundary alphabet. Strict checks also detect inputs that merely toggle behaviorally equivalent states. Reference agreement depends on the reference itself.
- **Recovery.** List-mode results include a complete candidate histogram for the simulated flip weight on the selected codebook. The short-trace regression covers 2,048 three-flip cases. Holding an uncertain output counts as unresolved.
- **Replay.** `--ticks` builds one index and reports total build work separately from query steps. Ticker `--seq` still checks the full chain to the saved head.
- **Immunity.** Nonempty sunflower witnesses include residuals, the number of distinct sets and the number of pairwise intersections checked. Named members may share identical dependencies. The classical threshold permits an empty core. The five edges of a pentagon are a counterexample to treating 2² as a guaranteed three-petal threshold.

## Anchor and recovery examples

Start in an extracted copy. The first two commands inspect an Anchor without installing Heart.

```sh
python -I runtime/Heart.py anchor-check --anchor-file anchors/inbox.anchor
python -I runtime/Heart.py anchor-minimize --anchor-file anchors/inbox.anchor --out minimal.anchor
python -I runtime/TheCompiler.py compile --anchor minimal.anchor --auto-minimize --out-code detector.py
```

For the next examples, copy `runtime/Heart.py` into a disposable copy of `hosts/calculator_app` and run from that directory. Installation writes a local `.mantle` folder.

```sh
python -I Heart.py install
python -I Heart.py organ-recover --capability inbox --word 0000000 --signal 0111111 --fault double --shield detect --list-decode
python -I Heart.py replay-cut --capability inbox --word 1001 --tick 3
python -I Heart.py replay-cut --seq 1
python -I Heart.py immunity-plan --petals 4
```

The recovery example holds only tick 1. Omit `--list-decode` to see ticks 1 and 2 held. The replay example reports output 1 at tick 3, when the input first ends in 100. The two replay forms answer different questions. One evaluates a supplied word from reset. The other checks an existing journal record against the chain and saved head.

### Learn a stateful reflex

Save this reset-trace fixture as `parity.json` in the disposable host and run `python -I Heart.py learn-stateful-reflex --spec-file parity.json`. Each key starts from reset. Each output string gives one observation per input bit.

```json
{
  "capability": "learned_parity",
  "falsifier": "A reset followed by 11 must emit 10",
  "mind_per_use": 120,
  "setup_tokens": 160,
  "expected_uses": 5,
  "max_states": 4,
  "probe_depth": 2,
  "traces": {
    "1000": "1111",
    "1001": "1110",
    "1010": "1100",
    "1011": "1101",
    "1100": "1000",
    "1101": "1001",
    "1110": "1011",
    "1111": "1010",
    "0000": "0000",
    "0001": "0001",
    "0010": "0011",
    "0011": "0010",
    "0100": "0111",
    "0101": "0110",
    "0110": "0100",
    "0111": "0101"
  }
}
```

The learner should find two states. Check the result with `python -I Heart.py replay-cut --capability learned_parity --word 1101`. Admission requires consistent prefixes, all queried traces, a falsifier and a projected saving. The example compares 160 setup tokens with 600 projected usage tokens. Costs are caller estimates. A text falsifier records an expectation. The separate `anchor-admit` command supports a live probe via `--falsifier-cmd`. For a resettable callable, use `genesis.learn_mealy_anchor(name, input_domains, oracle_trace)` directly.

### Mathematical scope and references

The papers provide context. The shipped checks establish the finite properties listed here.

| Feature | What the implementation checks | Related reading |
| --- | --- | --- |
| Minimization and learning | `anchor-minimize` uses pairwise distinguishing words, then compares the quotient with the original from reset. State names can change. `--auto-minimize` is optional on admission and compilation. The learner uses a bounded observation table. Unseen traces can still disagree. | [Wißmann, active learning](https://arxiv.org/abs/2602.16427) |
| Semantic audit | `anchor-check` reports reachability, input influence and the fraction of single-entry changes caught by assertions. `anchor-admit --strict-semantics` rejects dead inputs, outputs, unreachable states and vacuous assertions before minimization. The audit cannot determine host intent. | [Bastounis, Circelli and Hansen, translation gaps](https://arxiv.org/abs/2610.08144) |
| List recovery | `--list-decode` scans existing codewords after unique decoding fails. The simulator uses a two-flip bound, raised to three for a declared triple fault. Missing evidence falls back to all states. For the four-state detect code, flipping positions 0 and 2 of the first word leaves two candidates. Flipping positions 0 and 1 leaves three. Correctness depends on the declared fault model. | [Chen and Zhang, list decoding for different code families](https://arxiv.org/abs/2408.15925) |
| Replay | `ReplayIndex(rows, word)` builds maps in O(S T) time and O(S √T) extra space for S states and T ticks. Repeated `.cut(k)` calls cost O(√T). The one-shot CLI includes the build. Ticker verification reads every record and retains square-root-spaced hashes. | [Williams, space-bounded simulation](https://arxiv.org/abs/2502.17779) |
| Shared dependencies | `immunity-plan --petals R` searches for nonempty shared cores across named members. The classical bound (R−1)^k k! applies to distinct nonempty sets of size at most k and permits an empty core. The displayed R^k scale is descriptive. Only an explicit witness identifies shared dependencies. | [An exponential bound for sunflowers](https://github.com/openai/math/blob/main/preprints/An-exponential-bound-for-sunflowers-November-24-2026/README.md) |
| Certified compression | `anchor-certify --anchor-file A --reference R` distills a candidate Anchor to its minimal quotient and proves output equivalence against both the original and an isolated canonical reference, rejecting specification gaming with a shortest witness. | [Lean/Mathlib RH verification (Nov 2026)](https://leanprover-community.github.io/blog/posts/riemann-hypothesis/) |
| Unbounded dual-bound refutation | `coordination-plan` embeds `refute_unbounded_plan`, pairing per-use structural lower bounds against hard budgets to certify exact `max_feasible_uses` ceilings and rule out all infeasible horizons `U >= min_infeasible_uses` in O(1). | [Alpöge/Claude RH proof guide](https://www.math.uwaterloo.ca/~mrubinst/alpoge_claude_grh/) |
| Spectral envelopes | `spectral-audit --capability C [--outputs BITS]` computes exact DP hard bounds, finite-horizon moments, and transfer-matrix spectral gap `1 - |lambda_2|` to separate normal fluctuation from spec-impossible faults or envelope breaches. | [Riemann explicit-formula error bounds](https://www.claymath.org/news/millennium-prize-problems-update/) |
| Quotient-aligned tensor families | `anchor_tensor` emits `quotient_sha256`; setting `match_quotient: true` in `coordination-plan` coalesces shared streams across behaviorally equivalent Organ families using quotient-minimal cardinalities. | [OpenAI ERH & arithmetic tensor geometry (Dec 2026)](https://www.math.uwaterloo.ca/~mrubinst/openai_erh/) |

| Markov Bernstein & Whittle counting | `spectral-audit` uses exact DP hard bounds + Markov Bernstein exponential concentration; `whittle_path_count` counts exact paths for a transition matrix; `expurgated_codebook` builds distance-guaranteed codebooks beyond 4 states. | [Error-Correcting Weakly Constrained Codes (`arXiv:2605.09113v4`)](https://arxiv.org/abs/2605.09113) |
| Renaming-invariant bisimulation | `anchor-certify` and `compare_anchors(..., allow_renaming=True)` certify behavioral equivalence up to output-label bijection without brittle string matching or an LLM judge. | [NL2KS (`arXiv:2612.24695v1`)](https://arxiv.org/abs/2612.24695) |
| Inductive safety certificates | `inductive-verify` checks initiation, consecution, and safety in O(|I|·|Σ|) to produce a compact public safety certificate without exposing internal circuit wiring. | [ZK-HMC (`arXiv:2612.24596v1`)](https://arxiv.org/abs/2612.24596) |
| Continuous trace validation | `trace-validate --capability C --trace-file T.json` replays observed runtime `(inputs, output)` traces against admitted Anchors, halting on the first diverging tick. | [Lean Mean Tracing Machines (`arXiv:2612.24719v1`)](https://arxiv.org/abs/2612.24719) |
| Probabilistic capability ID & filtration audit | `identify_probabilistic_capability` certifies hidden capabilities on noisy hosts via Hoeffding separation; `audit_filtration_paths` detects spurious 2-step quotient paths created by state merging. | [Certified Capability ID (`arXiv:2612.24038v1`)](https://arxiv.org/abs/2612.24038) · [Modal Reductions (`arXiv:2612.24713v1`)](https://arxiv.org/abs/2612.24713) |

## Key Artifacts

- **[`MantleOS_LLM_Artifact.md`](MantleOS_LLM_Artifact.md)** — **Self-contained Any-LLM Master Manual & Executable Verifier** (Worked Handoff & Adviser Prompt, 4-Layer Unified Architecture, Complete **Anchor Code 2.0** Language Guide, Step-by-Step Organism Construction Playbooks for AppAI / BioSoftware / Engrams / NetAI, CLI / `TOOLS.json` / Broker Specs, `NousResearch/hermes-agent` Base Benchmark, 38 Acceptance Receipts, verbatim §§1–9 Blueprint + `check.py` as Python block 1, and **Part VII `verify_unified_stack.py`** embedding the full canonical Genesis Anchor 2.0 compiler & Layer 0–3 verifier as Python block 2). Load this single file into any LLM so it can write, compile, and verify Anchor Code 2.0 directly and turn any codebase into an AppAI.
- **[`runtime/Heart.py`](runtime/Heart.py)** & **[`runtime/TheCompiler.py`](runtime/TheCompiler.py)** — Standalone Python 3.11+ stdlib runtimes synced deterministically to `genesis/` + `anchors/` via [`scripts/sync_genesis_core.py`](scripts/sync_genesis_core.py).
- **[`lab/lab.py`](lab/lab.py)**, **[`lab/verify_immunity.mjs`](lab/verify_immunity.mjs)** & **[`evidence/Genesis.html`](evidence/Genesis.html)** — Offline mathematical atlas and independent Node.js `BigInt` second-kernel verifier.
- **[`framework/MantleOS_Blueprint.md`](framework/MantleOS_Blueprint.md)** & **[`framework/check.py`](framework/check.py)** — Governing 12 December 2026 specification and §9 offline verification suite.
- **[`protocol/TOOLS.json`](protocol/TOOLS.json)** & **[`protocol/client.py`](protocol/client.py)** — Bounded read-only `mantle_evidence` interface (`authority: "NONE"`).
- **[`demos/run_hermes_demo.py`](demos/run_hermes_demo.py)** — End-to-end base benchmark converting unmodified `NousResearch/hermes-agent` into a competent AppAI and proving clean git detachment (`git status --porcelain` empty).
- **[`dist/`](dist/)** — Portable 61-file release bundle (`MantleOS_Portable.zip` + `SHA256SUMS.txt`).

## Quickstart: Write Anchor Code 2.0 & Convert Any Codebase Into an AppAI

Copy **only** `runtime/Heart.py` into any target application root (`NEST`) and run:

```sh
python -I Heart.py autonomize
python -I Heart.py immunity-verify --dual-kernel
python -I Heart.py anchor-check --anchor-file my_guard.anchor
python -I Heart.py anchor-admit --capability my_guard --anchor-file my_guard.anchor --falsifier "host --help keeps exit 0" --falsifier-cmd=--help
python -I Heart.py organ-eval --capability my_guard --args yes yes
python -I Heart.py crystallize-reflex --spec-file learned_add_spec.json
python -I Heart.py anchor-compose --anchors stage1.anchor stage2.anchor
python -I Heart.py continuity-status
python -I Heart.py organ-recover --capability parity --word 1011001110 --signal 1100011111 --fault triple --shield repair3
python -I Heart.py coordination-plan --plan-file /path/to/demos/parity-plan.json
```

## Verification Commands

The Hermes demo requires a separate clean, disposable checkout in `demos/hermes-agent` with its own populated `.venv`. Use the recorded revision in `evidence/hermes_demo_report.json`. The ZIP includes the measured report. The acceptance suite reads that report for T17. The independent second verifier requires Node.js.

```sh
python scripts/sync_genesis_core.py --check
cd framework && python check.py && cd ..
node lab/verify_immunity.mjs evidence/immunity.json
python -m unittest tests/test_genesis_foundation.py -v
python tests/test_tensor_geometry.py
python tests/test_runtime_and_protocol.py
python demos/run_hermes_demo.py
python tests/test_acceptance_38.py
python scripts/build_llm_artifact.py
python scripts/package_release.py
```
