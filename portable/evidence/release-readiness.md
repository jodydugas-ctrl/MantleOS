# MantleOS 3.25 pre-RC — desktop Face assembly and release readiness

## Scope and changes

Base MantleOS 3.24 SHA256 `9e64e5c53a73d83d19760e7a07e52cda40e0696ef417fb20034de1e9e3718c04`; Notepad 3.24 SHA256 `3d7557dd37ff546766df9a4ead8ddc4c29c1cae07ecb0185a41f4a52c8bea6ea`. The new `EditorFace.json` declares desktop menus and file/search shortcuts. Closed registered callbacks are preflighted before installing the menu; existing editing-event routing and explicitly blocked events remain separate. The actual Tk callback bodies, dialog and payload collection, owner authorization/commitment, and virtual browser adapter remain source implementations. Trusted declaration validation is not a sandbox or semantic proof. No new features, Elements, design Anchors, Gates, compiler profile, Heart, Genesis or executor changes. Nine Elements, nine design Anchors, 19 Gate conditions, seventeen pure bindings and seventeen command plans retained.

## Verified development-tree evidence

- Notepad 318/318, zero skips; 316 inherited plus two new Tk tests proving declaration-only menu/shortcut changes and invalid/protected shortcut refusal. Static gate 9 design Anchors, 27 inherited draft obligations, 181 preserved tests. Browser smoke passes, including rejected Open negative control; independent virtual reference, not a native filesystem browser adapter.
- Binding 38/38; sequence 6/6; Genesis 45/45; geometry 14/14; verification 7/7; Face events 2/2; command executor 4/4; sync pass. Fresh actual Heart admission: 72/72 finite policy steps, deliberate drift at tick 1, MIND offline, zero tokens. Pure bindings and application plans not admitted finite Heart contracts.
- Both extracted standalone LLM suites pass. Portable and standalone compiler regenerate seventeen-binding module byte-identical to Notepad module, SHA256 `c64eea41250c84b87d2c0034dca7dab4f768e58162236987f95f3a6ba7666419`.
- Full acceptance suite: 37/38 passed (107.686 seconds); only T17 failed, historical Hermes report hash `300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07` vs current Heart `b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01`. Neither historical report nor assertions changed. Clean Hermes checkout and its populated venv not present; no live rerun claimed. Full runtime/protocol execution is recorded separately in the external qualification supplement.
- New portable archive-builder test passes: identical source bytes produce identical ZIP/checksum bytes after file mtime/mode changes. Fixed timestamps and permissions, same Python/zlib environment only. Companion `repack.py` validates manifest member bytes and can reproduce the Notepad ZIP from a clean extraction.

## Economy

Reusable runtime implementation delta 0 bytes. Desktop surface delta -107 bytes; Face declaration 972 bytes per artifact. Portable packaging script delta +276 bytes (including new member list); Notepad repack utility 1,175 bytes. Packaging tools are not runtime behavior. No generated Micro Code change. No proof of global minimality.

## RC decision

Pre-RC, not a qualified RC or 4.0. Reconstructing the binding layer is verified; full owner/adapter/Face reconstruction remains incomplete. Resolve T17 using actual current-Heart Hermes execution, not edited receipts. Finish full runtime/protocol qualification, independent logical execution with withheld reference implementation, and formal KPP Satisfaction/Baker acceptance. No upstream GitHub or KPP changes.
