# MantleOS 3.26 pre-RC — file eligibility and host boundary

## Scope

Based on MantleOS 3.25 SHA256 `b7fdff677d109219681445acebc1f388c47ffb6f471041bf29a62a86a72cdf40` and Notepad 3.25 SHA256 `38686ea085964706f59ce3bf4fcc6da7eb592b6589a9cabfc358298fd3558205`. `FileWritePolicy.anchor` is a finite 2.0 refinement consumed by the file owner using the existing parser. Its 16 observed target/overwrite/association combinations return allow, digest, or specific refusal. Digest agreement uses existing `match/1`; host parent, command grants, write/readback, context and revision commitment remain required. No additional Element, design Anchor, Gate, grammar or runtime change. Existing 17 pure bindings and command plans retained.

## Host defect and limitations

Untouched 3.25 Open of a disposable POSIX FIFO timed out after two seconds (exit 124). The new owner checks regular-file status before opening and checks the actual descriptor before reading, with POSIX O_NONBLOCK where available. New tests bound FIFO refusal and simulate a FIFO substituted after path inspection. Readback and original-file digest reads use the same helper. The source-file symlink behavior is unchanged for links to regular files. Write symlink targets remain refused. Path observations are not an atomic filesystem transaction; arbitrary hostile substitution, devices, platform-specific behavior, crash recovery and durability are not proven. POSIX tests were exercised on Linux, not Windows. The user-visible feature scope is unchanged.

## Development-tree evidence

- Notepad **321/321**, zero skips; 318 inherited + 3 new. An initial test run had five pure-binding regeneration errors because the new finite source was placed in the pure binding directory. Corrected the placement to `mantleos37/` and copied the finite source and existing compiler into the isolated Heart probe. No inherited test changed. Final full run passed.
- New finite policy test: all **16/16** inputs agree with a branch-based independent oracle and TheCompiler-generated Micro Code; all 16 also pass using the standalone LLM compiler. The deployed desktop owner uses interpreted finite source, not an additional generated module. This is not a new admitted Heart policy.
- Binding 38/38; sequence 6/6; Genesis 45/45; geometry 14/14; verification 7/7; Face events 2/2; shared executor 4/4; packaging 1/1; sync pass. Both extracted standalone suites pass. Portable and standalone compilers regenerate the existing 17-binding module byte-identically (SHA256 `c64eea41250c84b87d2c0034dca7dab4f768e58162236987f95f3a6ba7666419`). Fresh actual Heart original finite-policy admission 72/72, drift detected tick 1, MIND offline. Browser virtual-reference smoke passes, including rejected Open negative control.
- Full acceptance suite rerun: 37/38 passed, only T17 failed, 109.612 seconds. Historical report hash `300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07` vs current Heart `b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01`. Historical report and test preserved exactly. Live demo refused missing checkout; GitHub remote lookup failed DNS resolution. No fabricated qualification. 3.25 runtime/protocol 17/17 distinct methods are inherited evidence, not a new full runtime/protocol run.

## Economy

Foundation executable implementation delta 0 bytes. Native finite policy 708 bytes per artifact. Handwritten file owner +839 bytes; isolated probe +42 bytes. No generated pure Micro Code change. No proof of global minimality; extra source is justified by the witnessed host-boundary defect and native policy. The finite rule is a contract within existing roles, not an additional design Anchor.

## RC decision

Pre-RC, not a qualified RC. Full native reconstruction still open (trusted owner commitments, adapter decisions, Face payloads/dialogs and browser assembly). Follow `evidence/rc-handoff.md` for actual current-Heart Hermes qualification and independent logical test procedure. Formal KPP Satisfaction and Baker acceptance remain outstanding. No upstream repository changed.
