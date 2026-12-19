"""Comprehensive tests for MantleOS 3.7 clean math & verification upgrades."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import genesis as g


def _six_state_parity_source() -> str:
    lines = [
        "anchor SixParity 2.0",
        "input x 0 1",
        "states a b c d e f",
        "outputs 0 1",
        "budget 2 any",
        "supply high",
    ]
    for i, st in enumerate("abcdef"):
        nxt = "bcdefa"[i]
        lines.append(f"on {st} 0 -> {i % 2} {st}")
        lines.append(f"on {st} 1 -> {1 - (i % 2)} {nxt}")
    return "\n".join(lines) + "\n"


def _brute_force_path_count(mat: list[list[int]], start: int, end: int) -> int:
    total = sum(sum(r) for r in mat)
    rem = [list(r) for r in mat]
    count = 0

    def dfs(u: int, left: int) -> None:
        nonlocal count
        if left == 0:
            if u == end:
                count += 1
            return
        for v in range(len(mat)):
            if rem[u][v] > 0:
                rem[u][v] -= 1
                dfs(v, left - 1)
                rem[u][v] += 1

    dfs(start, total)
    return count


class TestMantle37Upgrades(unittest.TestCase):
    def test_compress_and_certify_with_renaming_bisimulation(self):
        six = g.parse(_six_state_parity_source())
        parity = g.load(ROOT / "anchors" / "parity.anchor")

        cert = g.compress_and_certify_anchor(six, reference=parity)
        self.assertEqual(cert["verdict"], "certified")
        self.assertEqual(cert["minimal_states"], 2)
        self.assertEqual(cert["compression_ratio"], 3.0)

        # Renamed output labels certify via bisimulation up to bijection (arXiv:2612.24695)
        renamed = g.parse(
            parity.source.replace("outputs 0 1", "outputs EVEN ODD")
            .replace("-> 0 ", "-> EVEN ")
            .replace("-> 1 ", "-> ODD ")
        )
        ren_cert = g.compress_and_certify_anchor(renamed, reference=parity, allow_renaming=True)
        self.assertEqual(ren_cert["verdict"], "certified")
        self.assertEqual(ren_cert["reference_equivalence"]["output_bijection"], {"EVEN": "0", "ODD": "1"})

        # Non-bijective collapse (mapping both outputs to one symbol) must be rejected
        collapsed = g.parse(
            "anchor Const 2.0\ninput x 0 1\nstates s0\noutputs ZERO\non s0 * -> ZERO s0\n"
        )
        rej = g.compress_and_certify_anchor(collapsed, reference=parity, allow_renaming=True)
        self.assertEqual(rej["verdict"], "rejected")

    def test_inductive_invariant_certificate(self):
        # Safe states {idle, active} never emit "1" (only gap + 0 emits "1")
        inbox = g.load(ROOT / "anchors" / "inbox.anchor")
        bad_inv = g.verify_inductive_invariant(inbox, ["idle", "active"], unsafe_outputs=["1"])
        self.assertEqual(bad_inv["verdict"], "refuted")
        self.assertFalse(bad_inv["consecution"])
        self.assertEqual(bad_inv["counterexample"]["next_state"], "gap")

        # Full state set is closed and never emits an impossible symbol
        ok_inv = g.verify_inductive_invariant(inbox, ["idle", "active", "gap"], unsafe_outputs=[])
        self.assertEqual(ok_inv["verdict"], "verified")
        self.assertTrue(ok_inv["initiation"] and ok_inv["consecution"] and ok_inv["safety"])
        self.assertEqual(ok_inv["authority"], "NONE")

    def test_filtration_path_safety_audit(self):
        # Original: a -1-> b, c -1-> d (no path from a to d!).
        # Merging b and c into q_bc creates a spurious 2-step quotient path a -> q_bc -> d!
        orig = g.parse(
            "anchor Split 2.0\ninput x 0 1\nstates a b c d\noutputs 0\n"
            "on a 0 -> 0 a\non a 1 -> 0 b\n"
            "on b * -> 0 b\n"
            "on c 0 -> 0 c\non c 1 -> 0 d\n"
            "on d * -> 0 d\n"
        )
        quot = g.parse(
            "anchor Merged 2.0\ninput x 0 1\nstates a bc d\noutputs 0\n"
            "on a 0 -> 0 a\non a 1 -> 0 bc\n"
            "on bc 0 -> 0 bc\non bc 1 -> 0 d\n"
            "on d * -> 0 d\n"
        )
        rep = g.audit_filtration_paths(orig, quot, {"a": "a", "b": "bc", "c": "bc", "d": "d"})
        self.assertFalse(rep["path_faithful"])
        self.assertIn({"path": ["a", "bc", "d"]}, rep["spurious_paths"])

        # True Mealy quotient of SixParity is path-faithful
        six = g.parse(_six_state_parity_source())
        mini = g.minimize_anchor(six)["minimized_anchor"]
        smap = {st: ("a" if i % 2 == 0 else "b") for i, st in enumerate("abcdef")}
        faithful = g.audit_filtration_paths(six, mini, smap)
        self.assertTrue(faithful["path_faithful"])

    def test_probabilistic_capability_identification(self):
        hyps = {
            "reliable_api": {"ping": 0.95, "write": 0.90},
            "flaky_api": {"ping": 0.50, "write": 0.45},
            "broken_api": {"ping": 0.05, "write": 0.05},
        }
        # Deterministic 9-of-10 cyclic stream (~0.90 rate) certifies reliable_api
        i = 0

        def probe(_name: str) -> int:
            nonlocal i
            i += 1
            return 0 if i % 10 == 0 else 1

        res = g.identify_probabilistic_capability(hyps, probe, confidence=0.95, max_samples=120)
        self.assertEqual(res["status"], "certified")
        self.assertEqual(res["winner"], "reliable_api")
        self.assertEqual(res["authority"], "NONE")

        # Insufficient budget stays honestly uncertain
        unc = g.identify_probabilistic_capability(hyps, lambda _: 1, confidence=0.99, max_samples=2)
        self.assertEqual(unc["status"], "uncertain")
        self.assertIsNone(unc["winner"])

    def test_quotient_first_tensor_plan_and_dual_bound_refutation(self):
        six = g.parse(_six_state_parity_source())
        parity = g.load(ROOT / "anchors" / "parity.anchor")
        profiles = {"six": g.anchor_tensor(six), "par": g.anchor_tensor(parity)}
        self.assertEqual(profiles["six"]["quotient_sha256"], profiles["par"]["quotient_sha256"])

        sites = {"host": [0, 0], "mirror": [3, 0], "observer": [0, 4]}
        indices = [
            {"source": "host", "targets": ["mirror", "observer"], "capability": "six", "stream": "s1", "field": "output"},
            {"source": "host", "targets": ["mirror", "observer"], "capability": "par", "stream": "s1", "field": "state"},
        ]
        plan = g.tensor_plan(sites, indices, profiles, uses=10)
        self.assertEqual(plan["matching_mode"], "quotient")
        self.assertEqual(len(plan["groups"]), 1)
        self.assertEqual(plan["planned_geometric_price"], 60)

        routes = {"LOCAL_REFLEX": {"setup": 0, "per_use": 12}, "PASSIVE_ENGRAM": {"setup": 40, "per_use": 2}}
        ref = g.refute_unbounded_plan(plan, routes, available=150, token_budget=100, geometric_budget=59)
        self.assertTrue(ref["all_routes_refuted"])
        self.assertEqual(ref["routes"]["PASSIVE_ENGRAM"]["min_infeasible_uses"], 10)
        self.assertEqual(ref["routes"]["LOCAL_REFLEX"]["min_infeasible_uses"], 9)

    def test_markov_bernstein_whittle_and_expurgation(self):
        # Spectral envelope now emits Markov Bernstein exponential tail bound (no Chebyshev)
        parity = g.load(ROOT / "anchors" / "parity.anchor").binary()
        env = g.spectral_envelope(parity, horizon=64, confidence_sigma=3.0)
        self.assertIn("bernstein_tail_bound", env)
        self.assertNotIn("chebyshev_tail_bound", env)
        self.assertLess(env["bernstein_tail_bound"], 0.06)

        # Whittle's formula cross-checked against brute-force DFS on open & closed graphs
        cases = [
            ([[1, 2], [2, 1]], 0, 0),
            ([[1, 2], [1, 1]], 0, 1),
            ([[0, 1, 1], [1, 0, 1], [1, 1, 0]], 0, 0),
            ([[1, 1, 0], [0, 1, 1], [0, 0, 1]], 0, 2),
            ([[0, 2], [0, 0]], 0, 1),  # Impossible degree balance -> 0
        ]
        for mat, u, v in cases:
            self.assertEqual(g.whittle_path_count(mat, u, v), _brute_force_path_count(mat, u, v))

        # Bad-pair expurgation builds an 8-state distance-3 codebook of width 6
        book8 = g.expurgated_codebook(8, 3, 6)
        self.assertEqual(len(book8), 8)
        self.assertGreaterEqual(g.code_distance(book8), 3)

    def test_heart_cli_trace_validate_and_inductive_verify(self):
        with TemporaryDirectory() as tmp:
            nest = Path(tmp) / "calc"
            shutil.copytree(ROOT / "hosts" / "calculator_app", nest)
            shutil.copy2(ROOT / "runtime" / "Heart.py", nest)
            subprocess.run([sys.executable, "-I", "Heart.py", "install"], cwd=nest, check=True, capture_output=True)

            # Valid parity trace
            good_trace = nest / "good.json"
            good_trace.write_text(json.dumps([
                {"inputs": ["1"], "output": "1"},
                {"inputs": ["0"], "output": "1"},
                {"inputs": ["1"], "output": "0"},
            ]), encoding="utf-8")
            p_ok = subprocess.run(
                [sys.executable, "-I", "Heart.py", "trace-validate", "--capability", "parity", "--trace-file", str(good_trace)],
                cwd=nest, capture_output=True, text=True, check=True,
            )
            self.assertEqual(json.loads(p_ok.stdout)["verdict"], "valid")

            # Drifting parity trace
            bad_trace = nest / "bad.json"
            bad_trace.write_text(json.dumps([
                {"inputs": ["1"], "output": "1"},
                {"inputs": ["1"], "output": "1"},
            ]), encoding="utf-8")
            p_bad = subprocess.run(
                [sys.executable, "-I", "Heart.py", "trace-validate", "--capability", "parity", "--trace-file", str(bad_trace)],
                cwd=nest, capture_output=True, text=True,
            )
            self.assertEqual(p_bad.returncode, 1)
            rep = json.loads(p_bad.stdout)
            self.assertEqual(rep["verdict"], "drift_detected")
            self.assertEqual(rep["first_mismatch"]["tick"], 2)

            # inductive-verify CLI
            p_iv = subprocess.run(
                [sys.executable, "-I", "Heart.py", "inductive-verify", "--anchor-file", str(ROOT / "anchors" / "fit.anchor"), "--invariant", "idle"],
                cwd=nest, capture_output=True, text=True, check=True,
            )
            self.assertEqual(json.loads(p_iv.stdout)["verdict"], "verified")


if __name__ == "__main__":
    unittest.main(verbosity=2)
