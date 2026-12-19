# Anchor Notepad • MantleOS 4.0 RC1

A desktop plain-text editor built from nine design Anchors. The 17 command plans cover reading and editing, files, clipboard, selection, history and literal search. The desktop application reads and writes real files, so start with a scratch document.

## Run

Extract the whole archive to a writable folder. Use Python 3 with Tk and a graphical display. From the extracted folder, run `python3 notepad_surface.py` on Linux or `py notepad_surface.py` on Windows. The verified desktop hosts were Linux, Python 3.12 with Tk 9 and Python 3.13 with Tk 8.6. Other platforms are unqualified. The editor requires no model account.

## Inspect the reconstruction

Run `python3 reconstructed_face.py` for the comparison desktop. Use `python3 browser_host.py` for the reconstructed browser or `python3 logical_shell.py` for the reference browser. Start one server at a time, visit http://127.0.0.1:8765/ on the same machine and stop with Ctrl+C. Use synthetic data. Tabs share the server's session. The browser simulates file and clipboard commands in memory. Explicit upload, browser download and packet copy can transfer real data. A packet can include document and virtual file contents. The trace label PREDICTED_FROM_ANCHORS describes deterministic computation.

The 17 pure bindings are generated. Trusted code still binds owners, checks identity and handles files, clipboard, dialogs, selection, rendering and browser transport. The two browsers can differ on error messages, invalid uploads, draft handling, packet clearing and cancelled opens. The editor offers no general concurrency, rollback or durability guarantee.

## Verify

Run `python3 notepad_blueprint_gate.py --verify` with a display. On Linux install Xvfb and xauth. Run `python3 browser_pair.py` separately with Playwright for Python and Chromium on PATH. Use `python3 repack.py ../copy.zip` to check each packaged member and reproduce the archive in the same Python and zlib environment. Choose a new destination.

This public distribution contains the same application source, plans and bindings as the private qualification package. The sealed evaluation fixtures, their supporting tests and internal reports stay private. The release record distinguishes the public test count from the complete private regression. The full KPP receipt covers the pinned private package.

Copyright © 2026 Jody Dugas. No additional license is granted by publication. Existing third-party terms remain in effect.
