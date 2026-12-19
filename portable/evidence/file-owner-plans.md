# MantleOS 3.24 experimental — nested file-owner plans

## Scope

Base MantleOS 3.23 SHA256 `fdd01b6f7df1a937fa40c2f8d526788d1d55a575201f2069fa52ea1ed6b35b5d`; Notepad 3.23 SHA256 `c62c538fe8ba43fd878767fbe8502563885b48b3ffec2bf78484602e017b6b2e`. New, Open, Save and Save As use three trusted executable subplans in `FilePlans.json`, shared with the portable example. All seventeen command plans and seventeen pure bindings remain unchanged. No new Elements, design Anchors, Gates, runtime dependencies, Heart, Genesis, compiler or shared executor changes. File owner still owns path/digest and delegates clean-load/history preparation and baseline acknowledgement to their existing owners. The plan orders host/owner operations; it does not authorize effects by itself.

## Reproduced defect and correction

Untouched 3.23: reading a file containing byte `ff` followed by invalid UTF-8 decode refused Open with an empty `observed_effects` tuple. 3.24 separates read from decode and forwards `file-read-returned` on decode refusal. Missing-file refusal carries no such observation; neither changes document/history/association. This is a completed host-call observation, not proof that Open succeeded. A readback failure after replace still preserves `file-replace-returned`. Existing overwrite, symlink, external-change, stale context, history preparation and failed write tests retained. No concurrency, filesystem durability or crash atomicity guarantee. Trusted plan structural validation is not semantic proof.

## Actual verification

- Development tree cumulative Notepad gate: **316/316**, zero skips (313 inherited + three new). Static architecture: nine design Anchors, 27 inherited draft obligations, 181 preserved test identities. Three new tests exercise invalid UTF-8 read observation and missing-file negative control, nine corrupted file subplans refusing before effects/state mutation, and declaration-only pure-step ordering change. Existing all-17 journey and 32 logical scenarios remain. No sealed challenge edits.
- Native binding compiler 38/38, sequence 6/6, Genesis 45/45, geometry 14/14, verification 7/7, Face event 2/2, shared plan executor 4/4, sync passed. Actual fresh Heart admission and original finite-policy trace 72/72, deliberate drift at tick 1, MIND offline, zero tokens. Pure bindings and file/command plans are not admitted finite Heart contracts.
- Both extracted standalone LLM suites pass; actual portable and standalone compilers generate identical seventeen-binding module (SHA256 `c64eea41250c84b87d2c0034dca7dab4f768e58162236987f95f3a6ba7666419`). Standalone includes actual FilePlans.json. Initial CLI invocation repeated `--anchor` instead of passing all paths together; corrected to documented nargs form, no compiler change.
- Dedicated browser smoke passes using existing local server transport adapter: edit, replace-all, undo/redo, keyboard shortcuts, virtual save/download, rejected Open status. Browser remains independent virtual reference, not native filesystem path.
- Historical Hermes T17 fails: report hash `300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07` differs from current Heart `b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01`. No evidence or assertion altered. Full acceptance/runtime-protocol not rerun; independent external model score, formal KPP Satisfaction and Baker acceptance pending.

## Economy

- Reusable framework executable code: zero bytes added. File owner source delta +1,821 bytes; isolated Heart probe delta +42 bytes. Combined executable source delta +1,863 bytes across both distributed artifacts, excluding tests/docs/declarations. File plan declaration 1,091 bytes per artifact. No change to generated Micro Code. Not a net code/data reduction or proof of minimality.

## Completion boundary

The remaining construction task is a native application declaration sufficient to reconstruct owner behavior, capability binding and Face wiring without application-specific semantic decisions hidden in source. 3.24 closes file operation sequencing only; host-specific authorization and state callbacks remain. Next concentrate on explicit state owner/adapter contracts and independent reconstruction rather than more features. Final qualification must include full release suites, a provisioned live Hermes rerun, independent logical execution and formal KPP/Baker acceptance. No upstream repository changes.
