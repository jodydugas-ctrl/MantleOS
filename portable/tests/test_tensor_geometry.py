"""Cross-layer checks for the experimental 3.6 planner and finite guarantees."""
from itertools import product
import json
from math import log2
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import genesis as g
from runtime import Heart as h, TheCompiler as c


def fixture(name):
    return g.load(ROOT / "anchors" / (name + ".anchor"))


def plan():
    return json.loads((ROOT / "demos/parity-plan.json").read_bytes())


class Geometry(unittest.TestCase):
    def test_degenerate_and_nonbinary(self):
        for pts, expected in [([(0, 0)], 0), ([(1, 1), (1, 1)], 0),
                              ([(0, 0), (3, 4)], 5), ([(0, 0), (2, 0), (-3, 0)], 5)]:
            sites = {str(i): p for i, p in enumerate(pts)}
            report = g.shared_index_price(sites, 3, "0")
            self.assertEqual(report["half_perimeter"], expected)
            self.assertAlmostEqual(report["geometric_price"], expected * log2(3))
            self.assertEqual(report["fixed_width_bits"], 2)
            self.assertEqual(g.shared_index_price(sites, 1, "0")["direct_wire_cost"], 0)

    def test_hull_order_and_interior(self):
        sites = {"a": [0, 0], "b": [0, 4], "c": [3, 4], "d": [3, 0],
                 "e": [1, 2], "f": [0, 1], "g": [3, 4]}
        report = g.shared_index_price(sites, 8, "a")
        self.assertEqual(report["hull"], [[0, 0], [3, 0], [3, 4], [0, 4]])
        self.assertEqual(report["geometric_price"], 21)
        self.assertEqual(report, g.shared_index_price(dict(reversed(sites.items())), 8, "a"))

    def test_validation(self):
        for bad in (True, 0, 1.25, -1):
            with self.assertRaises(ValueError):
                g.shared_index_price({"a": [0, 0]}, bad, "a")
        for bad in ([1], [1, 2, 3], [1, True], [1, float("nan")], [10**13, 0]):
            with self.assertRaises(ValueError):
                g.shared_index_price({"a": bad}, 2, "a")

    def test_joint_cardinality_and_stream_identity(self):
        spec = plan()
        profiles = {name: g.anchor_tensor(fixture(name)) for name in ("parity", "echo")}
        def layout():
            return g.tensor_plan(spec["sites"], spec["indices"], profiles, spec["uses"])
        result = layout()
        self.assertEqual(result["separate"]["geometric_price"], 120)
        self.assertEqual(result["planned_geometric_price"], 60)
        self.assertEqual(result["planned_wire_cost"], 70)
        self.assertEqual(result["groups"][0]["field"], "joint")
        spec["indices"][1]["stream"] = "other"
        self.assertEqual(len(layout()["groups"]), 2)
        spec["indices"][1].update(stream="run-1", capability="echo")
        self.assertEqual(len(layout()["groups"]), 2)
        spec["indices"][0]["capability"] = "echo"
        self.assertEqual(layout()["groups"][0]["cardinality"], 4)
        spec["indices"][1]["targets"] = ["mirror"]
        self.assertEqual(len(layout()["groups"]), 2)
        spec["indices"][1]["targets"] = ["missing"]
        with self.assertRaises(ValueError):
            layout()

    def test_profile_parity_across_bundles(self):
        for path in (ROOT / "anchors").glob("*.anchor"):
            rule = g.load(path)
            a = g.anchor_tensor(rule)
            self.assertEqual(a, h.anchor_tensor(h.parse_anchor(rule.source)))
            self.assertEqual(a, c.anchor_tensor(c.parse_anchor(rule.source)))
        self.assertEqual(g.anchor_tensor(fixture("inbox"))["cardinalities"]["joint"], 5)
        self.assertEqual(g.anchor_tensor(fixture("route"))["cardinalities"]["state"], 1)


class FiniteGuarantees(unittest.TestCase):
    def test_long_trigger_and_budget(self):
        def six(word):
            state = 0
            for bit, in word:
                state = state + 1 if bit == "1" else 0
                yield str(int(state >= 6))
        def learn(**kw):
            return g.learn_mealy_anchor("Six", {"x": ("0", "1")}, six, **kw)
        self.assertFalse(learn(probe_depth=2)["conformance"]["complete_under_bound"])
        learned = learn()
        self.assertEqual(learned["states_learned"], 6)
        self.assertTrue(learned["conformance"]["complete_under_bound"])
        self.assertIn(["1"] * 6, learned["conformance"]["counterexamples"])
        with self.assertRaisesRegex(ValueError, "budget exhausted"):
            learn(query_budget=2)

    def test_all_labeled_binary_two_state_machines(self):
        for rows in product(product(range(2), repeat=2), repeat=4):
            def oracle(word):
                s = 0
                for x, in word:
                    y, s = rows[2*s + int(x)]
                    yield str(y)
            result = g.learn_mealy_anchor("Any", {"x": ("0", "1")}, oracle, max_states=2)
            self.assertEqual(result["anchor"].binary(), g.canonical((rows[:2], rows[2:])))

    def test_reference_boundary_and_shortest_word(self):
        a = fixture("inbox")
        self.assertTrue(g.compare_anchors(a, g.minimize_anchor(a)["minimized_anchor"])["equivalent"])
        b = g.parse(a.source.replace("restart ? hold", "restart ? 0"))
        self.assertEqual(g.compare_anchors(b, a)["witness"], [["?"]])
        b = g.parse(a.source.replace("on gap 0 -> 1 idle", "on gap 0 -> 0 idle"))
        self.assertEqual(g.compare_anchors(b, a)["witness"], [["1"], ["0"], ["0"]])

    def test_all_double_flips_and_short_triple_traces(self):
        book, _ = g.protection(4, "detect")
        profile = g.list_fault_profile(book, 2, 2)
        self.assertEqual(profile["candidate_counts"], {"2": 48, "3": 12})
        self.assertEqual(profile["true_state_exclusions"], 0)
        count = 0
        for stem in g.FIXTURES:
            a = fixture(stem)
            rows = a.binary()
            circuit = g.synthesize(rows, a.bits, a.gates)[0]
            for word in product("01", repeat=6):
                for signal in ("011111", "101111", "110111", "111011"):
                    result = g.recover(rows, circuit, "".join(word), signal, "triple", "detect", "list")
                    self.assertFalse(result["incorrect"])
                    self.assertEqual(result["list_profile"]["true_state_exclusions"], 0)
                    count += 1
        self.assertEqual(count, 2048)

    def test_sunflower_counterexamples(self):
        cycle = {str(i): {i, (i+1) % 5} for i in range(5)}
        self.assertFalse(g.find_sunflower_cores(cycle))
        self.assertFalse(g.sunflower_saturation(cycle)["sunflower_unconditionally_forced"])
        separate = {str(i): {i} for i in range(3)}
        self.assertTrue(g.sunflower_saturation(separate)["sunflower_unconditionally_forced"])
        self.assertFalse(g.find_sunflower_cores(separate))
        actual = g.find_sunflower_cores({str(i): {"x", str(i)} for i in range(4)}, 4)[0]
        self.assertEqual(actual["verified_pairs"], 6)
        self.assertEqual(len(actual["residuals"]), 4)


class HostPlanning(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.nest = Path(self.temp.name) / "calc"
        shutil.copytree(ROOT / "hosts/calculator_app", self.nest)
        shutil.copy2(ROOT / "runtime/Heart.py", self.nest)
        self.host = h.Heart(self.nest)
        self.host.install()

    def cli(self, *args):
        proc = subprocess.run([sys.executable, "-I", "Heart.py", *args], cwd=self.nest,
                              capture_output=True, text=True, encoding="utf8", timeout=40)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_cli_budget_and_no_side_effects(self):
        before = self.host.ticker.head(), self.host.energy_status()
        report = self.cli("coordination-plan", "--plan-file", str(ROOT / "demos/parity-plan.json"))
        self.assertEqual(report["recommended_form"], "PASSIVE_ENGRAM")
        self.assertEqual(report["authority"], "NONE")
        self.assertEqual(report["effects"], [])
        for field, limit in [("geometric_budget", 59), ("wire_budget", 69)]:
            alt = self.host.coordination_plan(dict(plan(), **{field: limit}))
            self.assertEqual(alt["recommended_form"], "LOCAL_REFLEX")
        self.assertEqual(self.host.coordination_plan(dict(plan(), token_budget=59))["recommended_form"], "HOLD")
        self.assertEqual(before, (self.host.ticker.head(), self.host.energy_status()))

    def test_policy_revocation_and_activation(self):
        spec = plan()
        spec.update(purpose="observe", routes={"NETAI_ONE_WAY": dict(setup=4, per_use=1)})
        choose = lambda: self.host.coordination_plan(spec)["recommended_form"]
        self.assertEqual(choose(), "HOLD")
        self.host.net_policy(allow_body=True)
        self.assertEqual(choose(), "NETAI_ONE_WAY")
        self.host.net_policy(allow_body=True, revoked=True)
        self.assertEqual(choose(), "HOLD")
        spec.update(purpose="delegate", routes={"ACTIVE_PSEUDOPOD": dict(setup=4, per_use=1)})
        self.assertEqual(choose(), "HOLD")
        self.host.activate(owner="fixture", persona="test", local_custody=True, force_unqualified=True)
        self.assertEqual(choose(), "ACTIVE_PSEUDOPOD")
        spec.pop("token_budget")
        spec["routes"]["ACTIVE_PSEUDOPOD"]["setup"] = self.host.energy_status()["ordinary_available"]
        self.assertEqual(choose(), "HOLD")

    def test_bound_organ_and_replay(self):
        admitted = self.host.anchor_admit("our_parity", ROOT / "anchors/parity.anchor",
                                          falsifier="11 must return 10")
        spec = plan()
        for item in spec["indices"]:
            item["capability"] = "our_parity"
        report = self.host.coordination_plan(spec)
        self.assertEqual(report["profiles"]["our_parity"], admitted["organ"]["transition_tensor"])
        self.assertEqual(report["sources"]["our_parity"], "admitted")
        cuts = self.cli("replay-cut", "--capability", "our_parity", "--word", "110", "--ticks", "1", "3", "2")
        self.assertEqual(cuts["build_transitions"], 6)
        self.assertEqual([r["output_at_tick"] for r in cuts["cuts"]], [1, 0, 0])
        with Path(admitted["organ"]["organ_path"]).open("a") as file:
            file.write("\n# drift")
        with self.assertRaisesRegex(h.MantleError, "changed since admission"):
            self.host.coordination_plan(spec)

    def test_dead_transition_input_and_reference_gate(self):
        path = self.nest / "dead.anchor"
        path.write_text("anchor Redundant 2.0\ninput x 0 1\nstates a b\noutputs 0\n"
                        "on * 0 -> 0 a\non * 1 -> 0 b\n", encoding="utf8")
        report = self.cli("anchor-check", "--anchor-file", str(path),
                          "--reference", str(ROOT / "anchors/parity.anchor"))
        self.assertEqual(report["semantics"]["behaviorally_dead_inputs"], ["x"])
        self.assertFalse(report["comparison"]["equivalent"])
        with self.assertRaisesRegex(h.MantleError, "Reference disagrees"):
            self.host.anchor_admit("dead", path, reference=ROOT / "anchors/parity.anchor",
                                   falsifier="toggle on one")
        with self.assertRaisesRegex(h.MantleError, "Strict semantics"):
            self.host.anchor_admit("dead", path, strict_semantics=True, falsifier="toggle on one")


if __name__ == "__main__":
    unittest.main(verbosity=2)
