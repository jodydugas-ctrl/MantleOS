# MantleOS 3.26 pre-RC — qualification handoff

**Status: BLOCKED**, not a qualified release candidate. The local test environment has no Hermes checkout; direct execution of `demos/run_hermes_demo.py` refused because the checkout was absent. A GitHub remote lookup also failed DNS resolution. The historical measured report and acceptance test are preserved exactly.

## A. Current-Heart Hermes evidence

Use a disposable checkout and isolated local environment; do not use a personal Hermes installation or credentials. From the extracted MantleOS root, on a machine with network access and Python 3.11+:

```sh
git clone https://github.com/NousResearch/hermes-agent.git demos/hermes-agent
git -C demos/hermes-agent checkout --detach 08b86d163caedc53e3ac051a9b493c5ea152260b
git -C demos/hermes-agent status --porcelain
```

The status output must be empty. Provision the checkout's own `.venv` using that pinned revision's installation instructions (not verified in this environment). The actual demo requires `.venv/bin/python` on POSIX or `.venv/Scripts/python.exe` on Windows. No private model API key is needed for the offline CLI/plugin scope; remote chat is not qualified by the demo. No `Heart.py`, `.mantle`, `NOTE.txt` or `_tmp_mantle_probe.py` should exist in the checkout before the demo.

Current Heart SHA-256: `b4e9174eb980fe5f92a6a1c05335865d7f06f4685d5a9d961f65c03d0dbc0f01`. Historical measured Heart SHA-256: `300a49f0ba1614afa23b481fb8d327b63f953ffed9dbc47288db4f941d29fb07`. Preserve the old report outside the working directory before rerunning; **do not edit either checksum or acceptance assertion**.

```sh
python demos/run_hermes_demo.py
python -m unittest discover -s tests -p test_acceptance_38.py -v
```

The demo itself records the exact Heart hash, host revision, baseline parity, held-out receiver evidence and detachment. T17 must pass using the actual resulting report. Retain stdout/stderr, exit status, the new measured `evidence/hermes_demo_report.json`, and `evidence/acceptance_receipts.json` (all 38 receipts only if all tests pass). Return those files for review. If setup or execution fails, report the failure and stop; never fabricate a passing report. Repackage only after review and regeneration of the LLM artifact. Do not silently promote the historical report to current evidence.

## B. Independent logical execution

The frozen v2 public challenge remains separate from its sealed key. Give only `Notepad-Anchor-Model-Only-Challenge-v2.zip` (three public files) to an independent frontier model in a fresh isolated session. Do not give it the complete Notepad ZIP, this conversation or private references. Ask for the 41 JSONL predictions as specified by START-HERE.md. Preserve the model/version, settings, access conditions and exact response bytes. Score using `blind_trial.py score` and `blind_private/private-key.json` in the evaluator's copy of Notepad; see `MODEL-NEUTRAL-TRIAL-HANDOFF.md`. No independent responses obtained here. This frozen challenge covers historical virtual behavior only; the new real filesystem policy, observation receipts, and richer stateful native journeys still require separately versioned independent evidence. A successful oracle control is not external model evidence.

## C. Construction closure and RC decision

Remaining owner identity/commitment, path/host primitive boundaries, payload collection, dialogs and complete desktop/browser assembly must be declared or explicitly accepted as generic host adapters with reviewed contracts. Demonstrate whole-application reconstruction without hidden app-specific Python decisions, not merely byte-identical generated binding code. Preserve nine design Anchors, 19 Gate conditions, nine Elements unless a witnessed gap demands change. Once current live Hermes evidence, full technical regression, independent interpretation, formal KPP Satisfaction and Baker acceptance are available, make an explicit RC/final decision. No new features. No upstream changes.
