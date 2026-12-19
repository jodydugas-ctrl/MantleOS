"""Complex-host AppAI demonstration against unmodified NousResearch/hermes-agent.

Stages ONLY runtime/Heart.py into demos/hermes-agent with an isolated
HERMES_HOME, captures pre-integration native baselines, runs `Heart.py autonomize`
to autonomously create a full Hermes AppAI, verifies native Hermes plugin nerve
dispatch (`hermes mantle status/ping`, `hermes plugins list`), tests held-out
workflows, TOOLS.json client queries, selective invalidation, observer fault
isolation, and clean detachment, and saves receipts to
evidence/hermes_demo_report.json.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
HERMES_DIR = ROOT / "demos" / "hermes-agent"
HEART_SRC = ROOT / "runtime" / "Heart.py"
COMPILER_SRC = ROOT / "runtime" / "TheCompiler.py"
BROKER_PATH = ROOT / "adapters" / "broker_local.py"
BROKER_ALT_PATH = ROOT / "adapters" / "broker_alt.py"
EVIDENCE_PATH = ROOT / "evidence" / "hermes_demo_report.json"

sys.path.insert(0, str(ROOT / "protocol"))
import client as mantle_client  # noqa: E402


def run_cmd(cmd: list[str], cwd: Path, env: dict[str, str] | None = None, timeout: float = 40.0) -> dict:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, timeout=timeout)
    ms = round((time.perf_counter() - t0) * 1000, 2)
    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout.decode("utf-8", errors="replace"),
        "stderr": proc.stderr.decode("utf-8", errors="replace"),
        "elapsed_ms": ms,
    }


def hermes_env(hermes_home: Path, extra: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["HOME"] = str(hermes_home)
    env["USERPROFILE"] = str(hermes_home)
    env["HERMES_HOME"] = str(hermes_home)
    env["XDG_CONFIG_HOME"] = str(hermes_home / ".config")
    if extra:
        env.update(extra)
    return env


def portable_report(report: dict) -> str:
    """Keep measured results and replace machine-specific path prefixes in exported evidence."""
    data = json.dumps(report, indent=2, ensure_ascii=False)
    replacements = [(str(HERMES_DIR), "$HERMES_REPO"), (str(HERMES_DIR.resolve()), "$HERMES_REPO"),
                    (tempfile.gettempdir(), "$TEMP"), (str(Path.home()), "$HOME")]
    for path, alias in replacements:
        data = data.replace(json.dumps(path, ensure_ascii=False)[1:-1], alias)
    return data


def main() -> int:
    if not HERMES_DIR.is_dir():
        raise RuntimeError(f"Hermes repo not found at {HERMES_DIR}")
    hermes_py = HERMES_DIR / ".venv" / "Scripts" / "python.exe"
    if not hermes_py.is_file():
        hermes_py = HERMES_DIR / ".venv" / "bin" / "python"
    if not hermes_py.is_file():
        raise RuntimeError("Hermes .venv python not found")

    # Verify unmodified git state before demo
    git_rev = run_cmd(["git", "rev-parse", "HEAD"], HERMES_DIR)["stdout"].strip()
    git_dirty = run_cmd(["git", "status", "--porcelain"], HERMES_DIR)["stdout"].strip()
    if git_dirty:
        raise RuntimeError(f"Hermes repo is not clean before demo:\n{git_dirty}")

    heart_dst = HERMES_DIR / "Heart.py"
    mantle_dir = HERMES_DIR / ".mantle"
    probe_file = HERMES_DIR / "_tmp_mantle_probe.py"
    note_file = HERMES_DIR / "NOTE.txt"
    for p in (heart_dst, probe_file, note_file, mantle_dir):
        if p.exists() or p.is_symlink():
            raise RuntimeError(f"Use a fresh disposable checkout. Existing demo path: {p.name}")

    report: dict = {
        "hermes_commit": git_rev,
        "heart_sha256": sha256(HEART_SRC.read_bytes()).hexdigest(),
        "broker_sha256": sha256(BROKER_PATH.read_bytes()).hexdigest(),
    }

    try:
        with tempfile.TemporaryDirectory() as td:
            iso_home = Path(td) / "hermes_home"
            iso_home.mkdir(parents=True, exist_ok=True)
            env = hermes_env(iso_home)

            def hermes_cli(args: list[str], extra_env: dict[str, str] | None = None) -> dict:
                e = hermes_env(iso_home, extra=extra_env)
                return run_cmd(
                    [str(hermes_py), "-s", "-c", "import sys, hermes_cli.main; sys.argv[0]='hermes'; raise SystemExit(hermes_cli.main.main())", *args],
                    HERMES_DIR,
                    env=e,
                )

            # ------------------------------------------------------------------
            # Phase A: Unmodified Hermes native baselines
            # ------------------------------------------------------------------
            baseline = {
                "help": hermes_cli(["--help"]),
                "version": hermes_cli(["--version"]),
                "status": hermes_cli(["status"]),
                "config_show": hermes_cli(["config", "show"]),
                "plugins_list": hermes_cli(["plugins", "list"]),
                "skills_list": hermes_cli(["skills", "list"]),
                "invalid_flag": hermes_cli(["--nonexistent-mantle-flag"]),
            }
            assert baseline["help"]["returncode"] == 0
            assert baseline["version"]["returncode"] == 0
            assert baseline["plugins_list"]["returncode"] == 0
            assert baseline["invalid_flag"]["returncode"] != 0
            assert "mantle-nerve" not in baseline["plugins_list"]["stdout"]

            report["phase_a_baseline"] = {
                k: {"returncode": v["returncode"], "elapsed_ms": v["elapsed_ms"]}
                for k, v in baseline.items()
            }

            # ------------------------------------------------------------------
            # Phase B: Deploy ONLY Heart.py and run autonomous AppAI construction
            # ------------------------------------------------------------------
            shutil.copy2(HEART_SRC, heart_dst)
            broker_digest = report["broker_sha256"]
            auto_proc = run_cmd(
                [
                    sys.executable, "-I", str(heart_dst),
                    "--adapter", str(BROKER_PATH),
                    "--approve", broker_digest,
                    "autonomize",
                    "--owner", "hermes-steward",
                    "--purpose", "Autonomize NousResearch/hermes-agent cleanly",
                    "--sandbox-home", str(iso_home),
                ],
                HERMES_DIR,
                env=env,
                timeout=150.0,
            )
            if auto_proc["returncode"] != 0:
                raise RuntimeError(f"autonomize failed:\nSTDOUT:\n{auto_proc['stdout']}\nSTDERR:\n{auto_proc['stderr']}")
            auto_data = json.loads(auto_proc["stdout"])
            assert auto_data["appai_created"] is True
            assert auto_data["challenge"]["passed"] is True
            assert auto_data["qualification"]["qualified"] is True
            assert auto_data["birth"]["activated"] is True
            assert auto_data["nest_binding"]["status"] == "BOUND_OK"
            cap_res = {c["capability"]: c for c in auto_data["capability_resolution"]}
            assert cap_res["cli_surface"]["tier"] == "BODY" and cap_res["cli_surface"]["organ_built"] is False
            assert cap_res["extension_hook"]["tier"] == "BODY" and cap_res["extension_hook"]["organ_built"] is False
            assert cap_res["tool_registry"]["tier"] == "BODY" and cap_res["tool_registry"]["organ_built"] is False
            assert cap_res["cognition_transport"]["tier"] == "BODY" and cap_res["cognition_transport"]["organ_built"] is False
            assert cap_res["python_runtime"]["tier"] == "NEST" and cap_res["python_runtime"]["organ_built"] is False
            assert cap_res["sqlite_storage"]["tier"] == "ECOSYSTEM" and cap_res["sqlite_storage"]["organ_built"] is False
            assert cap_res["freshness_reconciler"]["tier"] == "GROWN_ORGAN" and cap_res["freshness_reconciler"]["organ_built"] is True
            assert cap_res["startle_reflex_gate"]["tier"] == "GROWN_ORGAN" and cap_res["startle_reflex_gate"]["organ_built"] is True
            assert "diplomatic_engram_emitter" not in cap_res
            assert auto_data["substrate_economy"]["agentic_substrate_ratio"] == 1.0
            assert "plugin_ctx_v1" in auto_data["discovery"]["plugin_conventions"]
            assert auto_data["discovery"]["S"] > 3500
            report["phase_b_autonomize"] = auto_data

            # ------------------------------------------------------------------
            # Phase C: Live Hermes plugin nerve, held-out workflows, TOOLS & T04
            # ------------------------------------------------------------------
            plugins_after = hermes_cli(["plugins", "list"])
            assert plugins_after["returncode"] == 0
            assert "mantle-nerve" in plugins_after["stdout"]

            mantle_status = hermes_cli(["mantle", "status"])
            assert mantle_status["returncode"] == 0, mantle_status["stderr"]
            status_json = json.loads(mantle_status["stdout"].strip().splitlines()[-1])
            assert status_json["nerve"] == "mantle-nerve"
            assert status_json["phase"] == "PERSONAL"
            assert status_json["owner"] == "hermes-steward"

            mantle_ping = hermes_cli(["mantle", "ping"])
            assert mantle_ping["returncode"] == 0, mantle_ping["stderr"]

            # Beat ingests sensory queue generated by Hermes plugin CLI calls
            beat_proc = run_cmd([sys.executable, "-I", str(heart_dst), "beat"], HERMES_DIR, env=env)
            assert beat_proc["returncode"] == 0, beat_proc["stderr"]
            beat_data = json.loads(beat_proc["stdout"])
            assert beat_data["ingested_sensory"] >= 2
            assert beat_data["phase"] == "PERSONAL"

            # Held-out human workflows via Heart.py app (including config write + disk receipt)
            cfg_set = run_cmd(
                [sys.executable, "-I", str(heart_dst), "app", "--sandbox-home", str(iso_home), "config", "set", "display.compact", "true"],
                HERMES_DIR,
                env=env,
            )
            assert cfg_set["returncode"] == 0, cfg_set["stderr"]
            cfg_file = iso_home / "config.yaml"
            assert cfg_file.is_file() and "compact" in cfg_file.read_text(encoding="utf-8")

            skills_via_app = run_cmd(
                [sys.executable, "-I", str(heart_dst), "app", "--sandbox-home", str(iso_home), "skills", "list"],
                HERMES_DIR,
                env=env,
            )
            assert skills_via_app["returncode"] == 0, skills_via_app["stderr"]

            # Observer fault isolation check while attached
            fault_mantle = hermes_cli(["mantle", "ping"], extra_env={"MANTLE_NERVE_FAULT": "1"})
            assert fault_mantle["returncode"] == 0

            # TOOLS.json client verification against live Hermes Heart
            heart_digest = report["heart_sha256"]
            tool_ops = {
                "brief": mantle_client.evidence(heart_dst, heart_digest, {"op": "brief"}),
                "find": mantle_client.evidence(heart_dst, heart_digest, {"op": "find", "term": "plugins"}),
                "show": mantle_client.evidence(heart_dst, heart_digest, {"op": "show", "path": "hermes_cli/plugins.py"}),
                "resolve": mantle_client.evidence(heart_dst, heart_digest, {"op": "resolve", "seq": 1}),
                "page": mantle_client.evidence(heart_dst, heart_digest, {"op": "page", "cut": 0, "after": 0, "limit": 5}),
                "fit": mantle_client.evidence(heart_dst, heart_digest, {"op": "fit", "finding": "unknown", "needed": True}),
                "route": mantle_client.evidence(heart_dst, heart_digest, {"op": "route", "gate": "allow", "work": "create", "one": True, "two": False}),
                "compare": mantle_client.evidence(heart_dst, heart_digest, {"op": "compare", "expected": 5, "result": 5, "face": 5, "action": "b", "receipt": "a"}),
            }
            assert all(v.get("ok") is True and v.get("authority") == "NONE" for v in tool_ops.values())
            assert tool_ops["fit"]["result"]["decision"] == "inspect"
            assert tool_ops["route"]["result"]["decision"] == "HOLD"
            assert tool_ops["compare"]["result"]["judgment"] == "stale"

            # Selective invalidation test (T04): add 1 disposable file, discover, verify cache reuse
            probe_file.write_text("def mantle_probe_fn():\n    return 42\n", encoding="utf-8")
            disc_changed = run_cmd([sys.executable, "-I", str(heart_dst), "discover"], HERMES_DIR, env=env)
            assert disc_changed["returncode"] == 0
            disc_changed_data = json.loads(disc_changed["stdout"])
            assert disc_changed_data["selective_invalidation"]["reinspected_files"] == 1
            assert disc_changed_data["selective_invalidation"]["reused_files"] >= 3700
            probe_file.unlink()
            run_cmd([sys.executable, "-I", str(heart_dst), "discover"], HERMES_DIR, env=env)

            # ------------------------------------------------------------------
            # Phase D: MIND-Offline Hermes BODY Independence, Background Pulse,
            #          Drop-Note Startle Reflex, Compiler Organ Admission & Pseudopod Limb
            # ------------------------------------------------------------------
            off_proc = run_cmd([sys.executable, "-I", str(heart_dst), "mind-state", "--offline"], HERMES_DIR, env=env)
            assert off_proc["returncode"] == 0
            assert json.loads(off_proc["stdout"])["mind_online"] is False

            # Hermes native Face/BODY works 100% independently while MIND is offline
            offline_status = hermes_cli(["status"])
            offline_app_skills = run_cmd(
                [sys.executable, "-I", str(heart_dst), "app", "--sandbox-home", str(iso_home), "skills", "list"],
                HERMES_DIR,
                env=env,
            )
            assert offline_status["returncode"] == 0
            assert offline_app_skills["returncode"] == 0
            pulse_off = run_cmd([sys.executable, "-I", str(heart_dst), "pulse", "--cycles", "2"], HERMES_DIR, env=env)
            assert pulse_off["returncode"] == 0, pulse_off["stderr"]
            pulse_off_data = json.loads(pulse_off["stdout"])
            assert pulse_off_data["cycles"][0]["immunity_ok"] is True
            assert pulse_off_data["cycles"][0]["planning"]["mind_route"] == "HOLD"

            # Drop human NOTE.txt with API key & structured DATA in Hermes NEST
            hermes_secret = "sk-hermes-live-test-key-9876543210"
            note_file.write_text(
                f"OPENROUTER_API_KEY={hermes_secret}\n"
                "DATA: operator_goal=maintain_clean_plugins\n"
                "Hermes AppAI: store this key in Custody and report plugin readiness.\n",
                encoding="utf-8",
            )
            on_proc = run_cmd([sys.executable, "-I", str(heart_dst), "mind-state", "--online"], HERMES_DIR, env=env)
            assert on_proc["returncode"] == 0 and json.loads(on_proc["stdout"])["mind_online"] is True

            pulse_note = run_cmd(
                [sys.executable, "-I", str(heart_dst), "--adapter", str(BROKER_PATH), "--approve", broker_digest, "pulse", "--cycles", "1"],
                HERMES_DIR,
                env=env,
            )
            assert pulse_note["returncode"] == 0, pulse_note["stderr"]
            pulse_note_data = json.loads(pulse_note["stdout"])["cycles"][0]["nest_notes"]
            assert pulse_note_data["startled"] is True
            assert pulse_note_data["events"][0]["action"] == "STARTLE_AND_ANSWERED"

            note_body = note_file.read_text(encoding="utf-8")
            assert "--- [MantleOS MIND Reply" in note_body
            assert "OPENROUTER_API_KEY" in note_body
            assert note_body.count(hermes_secret) == 1  # raw secret never echoed in reply

            # Second pulse must NOT self-startle on MIND reply; clean up NOTE.txt immediately after
            pulse_quiet = run_cmd(
                [sys.executable, "-I", str(heart_dst), "--adapter", str(BROKER_PATH), "--approve", broker_digest, "pulse", "--cycles", "1"],
                HERMES_DIR,
                env=env,
            )
            assert pulse_quiet["returncode"] == 0
            assert json.loads(pulse_quiet["stdout"])["cycles"][0]["nest_notes"]["startled"] is False
            note_file.unlink()

            # Verify zero unsealed secret leak in Hermes TickerDB & confirm Custody Vault holds it
            from contextlib import closing
            import sqlite3
            with closing(sqlite3.connect(str(mantle_dir / "ticker.db"))) as tconn:
                leaks = tconn.execute("SELECT count(*) FROM events WHERE detail LIKE ?", (f"%{hermes_secret}%",)).fetchone()[0]
                assert leaks == 0
                vault_cnt = tconn.execute("SELECT count(*) FROM vault_secrets WHERE key_name='OPENROUTER_API_KEY'").fetchone()[0]
                assert vault_cnt == 1

            # Detach and confirm clean parity
            det_proc = run_cmd([sys.executable, "-I", str(heart_dst), "detach"], HERMES_DIR, env=env)
            assert det_proc["returncode"] == 0
            plugins_detached = hermes_cli(["plugins", "list"])
            assert "mantle-nerve" not in plugins_detached["stdout"]
            help_detached = hermes_cli(["--help"])
            assert help_detached["stdout"] == baseline["help"]["stdout"]

            # NEST-binding check: relocating .mantle outside demos/hermes-agent must be held
            relocated_dir = Path(td) / "relocated_hermes"
            relocated_dir.mkdir()
            shutil.copy2(heart_dst, relocated_dir / "Heart.py")
            shutil.copytree(mantle_dir, relocated_dir / ".mantle")
            reloc_beat = run_cmd([sys.executable, "-I", str(relocated_dir / "Heart.py"), "beat"], relocated_dir, env=env)
            assert reloc_beat["returncode"] != 0 and "bound to its original NEST" in reloc_beat["stderr"]

            # Diplomatic Engram -> TheCompiler Organ Synthesis -> Hermes Organ Admission
            spec_json = Path(td) / "hermes_rate_guard.json"
            spec_json.write_text(
                json.dumps({
                    "anchor_spec": {
                        "name": "hermes_rate_guard",
                        "fields": ["within_budget", "lease_valid"],
                        "domains": [["yes", "no"], ["yes", "no"]],
                        "outputs": ["ALLOW", "HOLD", "DENY"],
                        "rows": [
                            ["yes", "no", "DENY"],
                            ["no", "*", "HOLD"],
                            ["yes", "yes", "ALLOW"],
                        ],
                    },
                    "gate_spec": {"name": "inbox_100_detector", "m": 2, "gates": [[1, 0], [2, 0]], "wires": [0, 3], "out": 4},
                }),
                encoding="utf-8",
            )
            dip_png = Path(td) / "hermes_diplomat.png"
            dip_proc = run_cmd(
                [
                    sys.executable, "-I", str(heart_dst), "diplomat-create",
                    "--mission", "Compile hermes_rate_guard BioSoftware Organ",
                    "--capability", "hermes_rate_guard",
                    "--spec-file", str(spec_json),
                    "--out", str(dip_png),
                ],
                HERMES_DIR,
                env=env,
            )
            assert dip_proc["returncode"] == 0, dip_proc["stderr"]
            dip_info = json.loads(dip_proc["stdout"])
            assert dip_info["aligned_with_parent_primer"] is True

            comp_code = Path(td) / "hermes_compiled_bio.py"
            comp_ret_png = Path(td) / "compiler_return.png"
            comp_proc = run_cmd(
                [
                    sys.executable, "-I", str(COMPILER_SRC), "compile",
                    "--engram", str(dip_png),
                    "--approve", dip_info["sha256"],
                    "--out-code", str(comp_code),
                    "--out-engram", str(comp_ret_png),
                ],
                Path(td),
                env=env,
            )
            assert comp_proc["returncode"] == 0, comp_proc["stderr"]
            comp_res = json.loads(comp_proc["stdout"])
            assert comp_res["compiled"] is True
            assert comp_res["circuit_signature"] == "0001.0201.1001"
            assert comp_res["provenance"]["aligned_with_parent_primer"] is True

            rec_proc = run_cmd(
                [sys.executable, "-I", str(heart_dst), "--approve", comp_res["return_sha256"], "diplomat-reconcile", "--admit-organ", str(comp_ret_png)],
                HERMES_DIR,
                env=env,
            )
            assert rec_proc["returncode"] == 0, rec_proc["stderr"]
            rec_info = json.loads(rec_proc["stdout"])
            assert rec_info["reconciled"] is True
            assert rec_info["organ_admitted"]["tier"] == "THE_COMPILER_ORGAN"
            assert Path(rec_info["organ_admitted"]["organ_path"]).is_file()

            # Layer 0 Genesis Immunity: plan, zero-trust verify, constructive parity.anchor organ & triple-flip repair
            imm_verify = run_cmd([sys.executable, "-I", str(heart_dst), "immunity-verify"], HERMES_DIR, env=env)
            assert imm_verify["returncode"] == 0, imm_verify["stderr"]
            imm_v_data = json.loads(imm_verify["stdout"])
            assert imm_v_data["audit"]["verdict"] == "verified"
            assert imm_v_data["audit"]["authority"] == "NONE"

            p_dip = Path(td) / "hermes_parity_diplomat.png"
            p_dproc = run_cmd(
                [
                    sys.executable, "-I", str(heart_dst), "diplomat-create",
                    "--mission", "Compile constructive parity organ for Hermes",
                    "--capability", "hermes_parity",
                    "--anchor-file", str(ROOT / "anchors" / "parity.anchor"),
                    "--out", str(p_dip),
                ],
                HERMES_DIR,
                env=env,
            )
            assert p_dproc["returncode"] == 0, p_dproc["stderr"]
            p_dinfo = json.loads(p_dproc["stdout"])

            p_code = Path(td) / "hermes_parity.py"
            p_ret = Path(td) / "hermes_parity_return.png"
            p_cproc = run_cmd(
                [
                    sys.executable, "-I", str(COMPILER_SRC), "compile",
                    "--engram", str(p_dip),
                    "--approve", p_dinfo["sha256"],
                    "--shield", "repair3",
                    "--out-code", str(p_code),
                    "--out-engram", str(p_ret),
                ],
                Path(td),
                env=env,
            )
            assert p_cproc["returncode"] == 0, p_cproc["stderr"]
            p_cres = json.loads(p_cproc["stdout"])
            assert p_cres["compiled"] is True and p_cres["immunity_audit"]["verdict"] == "verified"

            p_rec = run_cmd(
                [sys.executable, "-I", str(heart_dst), "--approve", p_cres["return_sha256"], "diplomat-reconcile", "--admit-organ", str(p_ret)],
                HERMES_DIR,
                env=env,
            )
            assert p_rec["returncode"] == 0, p_rec["stderr"]

            imm_plan = run_cmd([sys.executable, "-I", str(heart_dst), "immunity-plan", "--budget", "24", "--deadline", "16"], HERMES_DIR, env=env)
            assert imm_plan["returncode"] == 0, imm_plan["stderr"]
            imm_pdata = json.loads(imm_plan["stdout"])
            assert imm_pdata["audit"]["verdict"] == "verified"
            assert "hermes_parity" in imm_pdata["synced_organs"]

            org_rec = run_cmd(
                [
                    sys.executable, "-I", str(heart_dst), "organ-recover",
                    "--capability", "hermes_parity",
                    "--word", "1011010011",
                    "--signal", "1100011111",
                    "--fault", "triple",
                    "--shield", "repair3",
                ],
                HERMES_DIR,
                env=env,
            )
            assert org_rec["returncode"] == 0, org_rec["stderr"]
            org_rdata = json.loads(org_rec["stdout"])
            assert org_rdata["incorrect"] == [] and org_rdata["final"] == "verified"

            # Direct Anchor Code 2.0 authoring -> AST axiom hygiene -> dual-kernel verification -> triangle sharing check
            hermes_anchor = Path(td) / "hermes_plugin_guard.anchor"
            hermes_anchor.write_text(
                "\n".join([
                    "anchor HermesPluginGuard 2.0",
                    "input plugin_ready yes no",
                    "input grant_active yes no",
                    "states idle",
                    "outputs ALLOW HOLD DENY",
                    "on * no * -> DENY idle",
                    "on * yes no -> HOLD idle",
                    "on * yes yes -> ALLOW idle",
                    "always * no * -> DENY *",
                ]) + "\n",
                encoding="utf-8",
            )
            ha_chk = run_cmd([sys.executable, "-I", str(heart_dst), "anchor-check", "--anchor-file", str(hermes_anchor)], HERMES_DIR, env=env)
            assert ha_chk["returncode"] == 0 and json.loads(ha_chk["stdout"])["valid"] is True
            ha_adm = run_cmd(
                [
                    sys.executable, "-I", str(heart_dst), "anchor-admit",
                    "--capability", "hermes_plugin_guard",
                    "--anchor-file", str(hermes_anchor),
                    "--falsifier", "hermes --help returns exit 0 without touching native command behavior",
                    "--falsifier-cmd", "--help",
                    "--sandbox-home", str(iso_home),
                ],
                HERMES_DIR,
                env=env,
            )
            assert ha_adm["returncode"] == 0, ha_adm["stderr"]
            ha_adata = json.loads(ha_adm["stdout"])
            assert ha_adata["organ"]["axiom_receipt"]["axioms_verified"] is True
            assert ha_adata["falsifier_verified"] is True

            # Deliberation -> Reflex crystallization & cross-provider continuity on Hermes AppAI
            dom_vals = ["0", "1", "2", "3"]
            reflex_spec = Path(td) / "hermes_reflex_add.json"
            reflex_spec.write_text(
                json.dumps({
                    "capability": "hermes_batch_add",
                    "input_domains": {"a": dom_vals, "b": dom_vals},
                    "rivals": {"add": "add", "mul": "mul", "const4": "const4"},
                    "observations": [[["2", "2"], "4"]],
                    "disprove_input": ["2", "3"],
                    "disprove_actual": "5",
                    "host_observations": {f"{a},{b}": str(int(a) + int(b)) for a in dom_vals for b in dom_vals},
                    "falsifier": "hermes --help exits 0 during local reflex crystallization",
                    "mind_per_use": 120,
                    "setup_tokens": 160,
                    "expected_uses": 5,
                }),
                encoding="utf-8",
            )
            cr_proc = run_cmd(
                [sys.executable, "-I", str(heart_dst), "crystallize-reflex", "--spec-file", str(reflex_spec)],
                HERMES_DIR,
                env=env,
            )
            assert cr_proc["returncode"] == 0, cr_proc["stderr"]
            cr_hdata = json.loads(cr_proc["stdout"])
            assert cr_hdata["admitted"] is True and cr_hdata["winner"] == "add"

            oe_proc = run_cmd(
                [sys.executable, "-I", str(heart_dst), "organ-eval", "--capability", "hermes_batch_add", "--args", "2", "3"],
                HERMES_DIR,
                env=env,
            )
            assert oe_proc["returncode"] == 0, oe_proc["stderr"]
            oe_hdata = json.loads(oe_proc["stdout"])
            assert oe_hdata["output"] == "5" and oe_hdata["route"] == "LOCAL" and oe_hdata["tokens_used"] == 0

            broker_alt_digest = sha256(BROKER_ALT_PATH.read_bytes()).hexdigest()
            pvc_proc = run_cmd(
                [
                    sys.executable, "-I", str(heart_dst), "provider-continuity",
                    "--adapter-a", str(BROKER_PATH),
                    "--approve-a", broker_digest,
                    "--adapter-b", str(BROKER_ALT_PATH),
                    "--approve-b", broker_alt_digest,
                ],
                HERMES_DIR,
                env=env,
            )
            assert pvc_proc["returncode"] == 0, pvc_proc["stderr"]
            pvc_hdata = json.loads(pvc_proc["stdout"])
            assert pvc_hdata["verified"] is True and pvc_hdata["primer_identical_across_providers"] is True

            dk_proc = run_cmd(
                [
                    sys.executable, "-I", str(heart_dst), "immunity-verify",
                    "--dual-kernel",
                    "--js-verifier", str(ROOT / "lab" / "verify_immunity.mjs"),
                ],
                HERMES_DIR,
                env=env,
            )
            assert dk_proc["returncode"] == 0, dk_proc["stderr"]
            dk_data = json.loads(dk_proc["stdout"])
            assert dk_data["kernels_verified"] == ["python:genesis.audit", "node:lab/verify_immunity.mjs"]

            # Heart exposes coordination-plan. Measure the three edges separately
            # to avoid rounding an irrational height onto the integer site grid.
            # For a shared binary index, the triangle price is half its perimeter.
            from fractions import Fraction
            edge_reports = []
            uses = 2
            for distance in (10, 12, 14):
                edge_file = Path(td) / f"edge-{distance}.json"
                edge_file.write_text(json.dumps({
                    "sites": {"host": [0, 0], "copy": [distance, 0]},
                    "indices": [dict(stream="reset-1", capability="hermes_parity",
                                     source="host", targets=["copy"], field="state")],
                    "uses": uses, "purpose": "snapshot",
                    "routes": {"LOCAL_REFLEX": {"setup": 0, "per_use": 15}},
                }), encoding="utf-8")
                edge_proc = run_cmd([sys.executable, "-I", str(heart_dst),
                                     "coordination-plan", "--plan-file", str(edge_file)],
                                    HERMES_DIR, env=env)
                assert edge_proc["returncode"] == 0, edge_proc["stderr"]
                edge = json.loads(edge_proc["stdout"])
                assert edge["sources"] == {"hermes_parity": "admitted"}
                assert edge["authority"] == "NONE" and edge["effects"] == []
                assert edge["geometry"]["uses"] == uses
                assert edge["geometry"]["planned_geometric_price"] == distance * uses
                edge_reports.append(edge)
            lengths = [Fraction(e["geometry"]["planned_geometric_price"]) / uses
                       for e in edge_reports]
            price = sum(lengths) / 2
            sh_hdata = {"sharing_cost_per_sync": str(price),
                        "irreducible_overhead": str(price - lengths[0])}
            assert sh_hdata["sharing_cost_per_sync"] == "18" and sh_hdata["irreducible_overhead"] == "8"

            # Price the actual re-admitted policy, using an explicitly synchronized stream.
            plan_file = Path(td) / "tensor-plan.json"
            plan_file.write_text(json.dumps({
                "sites": {"host": [0, 0], "copy": [3, 0], "observer": [0, 4]},
                "indices": [dict(stream="reset-1", capability="hermes_parity", source="host",
                                 targets=["copy", "observer"], field=axis) for axis in ("state", "output")],
                "purpose": "snapshot", "geometric_budget": 6,
                "routes": {"LOCAL_REFLEX": {"setup": 0, "per_use": 15},
                           "PASSIVE_ENGRAM": {"setup": 4, "per_use": 1}},
            }), encoding="utf-8")
            planned = run_cmd([sys.executable, "-I", str(heart_dst), "coordination-plan",
                               "--plan-file", str(plan_file)], HERMES_DIR, env=env)
            assert planned["returncode"] == 0, planned["stderr"]
            plan = json.loads(planned["stdout"])
            assert plan["sources"]["hermes_parity"] == "admitted"
            assert plan["profiles"]["hermes_parity"] == p_cres["transition_tensor"]
            assert plan["geometry"]["planned_geometric_price"] == 6
            assert plan["geometry"]["planned_wire_cost"] == 7
            assert plan["recommended_form"] == "PASSIVE_ENGRAM" and plan["authority"] == "NONE"

            # Active Pseudopod Limb borrowing external MIND cognition & syncing back into Hermes
            pod_remote = Path(td) / "hermes_limb_nest"
            pod_remote.mkdir()
            shutil.copy2(HEART_SRC, pod_remote / "Heart.py")
            assert run_cmd([sys.executable, "-I", str(pod_remote / "Heart.py"), "install"], pod_remote, env=env)["returncode"] == 0
            pod_png = Path(td) / "hermes_limb.png"
            pod_cr = run_cmd(
                [sys.executable, "-I", str(heart_dst), "pseudopod-create", "--target-nest", str(pod_remote), "--task", "Limb check", "--png", str(pod_png)],
                HERMES_DIR,
                env=env,
            )
            assert pod_cr["returncode"] == 0, pod_cr["stderr"]
            pod_id = json.loads(pod_cr["stdout"])["projection_id"]
            assert run_cmd([sys.executable, "-I", str(pod_remote / "Heart.py"), "pseudopod-embody", "--bundle", str(pod_png)], pod_remote, env=env)["returncode"] == 0
            pod_ret_png = Path(td) / "hermes_limb_return.png"
            pod_thk = run_cmd(
                [
                    sys.executable, "-I", str(pod_remote / "Heart.py"),
                    "--adapter", str(BROKER_PATH),
                    "--approve", broker_digest,
                    "pseudopod-think", "--id", pod_id, "--task", "Evaluate Hermes config state", "--out", str(pod_ret_png),
                ],
                pod_remote,
                env=env,
            )
            assert pod_thk["returncode"] == 0, pod_thk["stderr"]
            pod_sync = run_cmd(
                [sys.executable, "-I", str(heart_dst), "pseudopod-sync", "--from-nest", str(pod_remote), "--id", pod_id],
                HERMES_DIR,
                env=env,
            )
            assert pod_sync["returncode"] == 0, pod_sync["stderr"]
            assert json.loads(pod_sync["stdout"])["contiguous_accepted"] == 1

            report["phase_c_verification"] = {
                "plugins_list_shows_mantle_nerve": True,
                "hermes_mantle_status": status_json,
                "beat_ingested_sensory": beat_data["ingested_sensory"],
                "held_out_config_set_verified_on_disk": True,
                "held_out_skills_list_exit": skills_via_app["returncode"],
                "observer_fault_isolated_exit": fault_mantle["returncode"],
                "tools_json_all_8_ops_ok": True,
                "selective_invalidation": disc_changed_data["selective_invalidation"],
                "mind_offline_body_independent": True,
                "mind_offline_pulse_immunity_ok": pulse_off_data["cycles"][0]["immunity_ok"],
                "nest_note_startle_answered_and_key_sealed": True,
                "detach_parity_exact": True,
                "nest_relocation_held": True,
                "diplomat_thecompiler_roundtrip": {
                    "diplomat_id": dip_info["diplomat_id"],
                    "aligned_with_parent_primer": True,
                    "circuit_signature": comp_res["circuit_signature"],
                    "organ_admitted": rec_info["organ_admitted"]["organ_id"],
                    "reconciled": rec_info["reconciled"],
                },
                "genesis_immunity": {
                    "genesis_core_sha256": report["phase_b_autonomize"]["genesis_core_sha256"],
                    "initial_audit_verdict": imm_v_data["audit"]["verdict"],
                    "portfolio_allocation": imm_pdata["allocation"],
                    "hermes_parity_circuit_sig": p_cres["circuit_signature"],
                    "triple_flip_recover_incorrect": org_rdata["incorrect"],
                    "triple_flip_recover_final": org_rdata["final"],
                },
                "unified_stack": {
                    "authored_organ_id": ha_adata["organ"]["organ_id"],
                    "axiom_hygiene_verified": ha_adata["organ"]["axiom_receipt"]["axioms_verified"],
                    "falsifier_verified": ha_adata["falsifier_verified"],
                    "crystallized_reflex_winner": cr_hdata["winner"],
                    "crystallized_reflex_organ_id": cr_hdata["organ_id"],
                    "provider_continuity_verified": pvc_hdata["verified"],
                    "kernels_verified": dk_data["kernels_verified"],
                    "triangle_sharing_cost": sh_hdata["sharing_cost_per_sync"],
                    "triangle_measurement": dict(sh_hdata, method="half-perimeter of measured binary edges", edges=edge_reports),
                    "coordination_plan": plan,
                    "fragility_sunflowers_count": len(imm_pdata.get("fragility_sunflowers", [])),
                },
                "pseudopod_limb_cognition_synced": True,
            }
    finally:
        for p in (heart_dst, probe_file, note_file):
            if p.exists():
                p.unlink()
        if mantle_dir.exists():
            shutil.rmtree(mantle_dir)

    git_after = run_cmd(["git", "status", "--porcelain"], HERMES_DIR)["stdout"].strip()
    assert git_after == "", f"Repo left dirty after cleanup: {git_after}"
    report["repo_unmodified_git_clean"] = True

    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(portable_report(report), encoding="utf-8")
    print(f"HERMES DEMO PASS | commit={git_rev[:10]} S={report['phase_b_autonomize']['discovery']['S']} "
          f"M={report['phase_b_autonomize']['discovery']['M']} G={report['phase_b_autonomize']['discovery']['G']} "
          f"sensory={report['phase_c_verification']['beat_ingested_sensory']} "
          f"reused={report['phase_c_verification']['selective_invalidation']['reused_files']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
