"""Runtime, CLI, TOOLS.json protocol, broker, and PNG Engram tests."""
from __future__ import annotations

from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
HEART_SRC = ROOT / "runtime" / "Heart.py"
COMPILER_SRC = ROOT / "runtime" / "TheCompiler.py"
BROKER_LOCAL = ROOT / "adapters" / "broker_local.py"
BROKER_ALT = ROOT / "adapters" / "broker_alt.py"
TOOLS_JSON = ROOT / "protocol" / "TOOLS.json"

sys.path.insert(0, str(ROOT / "protocol"))
import client as mantle_client  # noqa: E402

sys.path.insert(0, str(ROOT / "runtime"))
import Heart as heart_mod  # noqa: E402


def run_heart(nest: Path, args: list[str], stdin_text: str | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    merged_env = dict(os.environ)
    merged_env["PYTHONUTF8"] = "1"
    merged_env["PYTHONIOENCODING"] = "utf-8"
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, "-I", str(nest / "Heart.py"), *args],
        cwd=str(nest),
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=merged_env,
        timeout=30,
    )


class TestRuntimeAndProtocol(unittest.TestCase):
    def test_math_commands(self):
        with tempfile.TemporaryDirectory() as td:
            nest = Path(td) / "calc"
            shutil.copytree(ROOT / "hosts" / "calculator_app", nest)
            shutil.copy2(HEART_SRC, nest / "Heart.py")

            def run(*args):
                result = run_heart(nest, list(args))
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)

            run("install")
            rule = nest / "six.anchor"
            lines = ["anchor Six 2.0", "input x 0 1", "states a b c d e f",
                     "outputs 0 1", "budget 2 any", "supply high"]
            for i, st in enumerate("abcdef"):
                lines += [f"on {st} 0 -> {i%2} {st}", f"on {st} 1 -> {1-i%2} {'bcdefa'[i]}"]
            rule.write_text("\n".join(lines), encoding="utf-8")
            mini = run("anchor-minimize", "--anchor-file", str(rule), "--out", "min.anchor")
            self.assertEqual(mini["minimal_states"], 2)
            self.assertEqual((nest / "min.anchor").read_text(), mini["minimized_source"])
            report = run("anchor-check", "--anchor-file", str(rule))
            self.assertTrue(report["semantics"]["semantically_sound"])
            self.assertEqual(report["minimization"]["minimal_states"], 2)
            admit = ["anchor-admit", "--capability", "six", "--anchor-file", str(rule),
                     "--falsifier", "Parity must toggle on high", "--strict-semantics", "--auto-minimize"]
            self.assertEqual(run(*admit)["admitted_states"], 2)
            compiled = subprocess.run([sys.executable, "-I", str(COMPILER_SRC), "compile",
                                       "--anchor", str(rule), "--auto-minimize", "--out-code", "out.py"],
                                      cwd=nest, capture_output=True, text=True, timeout=30)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            self.assertEqual(json.loads(compiled.stdout)["anchor_summary"]["binary_states"], 2)
            rule.write_text("anchor Fake 2.0\ninput x 0 1\nstates a b\noutputs 0 1\n"
                            "on * * -> 0 a\nalways b * -> 0 a\n", encoding="utf-8")
            self.assertIn("Strict semantics refused", run_heart(nest, admit).stderr)

            spec = nest / "traces.json"
            corpus = {}
            for i in range(16):
                word = format(i, "04b")
                corpus[word] = "".join(str(word[:j].count("1") % 2) for j in range(1, 5))
            settings = dict(capability="learned_parity", traces=corpus, falsifier="11 must emit 10")
            spec.write_text(json.dumps(dict(settings, setup_tokens=9999)), encoding="utf-8")
            self.assertFalse(run("learn-stateful-reflex", "--spec-file", str(spec))["admitted"])
            spec.write_text(json.dumps(settings), encoding="utf-8")
            learned = run("learn-stateful-reflex", "--spec-file", str(spec))
            self.assertTrue(learned["admitted"])
            self.assertEqual(learned["learning"]["states_learned"], 2)
            cut = run("replay-cut", "--capability", "learned_parity", "--word", "1011", "--tick", "3")
            self.assertEqual(cut["output_at_tick"], 0)
            verified = run("replay-cut", "--seq", "1")
            self.assertTrue(verified["verified"])
            self.assertEqual(verified["record_hash"], verified["checkpoints"]["1"])
            result = run("organ-recover", "--capability", "inbox", "--word", "0000000",
                         "--signal", "0111111", "--fault", "double", "--shield", "detect", "--list-decode")
            self.assertEqual(result["held"], [1])
            self.assertEqual(result["incorrect"], [])
            self.assertEqual(run("immunity-plan", "--petals", "4")["sunflower_saturation"]["petals"], 4)
            ticker = heart_mod.Heart(nest).ticker
            with ticker._conn() as conn, conn:
                conn.execute("UPDATE events SET detail='changed' WHERE seq=1")
            with self.assertRaises(heart_mod.JournalCorruptionError):
                ticker.verify_cut_sqrt(1)

    def test_split_tool_schemas_matches_eight_ops(self) -> None:
        schema = json.loads(TOOLS_JSON.read_text(encoding="utf-8"))
        branches = mantle_client.split_tool_schemas(schema)
        self.assertEqual(len(branches), 8)
        ops = {b["op"] for b in branches}
        self.assertEqual(ops, {"brief", "find", "show", "resolve", "page", "fit", "route", "compare"})

    def test_tool_client_tamper_size_and_all_ops(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            nest = Path(td) / "calc"
            shutil.copytree(ROOT / "hosts" / "calculator_app", nest)
            heart_dst = nest / "Heart.py"
            shutil.copy2(HEART_SRC, heart_dst)
            digest = sha256(heart_dst.read_bytes()).hexdigest()

            self.assertEqual(run_heart(nest, ["install"]).returncode, 0)

            # Tamper check
            bad = mantle_client.evidence(heart_dst, "0" * 64, {"op": "brief"})
            self.assertFalse(bad["ok"])
            self.assertEqual(bad["status"], "hold")
            self.assertEqual(bad["reason"], "heart_digest_mismatch")

            # Oversize check
            big = mantle_client.evidence(heart_dst, digest, {"op": "find", "term": "x" * 9000})
            self.assertFalse(big["ok"])
            self.assertEqual(big["reason"], "request_too_large")

            # Valid queries
            r_brief = mantle_client.evidence(heart_dst, digest, {"op": "brief"})
            self.assertTrue(r_brief["ok"])
            self.assertEqual(r_brief["authority"], "NONE")

            r_find = mantle_client.evidence(heart_dst, digest, {"op": "find", "term": "run"})
            self.assertTrue(r_find["ok"])
            self.assertGreaterEqual(r_find["result"]["count"], 1)

            r_show = mantle_client.evidence(heart_dst, digest, {"op": "show", "path": "app.py"})
            self.assertTrue(r_show["result"]["found"])

            r_res = mantle_client.evidence(heart_dst, digest, {"op": "resolve", "seq": 1})
            self.assertEqual(r_res["result"]["seq"], 1)

            r_fit = mantle_client.evidence(heart_dst, digest, {"op": "fit", "finding": "unknown", "needed": True})
            self.assertEqual(r_fit["result"]["decision"], "inspect")

            r_route = mantle_client.evidence(heart_dst, digest, {"op": "route", "gate": "allow", "work": "create", "one": True, "two": False})
            self.assertEqual(r_route["result"]["decision"], "HOLD")

            r_cmp = mantle_client.evidence(heart_dst, digest, {"op": "compare", "expected": 5, "result": 5, "face": 5, "action": "b", "receipt": "a"})
            self.assertEqual(r_cmp["result"]["judgment"], "stale")

    def test_autonomize_across_all_three_reference_hosts(self) -> None:
        broker_digest = sha256(BROKER_LOCAL.read_bytes()).hexdigest()
        for host_name in ("calculator_app", "editor_app", "biosoftware_inbox"):
            with self.subTest(host=host_name):
                with tempfile.TemporaryDirectory() as td:
                    nest = Path(td) / host_name
                    shutil.copytree(ROOT / "hosts" / host_name, nest)
                    shutil.copy2(HEART_SRC, nest / "Heart.py")
                    proc = run_heart(
                        nest,
                        ["--adapter", str(BROKER_LOCAL), "--approve", broker_digest, "autonomize"],
                    )
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    rep = json.loads(proc.stdout)
                    self.assertTrue(rep["appai_created"])
                    self.assertTrue(rep["challenge"]["passed"])
                    self.assertTrue(rep["birth"]["activated"])
                    self.assertTrue((nest / ".mantle" / "face.md").is_file())
                    self.assertTrue((nest / ".mantle" / "context.json").is_file())

    def test_png_engram_roundtrip_and_body_key_custody(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            src_nest = Path(td) / "src"
            dst_nest = Path(td) / "dst"
            shutil.copytree(ROOT / "hosts" / "editor_app", src_nest)
            shutil.copytree(ROOT / "hosts" / "calculator_app", dst_nest)
            shutil.copy2(HEART_SRC, src_nest / "Heart.py")
            shutil.copy2(HEART_SRC, dst_nest / "Heart.py")

            self.assertEqual(run_heart(src_nest, ["install"]).returncode, 0)
            self.assertEqual(run_heart(dst_nest, ["install"]).returncode, 0)

            note_file = src_nest / "n1.json"
            note_file.write_text(
                json.dumps({"id": "n-1", "subject": "draft", "type": "note", "text": "spruce.txt", "previous": 0}),
                encoding="utf-8",
            )
            r_rec = run_heart(src_nest, ["record", str(note_file)])
            self.assertEqual(r_rec.returncode, 0, r_rec.stderr)
            seq1 = json.loads(r_rec.stdout)["seq"]

            png_path = Path(td) / "engram.png"
            r_exp = run_heart(src_nest, ["export", "--png", str(png_path), str(seq1)])
            self.assertEqual(r_exp.returncode, 0, r_exp.stderr)
            png_digest = json.loads(r_exp.stdout)["sha256"]
            self.assertTrue(png_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

            r_adm = run_heart(dst_nest, ["--approve", png_digest, "admit", str(png_path)])
            self.assertEqual(r_adm.returncode, 0, r_adm.stderr)
            admitted = json.loads(r_adm.stdout)
            self.assertEqual(admitted["authority_transferred"], "NONE")
            lseq = admitted["results"][0]["local_seq"]

            r_for = run_heart(dst_nest, ["foreign", str(lseq)])
            self.assertEqual(r_for.returncode, 0)
            self.assertEqual(json.loads(r_for.stdout)["detail"], "spruce.txt")

            # Body Key custody passphrase isolation
            h = heart_mod.Heart(src_nest)
            h.challenge()
            b = h.activate(owner="ed", persona="Preserve newlines", passphrase="correct-horse-battery")
            self.assertTrue(b["activated"])
            sealed = h.custody.seal_secret("sensitive-token", passphrase="correct-horse-battery")
            self.assertEqual(h.custody.unseal_secret(sealed, passphrase="correct-horse-battery"), "sensitive-token")
            with self.assertRaises(heart_mod.CustodyError):
                h.custody.unseal_secret(sealed, passphrase="wrong-password")

    def test_three_tier_reuse_vs_need_only_organ_growth(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            nest = Path(td) / "calc"
            shutil.copytree(ROOT / "hosts" / "calculator_app", nest)
            shutil.copy2(HEART_SRC, nest / "Heart.py")
            h = heart_mod.Heart(nest)
            h.install()

            # Covered by BODY, NEST, and ECOSYSTEM -> reuse, zero organ files built
            r_body = h.resolve_or_grow_organ("cli_surface", needed=True)
            r_nest = h.resolve_or_grow_organ("python_runtime", needed=True)
            r_eco = h.resolve_or_grow_organ("sqlite_storage", needed=True)
            self.assertEqual((r_body["tier"], r_body["organ_built"], r_body["decision"]), ("BODY", False, "reuse"))
            self.assertEqual((r_nest["tier"], r_nest["organ_built"], r_nest["decision"]), ("NEST", False, "reuse"))
            self.assertEqual((r_eco["tier"], r_eco["organ_built"], r_eco["decision"]), ("ECOSYSTEM", False, "reuse"))

            # Absent + not needed -> stop, zero organ built
            r_stop = h.resolve_or_grow_organ("unneeded_cap", needed=False)
            self.assertEqual((r_stop["decision"], r_stop["organ_built"]), ("stop", False))

            # Absent across all 3 + needed -> synthesize, self-test, and admit Organ
            r_grow = h.resolve_or_grow_organ("freshness_reconciler", needed=True)
            self.assertEqual((r_grow["tier"], r_grow["organ_built"], r_grow["decision"]), ("GROWN_ORGAN", True, "propose"))
            self.assertTrue(Path(r_grow["organ_path"]).is_file())

            # Second resolution of same capability now reuses the BODY's admitted Organ!
            r_reused = h.resolve_or_grow_organ("freshness_reconciler", needed=True)
            self.assertEqual((r_reused["tier"], r_reused["organ_built"]), ("BODY", False))

    def test_appai_nest_binding_and_requalification(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            nest_a = Path(td) / "nest_a"
            nest_b = Path(td) / "nest_b"
            shutil.copytree(ROOT / "hosts" / "calculator_app", nest_a)
            shutil.copy2(HEART_SRC, nest_a / "Heart.py")
            self.assertEqual(run_heart(nest_a, ["autonomize"]).returncode, 0)

            # Relocate whole directory to nest_b without requalifying
            shutil.copytree(nest_a, nest_b)
            st_proc = run_heart(nest_b, ["nest-status"])
            self.assertEqual(st_proc.returncode, 0)
            self.assertEqual(json.loads(st_proc.stdout)["status"], "RELOCATED_HOLD")

            # Execution holds until requalify-nest runs
            beat_hold = run_heart(nest_b, ["beat"])
            self.assertNotEqual(beat_hold.returncode, 0)
            self.assertIn("bound to its original NEST", beat_hold.stderr)

            rq_proc = run_heart(nest_b, ["requalify-nest"])
            self.assertEqual(rq_proc.returncode, 0, rq_proc.stderr)
            self.assertTrue(json.loads(rq_proc.stdout)["requalified"])
            self.assertEqual(run_heart(nest_b, ["beat"]).returncode, 0)

    def test_diplomatic_engram_and_the_compiler_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            nest = Path(td) / "ed"
            shutil.copytree(ROOT / "hosts" / "editor_app", nest)
            shutil.copy2(HEART_SRC, nest / "Heart.py")
            self.assertEqual(run_heart(nest, ["autonomize"]).returncode, 0)

            dip_png = Path(td) / "diplomat.png"
            d_proc = run_heart(
                nest,
                ["diplomat-create", "--mission", "Compile BioSoftware policy", "--out", str(dip_png)],
            )
            self.assertEqual(d_proc.returncode, 0, d_proc.stderr)
            d_info = json.loads(d_proc.stdout)
            self.assertTrue(d_info["aligned_with_parent_primer"])
            self.assertTrue(dip_png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

            out_code = Path(td) / "compiled.py"
            ret_png = Path(td) / "return.png"
            c_proc = subprocess.run(
                [
                    sys.executable, "-I", str(COMPILER_SRC), "compile",
                    "--engram", str(dip_png),
                    "--approve", d_info["sha256"],
                    "--out-code", str(out_code),
                    "--out-engram", str(ret_png),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertEqual(c_proc.returncode, 0, c_proc.stderr)
            c_info = json.loads(c_proc.stdout)
            self.assertTrue(c_info["compiled"])
            self.assertEqual(c_info["circuit_signature"], "0001.0201.1001")
            self.assertTrue(c_info["self_test"]["verified"])

            rec_proc = run_heart(nest, ["--approve", c_info["return_sha256"], "diplomat-reconcile", str(ret_png)])
            self.assertEqual(rec_proc.returncode, 0, rec_proc.stderr)
            self.assertTrue(json.loads(rec_proc.stdout)["reconciled"])

    def test_unified_engram_and_pseudopod_borrowing_external_cognition(self) -> None:
        broker_digest = sha256(BROKER_LOCAL.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as td:
            parent = Path(td) / "parent_ed"
            remote = Path(td) / "remote_calc"
            shutil.copytree(ROOT / "hosts" / "editor_app", parent)
            shutil.copytree(ROOT / "hosts" / "calculator_app", remote)
            shutil.copy2(HEART_SRC, parent / "Heart.py")
            shutil.copy2(HEART_SRC, remote / "Heart.py")

            self.assertEqual(run_heart(parent, ["autonomize"]).returncode, 0)
            self.assertEqual(run_heart(remote, ["install"]).returncode, 0)

            pod_png = Path(td) / "limb.png"
            p_create = run_heart(
                parent,
                ["pseudopod-create", "--target-nest", str(remote), "--task", "Limb external analysis", "--budget", "500", "--png", str(pod_png)],
            )
            self.assertEqual(p_create.returncode, 0, p_create.stderr)
            pod_info = json.loads(p_create.stdout)
            pid = pod_info["projection_id"]

            # Unified envelope check
            env_obj = heart_mod.decode_engram_png(pod_png.read_bytes())
            self.assertEqual(env_obj["format"], "mantle-engram-v1")
            self.assertFalse(env_obj["body_key_included"])
            self.assertFalse(env_obj["nest_dependencies_included"])

            p_emb = run_heart(remote, ["pseudopod-embody", "--bundle", str(pod_png)])
            self.assertEqual(p_emb.returncode, 0, p_emb.stderr)
            self.assertFalse(json.loads(p_emb.stdout)["new_birth"])

            # Two intention-driven limb calls borrowing external MIND cognition under parent PRIMER
            limb_ret = Path(td) / "limb_return.png"
            for idx in (1, 2):
                p_thk = run_heart(
                    remote,
                    [
                        "--adapter", str(BROKER_LOCAL),
                        "--approve", broker_digest,
                        "pseudopod-think",
                        "--id", pid,
                        "--task", f"Check limb subtask {idx}",
                        "--out", str(limb_ret),
                    ],
                )
                self.assertEqual(p_thk.returncode, 0, p_thk.stderr)
                thk_data = json.loads(p_thk.stdout)
                self.assertTrue(thk_data["primer_first"])
                self.assertEqual(thk_data["authority"], "NONE")
                self.assertEqual(thk_data["proj_seq"], idx)

            out_env = heart_mod.decode_engram_png(limb_ret.read_bytes())
            self.assertEqual(len(out_env["observations"]), 2)

            p_sync = run_heart(parent, ["pseudopod-sync", "--from-nest", str(remote), "--id", pid])
            self.assertEqual(p_sync.returncode, 0, p_sync.stderr)
            sync_data = json.loads(p_sync.stdout)
            self.assertEqual(sync_data["contiguous_accepted"], 2)

    def test_organ_biosoftware_unification_and_compiler_organ_admission(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            nest = Path(td) / "ed_bio"
            shutil.copytree(ROOT / "hosts" / "editor_app", nest)
            shutil.copy2(HEART_SRC, nest / "Heart.py")
            auto_proc = run_heart(nest, ["autonomize"])
            self.assertEqual(auto_proc.returncode, 0, auto_proc.stderr)
            auto_data = json.loads(auto_proc.stdout)
            caps = {c["capability"]: c for c in auto_data["capability_resolution"]}
            self.assertTrue(caps["freshness_reconciler"]["biosoftware_verified"])
            self.assertTrue(caps["startle_reflex_gate"]["biosoftware_verified"])
            self.assertNotIn("diplomatic_engram_emitter", caps)

            # Dispatch custom BioSoftware organ spec via Diplomatic Engram to TheCompiler, then admit
            spec_file = Path(td) / "guard_spec.json"
            spec_file.write_text(
                json.dumps({
                    "anchor_spec": {
                        "name": "custom_rate_guard",
                        "fields": ["within_budget", "lease_valid"],
                        "domains": [["yes", "no"], ["yes", "no"]],
                        "outputs": ["ALLOW", "HOLD", "DENY"],
                        "rows": [
                            ["yes", "no", "DENY"],
                            ["no", "*", "HOLD"],
                            ["yes", "yes", "ALLOW"],
                        ],
                    },
                    "gate_spec": {
                        "name": "rate_pulse_gate",
                        "m": 2,
                        "gates": [[1, 0], [2, 0]],
                        "wires": [0, 3],
                        "out": 4,
                    },
                }),
                encoding="utf-8",
            )
            dip_png = Path(td) / "organ_req.png"
            d_proc = run_heart(
                nest,
                [
                    "diplomat-create",
                    "--mission", "Compile custom_rate_guard BioSoftware organ",
                    "--capability", "custom_rate_guard",
                    "--spec-file", str(spec_file),
                    "--out", str(dip_png),
                ],
            )
            self.assertEqual(d_proc.returncode, 0, d_proc.stderr)
            d_info = json.loads(d_proc.stdout)

            ret_png = Path(td) / "organ_return.png"
            c_proc = subprocess.run(
                [
                    sys.executable, "-I", str(COMPILER_SRC), "compile",
                    "--engram", str(dip_png),
                    "--approve", d_info["sha256"],
                    "--out-engram", str(ret_png),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertEqual(c_proc.returncode, 0, c_proc.stderr)
            c_info = json.loads(c_proc.stdout)

            rec_proc = run_heart(
                nest,
                ["--approve", c_info["return_sha256"], "diplomat-reconcile", "--admit-organ", str(ret_png)],
            )
            self.assertEqual(rec_proc.returncode, 0, rec_proc.stderr)
            rec_data = json.loads(rec_proc.stdout)
            self.assertTrue(rec_data["reconciled"])
            self.assertEqual(rec_data["organ_admitted"]["tier"], "THE_COMPILER_ORGAN")
            self.assertTrue(Path(rec_data["organ_admitted"]["organ_path"]).is_file())

            # Resolving custom_rate_guard now reuses BODY without rebuilding
            r_proc = run_heart(nest, ["resolve-organ", "--capability", "custom_rate_guard", "--needed", "1"])
            self.assertEqual(r_proc.returncode, 0, r_proc.stderr)
            r_data = json.loads(r_proc.stdout)
            self.assertEqual((r_data["tier"], r_data["organ_built"], r_data["decision"]), ("BODY", False, "reuse"))

    def test_agentic_substrate_economy_minimal_vs_agentic_host(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            min_nest = Path(td) / "minimal"
            ag_nest = Path(td) / "agentic"
            shutil.copytree(ROOT / "hosts" / "calculator_app", min_nest)
            shutil.copy2(HEART_SRC, min_nest / "Heart.py")

            ag_nest.mkdir()
            (ag_nest / "pyproject.toml").write_text(
                '[project]\nname = "agentic-substrate"\nversion = "0.1.0"\n[project.scripts]\nagcli = "ag_main:main"\n',
                encoding="utf-8",
            )
            (ag_nest / "ag_main.py").write_text(
                """import argparse
try:
    import openai
except ImportError:
    openai = None

def register_tool(name):
    return name

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("status")
    args = p.parse_args()
    print("agentic-ok")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
""",
                encoding="utf-8",
            )
            (ag_nest / "plugins_mod.py").write_text(
                """def setup(ctx):
    ctx.register_command("ping", lambda: "pong")
""",
                encoding="utf-8",
            )
            shutil.copy2(HEART_SRC, ag_nest / "Heart.py")

            r_min = run_heart(min_nest, ["autonomize"])
            self.assertEqual(r_min.returncode, 0, r_min.stderr)
            d_min = {c["capability"]: c for c in json.loads(r_min.stdout)["capability_resolution"]}
            self.assertTrue(d_min["extension_hook"]["organ_built"])
            self.assertTrue(d_min["tool_registry"]["organ_built"])
            self.assertTrue(d_min["cognition_transport"]["organ_built"])

            r_ag = run_heart(ag_nest, ["autonomize"])
            self.assertEqual(r_ag.returncode, 0, r_ag.stderr)
            ag_out = json.loads(r_ag.stdout)
            d_ag = {c["capability"]: c for c in ag_out["capability_resolution"]}
            self.assertEqual((d_ag["extension_hook"]["tier"], d_ag["extension_hook"]["organ_built"]), ("BODY", False))
            self.assertEqual((d_ag["tool_registry"]["tier"], d_ag["tool_registry"]["organ_built"]), ("BODY", False))
            self.assertEqual((d_ag["cognition_transport"]["tier"], d_ag["cognition_transport"]["organ_built"]), ("BODY", False))
            self.assertEqual(ag_out["substrate_economy"]["agentic_substrate_ratio"], 1.0)

    def test_mind_offline_independence_and_thecompiler_nest_drop_note_startle(self) -> None:
        broker_digest = sha256(BROKER_LOCAL.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as td:
            nest = Path(td) / "compiler_host"
            shutil.copytree(ROOT / "hosts" / "biosoftware_inbox", nest)
            shutil.copy2(HEART_SRC, nest / "Heart.py")
            shutil.copy2(COMPILER_SRC, nest / "TheCompiler.py")

            self.assertEqual(run_heart(nest, ["autonomize"]).returncode, 0)
            off_proc = run_heart(nest, ["mind-state", "--offline"])
            self.assertEqual(off_proc.returncode, 0)
            self.assertFalse(json.loads(off_proc.stdout)["mind_online"])

            # BODY remains completely operational even when MIND is offline
            app_proc = run_heart(nest, ["app", "--", "--stream", "100"])
            self.assertEqual(app_proc.returncode, 0, app_proc.stderr)
            app_out = json.loads(app_proc.stdout)
            self.assertEqual(app_out["returncode"], 0)
            pulse_quiet = run_heart(nest, ["pulse", "--cycles", "2"])
            self.assertEqual(pulse_quiet.returncode, 0, pulse_quiet.stderr)
            pq = json.loads(pulse_quiet.stdout)
            self.assertTrue(pq["cycles"][0]["immunity_ok"])
            self.assertEqual(pq["cycles"][0]["planning"]["mind_route"], "HOLD")

            # Human leaves TO_COMPILER.txt in NEST containing API key + structured DATA + question while MIND is offline
            note_file = nest / "TO_COMPILER.txt"
            secret_val = "sk-compiler-secret-123456789012"
            note_file.write_text(
                f"OPENROUTER_API_KEY={secret_val}\n"
                "DATA: mode=strict_anchor\n"
                "Hello TheCompiler, please use strict anchor mode and confirm key custody.\n",
                encoding="utf-8",
            )

            # Startle beat fires while MIND offline: seals key in Custody, records BODY instruction, holds duty
            p_off = run_heart(nest, ["pulse", "--cycles", "1"])
            self.assertEqual(p_off.returncode, 0, p_off.stderr)
            off_ev = json.loads(p_off.stdout)["cycles"][0]["nest_notes"]
            self.assertTrue(off_ev["startled"])
            self.assertEqual(off_ev["events"][0]["action"], "STARTLE_HELD_DUTY")

            h = heart_mod.Heart(nest)
            self.assertEqual(h.unseal_vault_secret("OPENROUTER_API_KEY"), secret_val)

            # Verify zero unsealed secret leak in events or context
            self.assertNotIn(secret_val, (nest / ".mantle" / "context.json").read_text(encoding="utf-8"))
            with h.ticker._conn() as conn:
                leaks = conn.execute("SELECT count(*) FROM events WHERE detail LIKE ?", (f"%{secret_val}%",)).fetchone()[0]
                self.assertEqual(leaks, 0)

            # Second offline pulse must not re-startle on already-sensed note
            p_off2 = run_heart(nest, ["pulse", "--cycles", "1"])
            self.assertFalse(json.loads(p_off2.stdout)["cycles"][0]["nest_notes"]["startled"])

            # Bring MIND online -> pending duty answered & appended directly to TO_COMPILER.txt
            self.assertTrue(json.loads(run_heart(nest, ["mind-state", "--online"]).stdout)["mind_online"])
            p_on = run_heart(nest, ["--adapter", str(BROKER_LOCAL), "--approve", broker_digest, "pulse", "--cycles", "1"])
            self.assertEqual(p_on.returncode, 0, p_on.stderr)
            on_ev = json.loads(p_on.stdout)["cycles"][0]["nest_notes"]
            self.assertEqual(on_ev["events"][0]["action"], "STARTLE_AND_ANSWERED")

            note_after = note_file.read_text(encoding="utf-8")
            self.assertIn("--- [MantleOS MIND Reply", note_after)
            self.assertIn("OPENROUTER_API_KEY", note_after)
            self.assertEqual(note_after.count(secret_val), 1)  # only original human line, never echoed in reply

            # Following pulse after MIND reply must NOT self-startle
            p_after = run_heart(nest, ["--adapter", str(BROKER_LOCAL), "--approve", broker_digest, "pulse", "--cycles", "1"])
            after_notes = json.loads(p_after.stdout)["cycles"][0]["nest_notes"]
            self.assertFalse(after_notes["startled"])
            self.assertEqual(after_notes["events"], [])

    def test_constructive_anchor_immunity_portfolio_and_continuity_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            nest = Path(td) / "ed_immunity"
            shutil.copytree(ROOT / "hosts" / "editor_app", nest)
            shutil.copy2(HEART_SRC, nest / "Heart.py")

            auto_proc = run_heart(nest, ["autonomize"])
            self.assertEqual(auto_proc.returncode, 0, auto_proc.stderr)
            auto_data = json.loads(auto_proc.stdout)
            self.assertEqual(auto_data["genesis_core_sha256"], heart_mod.GENESIS_CORE_SHA256)
            self.assertEqual(auto_data["immunity"]["audit"]["verdict"], "verified")

            # Verify emitted immunity certificate independently
            ver_proc = run_heart(nest, ["immunity-verify"])
            self.assertEqual(ver_proc.returncode, 0, ver_proc.stderr)
            ver_data = json.loads(ver_proc.stdout)
            self.assertEqual(ver_data["audit"]["verdict"], "verified")
            self.assertEqual(ver_data["audit"]["authority"], "NONE")

            # Constructive .anchor synthesis via TheCompiler (zero gate_spec!)
            dip_png = Path(td) / "parity_diplomat.png"
            d_proc = run_heart(
                nest,
                [
                    "diplomat-create",
                    "--mission", "Construct parity organ purely from parity.anchor",
                    "--capability", "parity_organ",
                    "--anchor-file", str(ROOT / "anchors" / "parity.anchor"),
                    "--out", str(dip_png),
                ],
            )
            self.assertEqual(d_proc.returncode, 0, d_proc.stderr)
            d_info = json.loads(d_proc.stdout)

            out_code = Path(td) / "parity_organ.py"
            ret_json = Path(td) / "parity_return.json"
            c_proc = subprocess.run(
                [
                    sys.executable, "-I", str(COMPILER_SRC), "compile",
                    "--engram", str(dip_png),
                    "--approve", d_info["sha256"],
                    "--shield", "repair3",
                    "--out-code", str(out_code),
                    "--out-engram", str(ret_json),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertEqual(c_proc.returncode, 0, c_proc.stderr)
            c_info = json.loads(c_proc.stdout)
            self.assertTrue(c_info["compiled"])
            self.assertEqual(c_info["shield"], "repair3")
            self.assertEqual(c_info["immunity_audit"]["verdict"], "verified")

            # Tampered Return Engram immunity certificate must be refused on admission
            tampered_ret = Path(td) / "parity_return_tampered.json"
            tampered_obj = json.loads(ret_json.read_text(encoding="utf-8"))
            tampered_obj["tissue"]["immunity_certificate"]["allocation"]["score"] += 1
            tampered_raw = json.dumps(tampered_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
            tampered_ret.write_bytes(tampered_raw)
            tampered_sha = sha256(tampered_raw).hexdigest()
            bad_rec = run_heart(nest, ["--approve", tampered_sha, "diplomat-reconcile", "--admit-organ", str(tampered_ret)])
            self.assertNotEqual(bad_rec.returncode, 0)
            self.assertIn("Immunity", bad_rec.stderr)

            # Valid Return Engram admits organ + checkpoint metadata cleanly
            good_rec = run_heart(nest, ["--approve", c_info["return_sha256"], "diplomat-reconcile", "--admit-organ", str(ret_json)])
            self.assertEqual(good_rec.returncode, 0, good_rec.stderr)
            self.assertTrue(json.loads(good_rec.stdout)["organ_admitted"]["organ_id"].startswith("organ-parity_organ-"))

            # Portfolio planning syncs optimal shield allocation into parity_organ & verifies cleanly
            plan_proc = run_heart(nest, ["immunity-plan", "--budget", "24", "--deadline", "16"])
            self.assertEqual(plan_proc.returncode, 0, plan_proc.stderr)
            plan_data = json.loads(plan_proc.stdout)
            self.assertEqual(plan_data["audit"]["verdict"], "verified")
            self.assertIn("parity_organ", plan_data["synced_organs"])

            # Triple-bit-flip checkpoint repair across MIND outage via Heart.organ-recover
            rec_proc = run_heart(
                nest,
                [
                    "organ-recover",
                    "--capability", "parity_organ",
                    "--word", "1011001110",
                    "--signal", "1100011111",
                    "--fault", "triple",
                    "--shield", "repair3",
                ],
            )
            self.assertEqual(rec_proc.returncode, 0, rec_proc.stderr)
            rec_out = json.loads(rec_proc.stdout)
            self.assertEqual(rec_out["incorrect"], [])
            self.assertEqual(rec_out["final"], "verified")
            self.assertEqual(rec_out["settled"], rec_out["expected"])

            # Tampering on-disk .mantle/immunity_certificate.json triggers verify failure & pulse Pain
            cert_file = nest / ".mantle" / "immunity_certificate.json"
            cert_obj = json.loads(cert_file.read_text(encoding="utf-8"))
            cert_obj["allocation"]["score"] += 5
            cert_file.write_text(json.dumps(cert_obj), encoding="utf-8")

            bad_ver = run_heart(nest, ["immunity-verify"])
            self.assertNotEqual(bad_ver.returncode, 0)
            bad_pulse = run_heart(nest, ["pulse", "--cycles", "1"])
            self.assertEqual(bad_pulse.returncode, 0, bad_pulse.stderr)
            pulse_row = json.loads(bad_pulse.stdout)["cycles"][0]
            self.assertFalse(pulse_row["immunity_audit_ok"])
            self.assertFalse(pulse_row["immunity_ok"])
            with closing(sqlite3.connect(str(nest / ".mantle" / "ticker.db"))) as tconn:
                pain_cnt = tconn.execute(
                    "SELECT count(*) FROM pressures WHERE id='pain-immunity-audit' AND status='open'"
                ).fetchone()[0]
                self.assertEqual(pain_cnt, 1)

            # BioSoftware Inbox host native stream + Genesis Continuity flags (--signal / --fault / --shield)
            bio_base = subprocess.run(
                [sys.executable, "-I", str(ROOT / "hosts" / "biosoftware_inbox" / "biosoftware.py"), "--stream", "10?0"],
                capture_output=True, text=True, encoding="utf-8", timeout=20,
            )
            self.assertEqual(bio_base.returncode, 0, bio_base.stderr)
            self.assertEqual(json.loads(bio_base.stdout)["outputs"], ["quiet", "quiet", "hold", "quiet"])
            bio_rec = subprocess.run(
                [
                    sys.executable, "-I", str(ROOT / "hosts" / "biosoftware_inbox" / "biosoftware.py"),
                    "--stream", "10010110",
                    "--signal", "11101111",
                    "--fault", "triple",
                    "--shield", "repair3",
                ],
                capture_output=True, text=True, encoding="utf-8", timeout=20,
            )
            self.assertEqual(bio_rec.returncode, 0, bio_rec.stderr)
            bio_out = json.loads(bio_rec.stdout)
            self.assertEqual(bio_out["incorrect"], [])
            self.assertEqual(bio_out["final"], "verified")

    def test_anchor_authoring_axiom_hygiene_dual_kernel_and_triangle_sharing(self) -> None:
        # 1. AST axiom hygiene must accept clean compiled code and reject unsafe primitives
        with self.assertRaisesRegex(heart_mod.MantleError, "disallowed import"):
            heart_mod.audit_organ_ast("import os\ndef ok(): return 1\n")
        with self.assertRaisesRegex(heart_mod.MantleError, "forbidden builtin"):
            heart_mod.audit_organ_ast("import json\ndef bad(s): return eval(s)\n")

        with tempfile.TemporaryDirectory() as td:
            nest = Path(td) / "ed_unified"
            shutil.copytree(ROOT / "hosts" / "editor_app", nest)
            shutil.copy2(HEART_SRC, nest / "Heart.py")
            self.assertEqual(run_heart(nest, ["autonomize"]).returncode, 0)

            custom_anchor = Path(td) / "toggle_guard.anchor"
            custom_anchor.write_text(
                "\n".join([
                    "anchor ToggleGuard 2.0",
                    "input bit 0 1",
                    "states idle latched",
                    "outputs 0 1",
                    "budget 1 5",
                    "supply high",
                    "on idle 0 -> 0 idle",
                    "on idle 1 -> 1 latched",
                    "on latched 0 -> 1 idle",
                    "on latched 1 -> 0 latched",
                    "always idle 0 -> 0 idle",
                ]) + "\n",
                encoding="utf-8",
            )

            chk = run_heart(nest, ["anchor-check", "--anchor-file", str(custom_anchor)])
            self.assertEqual(chk.returncode, 0, chk.stderr)
            chk_data = json.loads(chk.stdout)
            self.assertTrue(chk_data["valid"])
            self.assertTrue(chk_data["synthesizable"])
            self.assertTrue(chk_data["is_binary"])

            # Empty/trivial falsifier refused (closes spec gap)
            no_fal = run_heart(nest, ["anchor-admit", "--capability", "toggle_guard", "--anchor-file", str(custom_anchor), "--falsifier", "short"])
            self.assertNotEqual(no_fal.returncode, 0)

            adm = run_heart(nest, [
                "anchor-admit",
                "--capability", "toggle_guard",
                "--anchor-file", str(custom_anchor),
                "--falsifier", "editor.py --help returns exit 0 on attached and detached runs",
            ])
            self.assertEqual(adm.returncode, 0, adm.stderr)
            adm_data = json.loads(adm.stdout)
            self.assertTrue(adm_data["admitted"])
            self.assertTrue(adm_data["organ"]["axiom_receipt"]["axioms_verified"])
            self.assertEqual(adm_data["organ"]["tier"], "ANCHOR_AUTHORED_ORGAN")

            # Dual-kernel Python + Node verification over dynamic organ portfolio
            dk = run_heart(nest, [
                "immunity-verify",
                "--dual-kernel",
                "--js-verifier", str(ROOT / "lab" / "verify_immunity.mjs"),
            ])
            self.assertEqual(dk.returncode, 0, dk.stderr)
            dk_data = json.loads(dk.stdout)
            self.assertEqual(dk_data["kernels_verified"], ["python:genesis.audit", "node:lab/verify_immunity.mjs"])
            self.assertEqual(dk_data["js_audit"]["verdict"], "verified")


            # Portfolio immunity-plan surfaces sunflower fragility key
            ip_data = json.loads(run_heart(nest, ["immunity-plan"]).stdout)
            self.assertIn("fragility_sunflowers", ip_data)

    def test_universal_heart_across_notepad_cli_gui_node_unprovisioned_and_plain_nest(self) -> None:
        broker_digest = sha256(BROKER_LOCAL.read_bytes()).hexdigest()
        # Verify Windows PE GUI header detection (Subsystem 2 == GUI, Subsystem 3 == CUI)
        sys_notepad = Path(r"C:\Windows\System32\notepad.exe")
        if sys_notepad.is_file():
            self.assertTrue(heart_mod._pe_is_windows_gui(sys_notepad))

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)

            # 1) Standalone notepad.py CLI (no pyproject.toml; discovered purely by AST __main__ guard)
            nest_cli = base / "notepad_cli_dir"
            nest_cli.mkdir()
            (nest_cli / "notepad.py").write_text(
                "\n".join([
                    "import argparse, pathlib",
                    "def save_note(p, txt): pathlib.Path(p).write_text(txt, encoding='utf-8')",
                    "def read_note(p): return pathlib.Path(p).read_text(encoding='utf-8')",
                    "def main():",
                    "    ap = argparse.ArgumentParser(prog='notepad.py')",
                    "    sub = ap.add_subparsers(dest='cmd', required=True)",
                    "    w = sub.add_parser('write'); w.add_argument('file'); w.add_argument('text')",
                    "    r = sub.add_parser('read'); r.add_argument('file')",
                    "    a = ap.parse_args()",
                    "    if a.cmd == 'write': save_note(a.file, a.text); print('SAVED')",
                    "    elif a.cmd == 'read': print(read_note(a.file))",
                    "if __name__ == '__main__':",
                    "    main()",
                ]) + "\n",
                encoding="utf-8",
            )
            shutil.copy2(HEART_SRC, nest_cli / "Heart.py")
            r1 = run_heart(nest_cli, ["autonomize"])
            self.assertEqual(r1.returncode, 0, r1.stderr)
            d1 = json.loads(r1.stdout)
            self.assertTrue(d1["appai_created"])
            self.assertEqual(d1["challenge"]["challenge_mode"], "live_cli_4way")
            self.assertTrue(d1["challenge"]["host_cli_verified"])
            w1 = run_heart(nest_cli, ["app", "--", "write", "memo.txt", "Hello from Notepad AppAI"])
            self.assertEqual(w1.returncode, 0, w1.stderr)
            self.assertEqual((nest_cli / "memo.txt").read_text(encoding="utf-8"), "Hello from Notepad AppAI")
            rd1 = run_heart(nest_cli, ["app", "--", "read", "memo.txt"])
            self.assertEqual(rd1.returncode, 0, rd1.stderr)
            self.assertIn("Hello from Notepad AppAI", json.loads(rd1.stdout)["stdout"])

            # 2) Tkinter GUI Notepad (would block indefinitely if spawned; must verify non-blockingly!)
            nest_gui = base / "notepad_gui_dir"
            nest_gui.mkdir()
            (nest_gui / "notepad_gui.py").write_text(
                "\n".join([
                    "import tkinter as tk",
                    "def launch_gui():",
                    "    root = tk.Tk()",
                    "    txt = tk.Text(root); txt.pack()",
                    "    root.mainloop()",
                    "if __name__ == '__main__':",
                    "    launch_gui()",
                ]) + "\n",
                encoding="utf-8",
            )
            shutil.copy2(HEART_SRC, nest_gui / "Heart.py")
            r2 = run_heart(nest_gui, ["autonomize"])
            self.assertEqual(r2.returncode, 0, r2.stderr)
            d2 = json.loads(r2.stdout)
            self.assertTrue(d2["appai_created"])
            self.assertEqual(d2["challenge"]["challenge_mode"], "gui_passive")
            self.assertFalse(d2["challenge"]["host_cli_verified"])
            self.assertIn("gui_surface", d2["tiers"]["BODY"])
            (nest_gui / "NOTE.txt").write_text("Hello GUI Notepad AppAI, confirm readiness.\n", encoding="utf-8")
            p2 = run_heart(nest_gui, ["--adapter", str(BROKER_LOCAL), "--approve", broker_digest, "pulse", "--cycles", "1"])
            self.assertEqual(p2.returncode, 0, p2.stderr)
            self.assertIn("--- [MantleOS MIND Reply", (nest_gui / "NOTE.txt").read_text(encoding="utf-8"))

            # 3) Node.js Notepad (package.json + notepad.js)
            if shutil.which("node"):
                nest_node = base / "notepad_node_dir"
                nest_node.mkdir()
                (nest_node / "package.json").write_text(
                    json.dumps({"name": "js-notepad", "version": "1.0.0", "bin": {"js-notepad": "./notepad.js"}}),
                    encoding="utf-8",
                )
                (nest_node / "notepad.js").write_text(
                    "\n".join([
                        "const fs = require('node:fs');",
                        "const args = process.argv.slice(2);",
                        "if (args.includes('--help') || args.length === 0) { console.log('Usage: js-notepad write <f> <t>'); process.exit(0); }",
                        "if (args[0] === 'write') { fs.writeFileSync(args[1], args[2], 'utf8'); console.log('WROTE'); process.exit(0); }",
                        "console.error('Unknown flag'); process.exit(2);",
                    ]) + "\n",
                    encoding="utf-8",
                )
                shutil.copy2(HEART_SRC, nest_node / "Heart.py")
                r3 = run_heart(nest_node, ["autonomize"])
                self.assertEqual(r3.returncode, 0, r3.stderr)
                d3 = json.loads(r3.stdout)
                self.assertEqual(d3["project_name"], "js-notepad")
                self.assertEqual(d3["challenge"]["challenge_mode"], "live_cli_4way")
                self.assertTrue(d3["challenge"]["host_cli_verified"])
                w3 = run_heart(nest_node, ["app", "--", "write", "js_memo.txt", "Node Notepad Works"])
                self.assertEqual(w3.returncode, 0, w3.stderr)
                self.assertEqual((nest_node / "js_memo.txt").read_text(encoding="utf-8"), "Node Notepad Works")

            # 4) Freshly cloned unprovisioned repo (missing .venv & third-party module -> Anchor A defer -> requalify-nest upgrade!)
            nest_clone = base / "unprovisioned_clone"
            nest_clone.mkdir()
            (nest_clone / "pyproject.toml").write_text(
                '[project]\nname = "cloned-agent"\nversion = "0.1.0"\n[project.scripts]\ncloned-agent = "clone_cli:main"\n',
                encoding="utf-8",
            )
            (nest_clone / "clone_cli.py").write_text(
                "\n".join([
                    "import argparse, missing_third_party_dep_xyz987",
                    "def main():",
                    "    ap = argparse.ArgumentParser(prog='cloned-agent')",
                    "    ap.parse_args()",
                    "    return 0",
                ]) + "\n",
                encoding="utf-8",
            )
            shutil.copy2(HEART_SRC, nest_clone / "Heart.py")
            r4 = run_heart(nest_clone, ["autonomize"])
            self.assertEqual(r4.returncode, 0, r4.stderr)
            d4 = json.loads(r4.stdout)
            self.assertTrue(d4["appai_created"])
            self.assertEqual(d4["challenge"]["challenge_mode"], "deferred_host_runtime")
            self.assertFalse(d4["challenge"]["host_cli_verified"])
            cli_cap4 = next(c for c in d4["capability_resolution"] if c["capability"] == "cli_surface")
            self.assertEqual((cli_cap4["finding"], cli_cap4["decision"]), ("unavailable", "defer"))

            # Provision the missing dependency and run requalify-nest -> upgrades to live_cli_4way!
            (nest_clone / "missing_third_party_dep_xyz987.py").write_text("READY = True\n", encoding="utf-8")
            rq4 = run_heart(nest_clone, ["requalify-nest"])
            self.assertEqual(rq4.returncode, 0, rq4.stderr)
            rq4_data = json.loads(rq4.stdout)
            self.assertEqual(rq4_data["challenge"]["challenge_mode"], "live_cli_4way")
            self.assertTrue(rq4_data["challenge"]["host_cli_verified"])

            # 5) Plain notes directory (zero scripts/binaries -> workspace_only + grows cli_surface BioSoftware Organ!)
            nest_plain = base / "plain_notes_folder"
            nest_plain.mkdir()
            (nest_plain / "ideas.txt").write_text("Draft thoughts in a plain folder.\n", encoding="utf-8")
            shutil.copy2(HEART_SRC, nest_plain / "Heart.py")
            r5 = run_heart(nest_plain, ["autonomize"])
            self.assertEqual(r5.returncode, 0, r5.stderr)
            d5 = json.loads(r5.stdout)
            self.assertTrue(d5["appai_created"])
            self.assertEqual(d5["challenge"]["challenge_mode"], "workspace_only")
            cli_cap5 = next(c for c in d5["capability_resolution"] if c["capability"] == "cli_surface")
            self.assertTrue(cli_cap5["organ_built"])

    def test_crystallize_reflex_live_falsifier_composition_and_provider_continuity(self) -> None:
        sha_local = sha256(BROKER_LOCAL.read_bytes()).hexdigest()
        sha_alt = sha256(BROKER_ALT.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            nest = base / "calc_reflex"
            shutil.copytree(ROOT / "hosts" / "calculator_app", nest)
            shutil.copy2(HEART_SRC, nest / "Heart.py")
            self.assertEqual(run_heart(nest, ["autonomize"]).returncode, 0)

            guard_anchor = base / "calc_guard.anchor"
            guard_anchor.write_text(
                "\n".join([
                    "anchor CalcGuard 2.0",
                    "input valid yes no",
                    "states idle",
                    "outputs ALLOW DENY",
                    "on idle yes -> ALLOW idle",
                    "on idle no -> DENY idle",
                    "always idle no -> DENY idle",
                ]) + "\n",
                encoding="utf-8",
            )
            # 1. Falsified live host probe must refuse Organ admission
            bad_probe = run_heart(nest, [
                "anchor-admit",
                "--capability", "calc_guard",
                "--anchor-file", str(guard_anchor),
                "--falsifier", "app.py --help exits 0",
                "--falsifier-cmd", "--nonexistent-flag-xyz999",
            ])
            self.assertNotEqual(bad_probe.returncode, 0)
            self.assertIn("falsifier probe failed", bad_probe.stderr)

            # 2. Valid live host probe admits Organ with falsifier_verified=True
            good_probe = run_heart(nest, [
                "anchor-admit",
                "--capability", "calc_guard",
                "--anchor-file", str(guard_anchor),
                "--falsifier", "app.py --help exits 0 and prints usage",
                "--falsifier-cmd", "--help",
                "--expect-substr", "usage",
            ])
            self.assertEqual(good_probe.returncode, 0, good_probe.stderr)
            gp_data = json.loads(good_probe.stdout)
            self.assertTrue(gp_data["falsifier_verified"])
            self.assertEqual(gp_data["falsifier_receipt"]["returncode"], 0)

            # 3. Deliberation -> Reflex crystallization (economy gate + rival elimination + 0-token offline eval)
            dom = ["0", "1", "2", "3"]
            host_obs = {f"{a},{b}": str(int(a) + int(b)) for a in dom for b in dom}
            unecon_spec = base / "unecon_add.json"
            base_spec = {
                "capability": "learned_add",
                "input_domains": {"a": dom, "b": dom},
                "rivals": {"add": "add", "mul": "mul", "const4": "const4"},
                "observations": [[["2", "2"], "4"]],
                "disprove_input": ["2", "3"],
                "disprove_actual": "5",
                "host_observations": host_obs,
                "falsifier": "calculator host --help exits 0 during reflex admission",
                "falsifier_cmd": "--help",
                "mind_per_use": 120,
                "setup_tokens": 160,
                "expected_uses": 1,
            }
            unecon_spec.write_text(json.dumps(base_spec), encoding="utf-8")
            un_res = run_heart(nest, ["crystallize-reflex", "--spec-file", str(unecon_spec)])
            self.assertEqual(un_res.returncode, 0, un_res.stderr)
            un_data = json.loads(un_res.stdout)
            self.assertFalse(un_data["admitted"])
            self.assertEqual(un_data["reason"], "economy_unchanged")
            self.assertEqual(un_data["winner"], "add")

            econ_spec = base / "econ_add.json"
            base_spec["expected_uses"] = 5
            econ_spec.write_text(json.dumps(base_spec), encoding="utf-8")
            cr_res = run_heart(nest, ["crystallize-reflex", "--spec-file", str(econ_spec)])
            self.assertEqual(cr_res.returncode, 0, cr_res.stderr)
            cr_data = json.loads(cr_res.stdout)
            self.assertTrue(cr_data["admitted"])
            self.assertEqual(cr_data["winner"], "add")
            self.assertEqual(sorted(cr_data["eliminated_rivals"]), ["const4", "mul"])
            self.assertTrue(cr_data["falsifier_verified"])
            self.assertIn("always idle 2 3 -> 5 idle", Path(cr_data["anchor_file"]).read_text(encoding="utf-8"))

            # Execute crystallized Organ locally at 0 tokens while MIND is offline (H=0)
            self.assertEqual(run_heart(nest, ["mind-state", "--offline"]).returncode, 0)
            ev_res = run_heart(nest, ["organ-eval", "--capability", "learned_add", "--args", "2", "3"])
            self.assertEqual(ev_res.returncode, 0, ev_res.stderr)
            ev_data = json.loads(ev_res.stdout)
            self.assertEqual(ev_data["output"], "5")
            self.assertEqual(ev_data["route"], "LOCAL")
            self.assertEqual(ev_data["tokens_used"], 0)
            self.assertFalse(ev_data["mind_online"])

            cs_res = run_heart(nest, ["continuity-status"])
            self.assertEqual(cs_res.returncode, 0, cs_res.stderr)
            cs_data = json.loads(cs_res.stdout)
            self.assertEqual(cs_data["supply_pin"], "H=0")
            self.assertTrue(cs_data["identity_intact"])
            self.assertTrue(cs_data["ticker_chain_verified"])
            self.assertTrue(cs_data["energy_floor_intact"])

            # 4. Compositional WH->BH scaling check (catches mismatched output domain, passes valid pipeline)
            bad_fit = base / "bad_fit.anchor"
            bad_fit.write_text(
                "\n".join([
                    "anchor BadFit 2.0",
                    "input group_sum 0 1 2 3 4",
                    "states idle",
                    "outputs FIT OVERFLOW",
                    "on idle * -> FIT idle",
                ]) + "\n",
                encoding="utf-8",
            )
            bad_comp = run_heart(nest, ["anchor-compose", "--anchors", cr_data["anchor_file"], str(bad_fit)])
            self.assertNotEqual(bad_comp.returncode, 0)

            sums = [str(i) for i in range(7)]
            seat_fit = base / "seat_fit.anchor"
            fit_lines = [
                "anchor SeatFit 2.0",
                "input group_sum " + " ".join(sums),
                "input capacity " + " ".join(sums),
                "states idle",
                "outputs FIT OVERFLOW",
            ]
            for s in sums:
                for c in sums:
                    fit_lines.append(f"on idle {s} {c} -> {'FIT' if int(s) <= int(c) else 'OVERFLOW'} idle")
            seat_fit.write_text("\n".join(fit_lines) + "\n", encoding="utf-8")

            good_comp = run_heart(nest, ["anchor-compose", "--anchors", cr_data["anchor_file"], str(seat_fit)])
            self.assertEqual(good_comp.returncode, 0, good_comp.stderr)
            gc_data = json.loads(good_comp.stdout)
            self.assertTrue(gc_data["composed"])
            self.assertEqual(gc_data["modular_verified_cases"], 16 + 49)
            self.assertEqual(gc_data["monolithic_product_cases"], 16 * 49)

            # 5. Cross-provider PRIMER continuity across cold replacement broker_local -> broker_alt
            self.assertEqual(run_heart(nest, ["mind-state", "--online"]).returncode, 0)
            pc_res = run_heart(nest, [
                "provider-continuity",
                "--adapter-a", str(BROKER_LOCAL),
                "--approve-a", sha_local,
                "--adapter-b", str(BROKER_ALT),
                "--approve-b", sha_alt,
            ])
            self.assertEqual(pc_res.returncode, 0, pc_res.stderr)
            pc_data = json.loads(pc_res.stdout)
            self.assertTrue(pc_data["verified"])
            self.assertTrue(pc_data["primer_identical_across_providers"])
            self.assertTrue(pc_data["duty_survived_provider_switch"])
            self.assertTrue(pc_data["energy_conserved"])
            self.assertEqual(pc_data["authority"], "NONE")

    def test_markdown_artifact_extracts_and_passes_both_standalone_python_suites(self) -> None:
        artifact_path = ROOT / "MantleOS_LLM_Artifact.md"
        self.assertTrue(artifact_path.is_file())
        doc = artifact_path.read_text(encoding="utf-8")
        blocks = doc.split("```python\n")
        self.assertEqual(len(blocks), 3, "Artifact must embed exactly 2 python blocks: Part VI §9 check.py and Part VII verify_unified_stack.py")

        with tempfile.TemporaryDirectory() as td:
            # Block 1: Part VI §9 check.py
            d1 = Path(td) / "part6"
            d1.mkdir()
            shutil.copy2(ROOT / "framework" / "MantleOS_Blueprint.md", d1 / "MantleOS_Blueprint.md")
            b1 = d1 / "check.py"
            b1.write_text(blocks[1].split("```")[0], encoding="utf-8")
            r1 = subprocess.run([sys.executable, "-I", str(b1)], cwd=str(d1), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertIn("offline scope only", r1.stdout)

            # Block 2: Part VII standalone Layer 0-3 suite & Anchor 2.0 compiler (ZERO companion files!)
            d2 = Path(td) / "part7_empty"
            d2.mkdir()
            b2 = d2 / "verify_unified_stack.py"
            b2.write_text(blocks[2].split("```")[0], encoding="utf-8")
            r2 = subprocess.run([sys.executable, "-I", str(b2)], cwd=str(d2), capture_output=True, text=True, encoding="utf-8", timeout=45)
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertIn("PASS · unified stack L0-L3 reproduced", r2.stdout)

            # Interactive Anchor 2.0 compilation using ONLY extracted Part VII script
            sample_anchor = d2 / "gate.anchor"
            sample_anchor.write_text(
                "\n".join([
                    "anchor QuickGate 2.0",
                    "input ready yes no",
                    "input granted yes no",
                    "states idle",
                    "outputs GO WAIT STOP",
                    "on idle no * -> STOP idle",
                    "on idle yes no -> WAIT idle",
                    "on idle yes yes -> GO idle",
                    "always idle no * -> STOP idle",
                ]) + "\n",
                encoding="utf-8",
            )
            organ_out = d2 / "quick_gate_organ.py"
            rc = subprocess.run([sys.executable, "-I", str(b2), "compile", str(sample_anchor), "--out", str(organ_out)], cwd=str(d2), capture_output=True, text=True, encoding="utf-8", timeout=20)
            self.assertEqual(rc.returncode, 0, rc.stderr)
            reval = subprocess.run([sys.executable, "-I", str(organ_out), "--eval", "yes", "no"], cwd=str(d2), capture_output=True, text=True, encoding="utf-8", timeout=15)
            self.assertEqual(reval.returncode, 0, reval.stderr)
            self.assertEqual(json.loads(reval.stdout)["output"], "WAIT")


if __name__ == "__main__":
    unittest.main(verbosity=2)
