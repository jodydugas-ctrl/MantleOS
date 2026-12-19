# MantleOS 3.27 pre-RC — prepared state-owner plans

## Scope

Built from MantleOS 3.26 SHA256 `fbe675372d9923ba0ba2d6fa4b42a17c475be5181f758ac8be711abd2661760a` and Notepad 3.26 SHA256 `d2cd1c7bab76fe5dcbb788f5f5ec12a41bac9d4b0531b437e5093815fced0837`. Three executable state-owner plans in StatePlans.json specify edit, clean-load and history restoration. Edit projects the proposed document and prepares journal recording before the combined trusted owner commitment; clean-load derives its baseline and prepares reset before commitment. Restore consumes the target text and revision already calculated by UndoHistory/RedoHistory, avoiding a second ReplaceDocument calculation. Existing owner identity/revision checks and the command guard remain. Record/reset capabilities are mode-specific. This is serialized prepared commitment; not concurrency, crash atomicity, arbitrary untrusted plan safety or complete reconstruction. Actual field assignment, capability registries, optional bound history, path/host adapters, dialogs and rendering remain Python.

## Tests and decisions

- 324/324 Notepad tests, zero skipped, in development tree (321 inherited test IDs + three new). Initial 324-test run failed one implementation-specific assertion in `test_payload_binding`: expected redundant ReplaceDocument invocation on Undo/Redo. Updated only its instrumentation to assert the native UndoHistory/RedoHistory invocation instead; independent reference text/revision/dirty and history comparisons unchanged. No acceptance test changed.
- Three new tests: 9 structural refusal cases across edit, clean and restore leave document/journal unchanged; native restore avoids repeated replacement (three restored transitions); swapping independent trusted preparation steps changes execution order. No new user features. No proof of global minimality.
- 38 binding, 6 sequence, 45 Genesis, 21 geometry/verification, 2 Face events, 4 shared executor, 1 finite-policy, 1 reproducible packaging tests passed; Genesis sync pass. Both extracted standalone LLM suites passed. All 17 pure bindings regenerate byte-identically from portable and standalone compilers: `c64eea41250c84b87d2c0034dca7dab4f768e58162236987f95f3a6ba7666419`. Fresh Heart trace 72/72, deliberate drift at tick 1, MIND offline; original finite scope only. Browser independent virtual reference smoke passed, including rejected Open.
- Full acceptance rerun 37/38; T17 historical Hermes hash `300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07` vs Heart `b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01`. Historical report and test unchanged. No new live Hermes run. 3.26 handoff remains applicable, with the exact same Heart. 3.25 full runtime/protocol coverage is historical; runtime implementation unchanged; not rerun here.

## Economy

Framework implementation delta 0 bytes. StatePlans declaration 532 bytes per artifact. Document owner +846 bytes; history owner +543 bytes; combined handwritten application +1389 bytes; isolated Heart probe +43 bytes. Generated Micro Code unchanged. No new Element, design Anchor, Gate, grammar, compatibility layer or dependency. Source growth is the cost of explicit state-owner sequencing, not a net code reduction.

## RC disposition

Pre-RC. Full native reconstruction not demonstrated. Remaining: exact owner/adapter contracts and whole-application assembly; live Hermes evidence; independent current-scope LLM predictions; formal KPP Satisfaction and Baker acceptance. No upstream changes. Do not conflate self-verifying compiler with independent model execution. Freeze scope and mathematical foundation; close actual gaps or explicitly obtain acceptance for generic trusted adapters. See `evidence/rc-handoff.md` (3.26, still applicable).
