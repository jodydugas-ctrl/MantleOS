# MantleOS 4.0 RC1

MantleOS gives an application a persistent BODY that can keep working when its cognitive provider is offline. The portable runtime, compiler and Anchor Notepad are included here for evaluation. RC1 is a prerelease. This tag stands on its own alongside the separate testbed on the repository's main branch.

## Try it in five minutes

Download **Anchor-Notepad-4.0-RC1.zip**, extract it, and open a terminal in the extracted directory. On Linux with Python and Tk installed, run the following command.

```sh
python3 notepad_surface.py
```

Use a scratch file. Try editing a line with an emoji, saving it, changing it and pressing Undo. Check the text and the unsaved indicator. The desktop editor uses your actual files and clipboard. No model account is needed. On Windows with Python and Tk, the analogous command is `py notepad_surface.py`. Qualification used Linux.

For the virtual browser demonstration run `python3 browser_host.py` and open http://127.0.0.1:8765/ on the same computer. Stop with Ctrl+C. Use sample data. Tabs on one server share a session. Files in the virtual session stay in memory. Explicit downloads and copying a packet can transfer document contents to the device.

## Look inside the runtime

Extract **MantleOS-Portable-4.0-RC1.zip** into another directory. From its root, inspect two finite contracts without installing anything into a host.

```sh
python3 -I runtime/Heart.py anchor-check --anchor-file anchors/inbox.anchor
python3 -I runtime/Heart.py anchor-check --anchor-file anchors/freshness.anchor
```

The first example recognizes an active sample followed by two empty samples. Three states are necessary to distinguish the histories. The second checks 32 input combinations, including a display that shows the right number from a previous calculation. These examples show how to simplify a system while keeping enough information to tell what happened.

In a disposable copy, use the sample calculator to see how two fields carrying the same information can share a transmission.

```sh
python3 -I runtime/Heart.py --nest hosts/calculator_app install
python3 -I runtime/Heart.py --nest hosts/calculator_app coordination-plan --plan-file demos/parity-plan.json
python3 -I runtime/Heart.py --nest hosts/calculator_app replay-cut --capability parity --word 1101 --ticks 1 3 4
```

The example's modeled cost drops from 120 to 60 bit-distance units. The example models transmission cost. It does not measure speed. The plan grants no authority to send data. Use `coordination-plan` for this operation. The portable README still mentions the obsolete `sharing-check` command and an older 61-file package.

## What is included

- The portable archive has 129 members. It retains the exact bytes tested during qualification, including the original review labels, dated evidence and guide. Read this distribution's release record for the current decision.
- The Notepad archive has 98 members. Its 96 shared files match the private companion byte for byte. The README and manifest describe the public distribution. Private fixtures, trial answers and internal reports are excluded.
- The standalone Markdown field guide matches the copy in the portable archive. It contains the two self-checking Python blocks. Inspect any code before running it.
- The source tag contains the extracted trees in `portable/` and `notepad/`. Runtime dependencies common to both are kept in both trees so that the archives work independently.
- Use SHA256SUMS.txt to verify the downloaded assets with `sha256sum -c SHA256SUMS.txt` from the download directory on Linux. The checksums cover the listed files. GitHub creates separate automatic source archives.

Read RELEASE.md for the scope of verification and remaining limitations. See NOTICE.md for rights and attribution.
