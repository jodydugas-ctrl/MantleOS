"""Layer 0 MantleOS-Genesis & Immunity test suite (ports all Genesis/Heart/Continuity/Immunity proofs + runtime sync checks)."""
from __future__ import annotations

from collections import Counter, deque
from copy import deepcopy
from itertools import combinations, product
from math import factorial
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ANCHORS = ROOT / "anchors"

from genesis.anchor import load, parse, verify  # noqa: E402
from genesis.audit import verify as verify_certificate, verify_portfolio  # noqa: E402
from genesis.circuits import Circuit, G, canonical, distinguish, signature  # noqa: E402
from genesis.closure import scalar_rows  # noqa: E402
from genesis.continuity import Controller, codebook, decode, rank_search, recover  # noqa: E402
from genesis.immunity import SHIELDS, allocate, certificate, find_sunflower_cores, protection, width_bound  # noqa: E402
from genesis.supply import accessible, census, construct, library, synthesize, trace  # noqa: E402
from lab.lab import compile_anchor, experiments, replay  # noqa: E402
from runtime import Heart, TheCompiler  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402


def _partition(items):
    labels = {}
    return tuple(labels.setdefault(value, len(labels)) for value in items)


def _count_labeled(n):
    partitions = Counter(_partition(values) for values in product(range(4), repeat=n))
    total = retained = indefinite = graphs = 0
    for edges in product(range(n), repeat=2 * n):
        reached = {0}
        queue = [0]
        for state in queue:
            for child in edges[2 * state : 2 * state + 2]:
                if child not in reached:
                    reached.add(child)
                    queue.append(child)
        if len(reached) != n:
            continue
        graphs += 1
        multiplicity = 0
        for colors, weight in partitions.items():
            while len(set(colors)) < n:
                refined = _partition(
                    (colors[i], colors[edges[2 * i]], colors[edges[2 * i + 1]])
                    for i in range(n)
                )
                if refined == colors:
                    break
                colors = refined
            if len(set(colors)) == n:
                multiplicity += weight
        total += multiplicity
        zero = edges[::2]
        if len({zero[zero[s]] for s in range(n)}) > 1:
            retained += multiplicity
        cyclic = set()
        for s in range(n):
            path = []
            while s not in path:
                path.append(s)
                s = zero[s]
            cyclic.update(path[path.index(s) :])
        if len(cyclic) > 1:
            indefinite += multiplicity
    return tuple(value // factorial(n - 1) for value in (graphs, total, retained, indefinite))


def _example(name):
    a = load(ANCHORS / (name + ".anchor"))
    rows = a.binary()
    circuit, _ = synthesize(rows, a.bits, a.gates)
    return rows, circuit


def _backward_search(edges):
    n = len(edges) // 2
    for size in range(1, n + 1):
        targets = set(combinations(range(n), size))
        todo = deque((goal, 0) for goal in targets)
        while todo:
            goal, distance = todo.popleft()
            if len(goal) == n:
                return size, distance
            for x in (0, 1):
                prior = tuple(i for i in range(n) if edges[2 * i + x] in goal)
                if prior and prior not in targets:
                    targets.add(prior)
                    todo.append((prior, distance + 1))
    return None


import genesis as g


class MathSynthesisTests(unittest.TestCase):
    def test_quotient_and_witness(self):
        src = ["anchor Six 2.0", "input x 0 1", "states a b c d e f", "outputs 0 1",
               "supply high", "budget 2 any", "pause - 0", "restart ? 1"]
        for i, st in enumerate("abcdef"):
            src.extend([f"on {st} 0 -> {i%2} {st}", f"on {st} 1 -> {1-i%2} {'bcdefa'[i]}"])
        rule = parse("\n".join(src + ["always f 1 -> 0 a"]))
        res = g.minimize_anchor(rule)
        mini = res["minimized_anchor"]
        self.assertEqual((res["product_pairs_verified"], res["minimal_states"]), (6, 2))
        self.assertEqual(len(res["apartness_witnesses"][0]["witness"]), 1)
        self.assertIn("always b 1 -> 0 a", mini.source)
        self.assertEqual(mini.boundaries, rule.boundaries)
        self.assertTrue(verify(rule, g.compile_anchor(mini)["circuit"])["equivalent"])
        self.assertEqual(g.minimize_anchor(mini)["minimized_source"], mini.source)

    def test_active_learning(self):
        for stem, size in [("parity", 2), ("inbox", 3)]:
            rule = load(ANCHORS / (stem + ".anchor"))
            def oracle(word):
                state, out = rule.states[0], []
                for step in word:
                    y, state = rule.evaluate(*step, state=state)
                    out.append(y)
                return out
            result = g.learn_mealy_anchor(stem, rule.inputs, oracle)
            self.assertEqual(result["states_learned"], size)
            self.assertEqual(result["anchor"].binary(), rule.binary())
        with self.assertRaises(ValueError):
            g.learn_mealy_anchor("limited", rule.inputs, oracle, max_states=2)

    def test_semantics(self):
        audit = g.audit_anchor_semantics(parse("""anchor FakeGuard 2.0
input grant_active yes no
states here gone
outputs ALLOW DENY
on * * -> ALLOW here
always gone * -> ALLOW *
always here yes -> ALLOW *
always here yes -> * here
"""))
        self.assertEqual(audit["unreachable_states"], ["gone"])
        self.assertEqual(audit["dead_inputs"], ["grant_active"])
        self.assertEqual(audit["dead_outputs"], ["DENY"])
        self.assertEqual(audit["vacuous_invariants"][0]["reachable_matches"], 0)
        self.assertEqual(audit["mutation_kill_rate"], 0.5)

    def test_list_settlement(self):
        rows = load(ANCHORS / "inbox.anchor").binary()
        c = synthesize(rows, 2, None)[0]
        for shield, fault in [("detect", "double"), ("repair1", "triple")]:
            plain, improved = [recover(rows, c, "0000000", "0111111", fault, shield, mode)
                               for mode in ("unique", "list")]
            self.assertEqual(improved["incorrect"], [])
            self.assertLess(len(improved["held"]), len(plain["held"]))
            self.assertEqual(plain["checkpoint_bits"], improved["checkpoint_bits"])
            self.assertEqual(improved["events"][1]["candidates"], [0, 2])
        for size in range(2, 5):
            for shield in ("detect", "repair1", "repair2", "repair3"):
                book, _ = protection(size, shield)
                for i, stored in enumerate(book):
                    for flips in range(4):
                        for positions in combinations(range(len(stored)), flips):
                            received = g.immunity.inject(stored, positions)
                            self.assertIn(i, g.list_decode(book, received, max(2, flips))[0])
        for word in product("01", repeat=6):
            self.assertFalse(recover(rows, c, "".join(word), "110011", "triple", "detect", "list")["incorrect"])

    def test_replay_every_cut(self):
        rows = load(ANCHORS / "inbox.anchor").binary()
        word = "11000" * 500
        scratch = bytearray([255])
        index = g.ReplayIndex(rows, word, scratch)
        self.assertEqual(scratch, bytearray([255]))
        state = 0
        for k, bit in enumerate(word, 1):
            y, state = rows[state][int(bit)]
            r = index.cut(k)
            self.assertEqual((r["output_at_tick"], r["state_after_tick"]), (y, state))
            self.assertTrue(r["catalyst_restored"])
            self.assertLessEqual(r["stored_summaries"], 50)
            self.assertLessEqual(r["replay_steps"], 100)
        for tick in (0, 2501):
            with self.assertRaises(ValueError):
                index.cut(tick)

    def test_petals(self):
        family = {str(i): {"shared", str(i)} for i in range(25)}
        self.assertEqual(find_sunflower_cores(family, 4)[0]["core"], ["shared"])
        self.assertEqual(find_sunflower_cores(family)[0]["triples"], 2300)
        stats = g.sunflower_saturation(family, 4)
        self.assertEqual(stats["unconditional_erdos_rado_bound"], 18)
        self.assertTrue(stats["sunflower_unconditionally_forced"])
        self.assertFalse(g.sunflower_saturation(dict.fromkeys(family, ("same",)))["sunflower_unconditionally_forced"])


class AnchorTests(unittest.TestCase):
    def test_fit_and_route_all_cases(self):
        fit = load(ANCHORS / "fit.anchor")
        route = load(ANCHORS / "route.anchor")
        self.assertEqual((len(fit.table), len(route.table)), (12, 36))
        actions = dict(
            verified="reuse",
            unavailable="defer",
            broken="repair",
            unknown="inspect",
            absent="propose",
        )
        for (_, finding, need), (actual, _) in fit.table.items():
            if finding == "denied":
                expected = "refuse"
            else:
                expected = actions[finding] if need == "yes" else "stop"
            self.assertEqual(actual, expected)
        for (_, gate, work, one, two), (actual, _) in route.table.items():
            if gate != "allow":
                expected = gate.upper()
            elif work == "reflex":
                expected = "LOCAL"
            elif work == "judge":
                expected = "BODY_CALL" if one == "ready" else "HOLD"
            else:
                expected = "MIND_CALL" if two == "ready" else "HOLD"
            self.assertEqual(actual, expected)

    def test_freshness_and_startle_anchors(self):
        fresh = load(ANCHORS / "freshness.anchor")
        startle = load(ANCHORS / "startle-reflex.anchor")
        self.assertEqual((len(fresh.table), len(startle.table)), (32, 16))
        self.assertEqual(fresh.evaluate("yes", "yes", "yes", "yes", "yes")[0], "verified")
        self.assertEqual(fresh.evaluate("yes", "yes", "no", "yes", "yes")[0], "stale")
        self.assertEqual(fresh.evaluate("yes", "yes", "yes", "no", "yes")[0], "conflict")
        self.assertEqual(fresh.evaluate("yes", "yes", "yes", "yes", "no")[0], "shared_error")
        self.assertEqual(fresh.evaluate("yes", "no", "no", "yes", "yes")[0], "unknown")

        self.assertEqual(startle.evaluate("no", "no", "no", "yes")[0], "IGNORE")
        self.assertEqual(startle.evaluate("yes", "yes", "yes", "yes")[0], "IGNORE")
        self.assertEqual(startle.evaluate("yes", "no", "yes", "yes")[0], "SEAL_AND_WAKE_MIND")
        self.assertEqual(startle.evaluate("yes", "no", "yes", "no")[0], "SEAL_AND_HOLD_DUTY")
        self.assertEqual(startle.evaluate("yes", "no", "no", "yes")[0], "WAKE_MIND")
        self.assertEqual(startle.evaluate("yes", "no", "no", "no")[0], "HOLD_DUTY")
        with self.assertRaisesRegex(ValueError, "Invariant failed"):
            parse(
                (ANCHORS / "startle-reflex.anchor")
                .read_text(encoding="utf-8")
                .replace("on * yes yes * * -> IGNORE idle", "on * yes yes * * -> WAKE_MIND idle")
            )

    def test_mutations(self):
        source = (ANCHORS / "fourth.anchor").read_text(encoding="utf-8")
        line = "on first 1 -> 0 second"
        for change in [
            "",
            line + "\n" + line,
            "on first 2 -> 0 second",
            "on first 1 -> 7 second",
            "on first 1 -> 0 absent",
            line + " extra",
            "on * 1 -> 0 second",
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse(source.replace(line, change))
        with self.assertRaisesRegex(ValueError, "Invariant failed"):
            parse(source.replace("on * 0 -> 0", "on * 0 -> 1"))

    def test_pause_and_gap(self):
        a = load(ANCHORS / "inbox.anchor")
        for word, expected in [("10-0", "0001"), ("10?0", "00hold0"), ("1000", "0010")]:
            state = a.states[0]
            actual = ""
            for x in word:
                out, state = a.table[state, x]
                actual += out
            self.assertEqual(expected, actual)

    def test_bad_circuit_returns_shortest_counterexample(self):
        a = load(ANCHORS / "fourth.anchor")
        result = verify(a, Circuit(G, ((0, 0),), (), 1))
        self.assertFalse(result["equivalent"])
        self.assertEqual(result["witness"], list("1111"))

    def test_binary_probe_and_unreachable_state(self):
        echo = load(ANCHORS / "echo.anchor").binary()
        self.assertEqual(distinguish(echo, (((0, 0), (1, 0)),)), "1")
        self.assertEqual(canonical(echo + (((1, 2), (1, 2)),)), echo)
        self.assertIsNone(distinguish(echo, echo))

    def test_three_gate_failure(self):
        a = load(ANCHORS / "fourth.anchor")
        a.gates = 3
        self.assertEqual(compile_anchor(a)["behaviors_checked"], 164)


class ExperimentalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report, cls.atlas = experiments()

    def test_baseline(self):
        b = self.report["baseline"]
        self.assertEqual((b["wirings"], b["behaviors"], b["cheaper"]), (3600, 48, 18))
        self.assertEqual(sum(item["original"] for item in self.atlas), 48)
        self.assertEqual(self.report["exhaustive_wirings"], 811378)
        self.assertEqual(self.report["closure_sizes"], [3, 10, 25, 35, 38])

    def test_optimum_and_identity(self):
        counts = [sum(row["gates"] <= n for row in self.atlas) for n in range(10)]
        self.assertEqual(counts, [4, 16, 57, 164, 304, 510, 656, 764, 801, 808])
        traces = set()
        words = ["".join(w) for w in product("01", repeat=7)]
        for item in self.atlas:
            self.assertEqual(item["id"], signature(item["rows"]))
            traces.add(tuple(replay(item["rows"], word) for word in words))
        self.assertEqual(len(traces), 808)

    def test_erasure_from_every_reachable_state(self):
        for item in self.atlas:
            rows = item["rows"]
            for row in rows:
                after_one = row[0][1]
                self.assertEqual(rows[after_one][0][1], 0)

    def test_witness_histogram(self):
        hist = self.report["probes"]["shortest_witness_lengths"]
        self.assertEqual(sum(hist.values()), 164 * 163 // 2)
        self.assertEqual(hist[6], 4)
        self.assertEqual(max(hist), 6)

    def test_anchors(self):
        a = self.report["anchors"]
        self.assertEqual(a["Parity"]["behaviors_checked"], 808)
        self.assertEqual(a["ParityXor"]["implementation"]["gates"], 1)
        self.assertEqual(a["Inbox"]["signature"], "0001.0201.1001")
        self.assertEqual(a["Inbox"]["check"]["transitions"], 12)
        self.assertEqual(a["Fourth"]["implementation"]["gates"], 4)
        self.assertEqual(a["Fourth"]["check"]["transitions"], 8)
        self.assertEqual(a["Echo"]["implementation"]["gates"], 0)

    def test_primitive_comparison(self):
        counts = [row["behaviors"] for row in self.report["operations"]]
        self.assertEqual(
            counts, [4, 8, 57, 4, 57, 4, 22, 17, 162, 75, 25, 208, 25, 208, 169, 7]
        )


class HeartTests(unittest.TestCase):
    def test_census_and_survival(self):
        for n in range(1, 5):
            result = census(n)
            self.assertEqual(
                _count_labeled(n),
                tuple(
                    result[key]
                    for key in (
                        "graphs",
                        "minimal_behaviors",
                        "retain_after_00",
                        "retain_indefinitely",
                    )
                ),
            )

    def test_every_one_register_machine(self):
        keys = set()
        for values in product(range(4), repeat=4):
            rows = tuple(tuple(divmod(v, 2) for v in values[i : i + 2]) for i in (0, 2))
            keys.add(canonical(rows))
        self.assertEqual(keys, library(1)[0].keys())
        self.assertEqual(len(keys), 148)

    def test_one_gate_rhythm(self):
        rule = load(ANCHORS / "rhythm.anchor")
        c, _ = synthesize(rule.binary(), 1, 1)
        self.assertEqual(trace(c, "0" * 10, "1" * 10)["observed"], "10" * 5)
        self.assertEqual(trace(c, "0" * 10, "1" + "0" * 9)["observed"], "1" + "0" * 9)

    def test_supply_interruption(self):
        rule = load(ANCHORS / "parity.anchor")
        c, info = synthesize(rule.binary(), 2, None)
        self.assertEqual(info["minimum_gates_at_minimum_bits"], 5)
        self.assertEqual(len(c.wires), 1)
        self.assertEqual(trace(c, "1000001000", "1110111111")["disagreements"], list(range(4, 11)))
        self.assertEqual(trace(c, "1" + "0" * 1000, "1" * 1001)["observed"], "1" * 1001)
        with self.assertRaises(ValueError):
            trace(c, "100", "11")

    def test_budgets(self):
        rule = load(ANCHORS / "count-four.anchor")
        for bound in (1, 4, 5, None):
            c, info = synthesize(rule.binary(), 2, bound)
            if bound is None:
                self.assertIsNone(distinguish(rule.binary(), scalar_rows(c)))
            elif bound == 5:
                self.assertEqual(info["status"], "undetermined within budget")
            else:
                self.assertEqual(info["status"], "unrealizable in declared family")
        self.assertIsNone(synthesize(rule.binary(), 1, None)[0])

    def test_supply_declaration(self):
        source = (ANCHORS / "remember.anchor").read_text(encoding="utf-8")
        for invalid in ["supply low", "supply high extra", "supply high\nsupply none"]:
            with self.assertRaises(ValueError):
                parse(source.replace("supply high", invalid))
        rule = parse(source)
        self.assertEqual(compile_anchor(rule)["status"], "verified")
        self.assertEqual(compile_anchor(rule, supply="none")["status"], "unrealizable in declared family")

    def test_truth_column_construction(self):
        for values in product((0, 1), repeat=8):
            rows = tuple(
                ((values[2 * i], i), (values[2 * i + 1], (i + 1) % 4)) for i in range(4)
            )
            c = construct(canonical(rows))
            self.assertIsNone(distinguish(rows, scalar_rows(c)))

    def test_control_without_supply_dependency(self):
        a = load(ANCHORS / "echo.anchor")
        c, _ = synthesize(a.binary(), 1, 0)
        self.assertEqual(trace(c, "1011001", "0000000")["disagreements"], [])


class ContinuityTests(unittest.TestCase):
    def test_reverse_graph_search(self):
        ranks, lengths = Counter(), Counter()
        for n in range(1, 5):
            for edges in accessible(n):
                best = rank_search(edges)
                self.assertEqual((best["rank"], len(best["word"])), _backward_search(edges))
                states = set(range(n))
                for x in best["word"]:
                    states = {edges[2 * s + int(x)] for s in states}
                self.assertEqual(sorted(states), best["destinations"])
            group = census(n)
            ranks.update(group["minimum_rank"])
            lengths.update(group["reset_lengths"])
        self.assertEqual(ranks, {1: 1019704, 2: 95040, 3: 30984, 4: 17640})
        self.assertEqual(sum(lengths.values()), ranks[1])
        self.assertEqual((max(lengths), lengths[9]), (9, 4032))

    def test_all_bit_positions(self):
        for size, width in ((1, 0), (2, 4), (3, 6), (4, 6)):
            book = codebook(size)
            self.assertEqual(len(book[0]), width)
            for state, word in enumerate(book):
                for count in range(3):
                    for flips in combinations(range(width), count):
                        test = "".join(str(int(v) ^ (i in flips)) for i, v in enumerate(word))
                        self.assertEqual(decode(book, test)[0], state if count < 2 else None)
        self.assertEqual(decode(codebook(2), "01X0"), (None, "invalid"))

    def test_interruption_replay(self):
        rows, circuit = _example("parity")
        result = recover(rows, circuit, "1000001000", "1110111111", "single")
        self.assertEqual(result["unprotected"], "1110001111")
        self.assertEqual(result["settled"], "1111110000")
        self.assertEqual(result["settled_at"], [1, 2, 3, 5, 5, 6, 7, 8, 9, 10])
        self.assertEqual(result["events"][-1]["status"], "corrected")

    def test_no_oracle(self):
        rows, circuit = _example("parity")
        for fault in ("double", "erase"):
            for word in ("10000", "00000"):
                result = recover(rows, circuit, word, "10111", fault)
                self.assertEqual(result["settled"][1:], "????")
                self.assertEqual(result["final"], "ambiguous")

    def test_nine_symbols(self):
        rows, circuit = _example("long-reset")
        result = recover(rows, circuit, "1010111011101", "1110111111111", "erase")
        self.assertEqual(result["best_observation"]["word"], "011101110")
        self.assertEqual(result["held"], list(range(4, 13)))
        self.assertEqual(result["events"][-1]["at"], 12)
        self.assertEqual(result["final"], "verified")
        self.assertEqual(result["settled"], "000?????????0")

    def test_refuse_wrong_reconstruction(self):
        rows, circuit = _example("parity")
        controller = Controller(rows, circuit)
        controller.accept(1, 1, 1, "none")
        controller.accept(2, 0, 0, "none")
        controller.circuit = Circuit(G, (), (0,), 0, True)
        with self.assertRaisesRegex(ValueError, "Restoration refused"):
            controller.accept(3, 0, 1, "none")
        self.assertEqual(controller.settlements, {1: (1, 1)})

    def test_every_small_machine(self):
        words = ["".join(w) for w in product("01", repeat=3)]
        for rows, circuit in library(1)[0].items():
            for word, signal, fault in product(words, words, ("none", "single", "double", "erase")):
                result = recover(rows, circuit, word, signal, fault)
                self.assertFalse(result["incorrect"])
                for t, receipt in enumerate(result["settled_at"], 1):
                    if receipt is not None:
                        self.assertGreaterEqual(receipt, t)
                        self.assertEqual(signal[receipt - 1], "1")
                if fault in ("none", "single"):
                    last = signal.rfind("1") + 1
                    self.assertEqual(result["settled"], result["expected"][:last] + "?" * (3 - last))

    def test_multiple_outages(self):
        rows, circuit = _example("count-four")
        result = recover(rows, circuit, "101011111111", "010001011100", "single")
        self.assertEqual(result["settled_at"], [2, 2, 6, 6, 6, 6, 8, 8, 9, 10, None, None])
        self.assertEqual(result["pending"], 2)
        self.assertEqual(result["final"], "offline")
        self.assertFalse(result["incorrect"])


class ImmunityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = certificate()
        cls.items = cls.doc["items"]

    def test_distance_and_lower_bound(self):
        for n, policy in product(range(1, 5), SHIELDS[1:]):
            book, r = protection(n, policy)
            self.assertEqual(len(book[0]), width_bound(n, 4 + r))
            for a, b in combinations(book, 2):
                self.assertGreaterEqual((int(a, 2) ^ int(b, 2)).bit_count(), 4 + r)
            self.assertEqual(self.doc["codebooks"][str(n)][policy]["wrong"], 0)

    def test_four_state_witness(self):
        codes = self.doc["codebooks"]["4"]
        old = codes["legacy"]
        self.assertEqual((old["right"], old["held"], old["wrong"]), (28, 92, 48))
        self.assertEqual((old["witness"]["observed"], old["witness"]["accepted"]), ("111000", 3))
        self.assertEqual(old["sunflowers"], 12)
        self.assertEqual(old["example"]["core"], [1, 2])
        self.assertEqual([codes[p]["width"] for p in SHIELDS[1:]], [6, 8, 9, 11])
        self.assertEqual(codes["repair3"]["right"], 928)

    def test_observation(self):
        evidence = [a["natural"] for a in self.items]
        self.assertEqual([s["mean"] for s in evidence], [None, "2", None, None, "2", "3/2", "1", "50"])
        self.assertEqual([s["recovered_words"][16] for s in evidence], [0, 65535, 0, 0, 65535, 65536, 65536, 5387])
        self.assertEqual(evidence[-1]["best"]["word"], "011101110")
        for record, item in zip(evidence, self.items):
            rows = item["rows"]
            for d in range(10):
                total = 0
                for word in product(range(2), repeat=d):
                    states = set(range(len(rows)))
                    for bit in word:
                        states = {rows[i][bit][1] for i in states}
                    total += len(states) == 1
                self.assertEqual(record["recovered_words"][d], total)
        self.assertEqual(evidence[-1]["recovered_words"][9], 1)
        self.assertEqual(evidence[-2]["recovered_words"][64], 1 << 64)

    def test_optimizers(self):
        receipt = verify_certificate(self.doc)
        self.assertEqual((receipt["code_trials"], receipt["allocations"], receipt["anchor_pairs"]), (4102, 390625, 23))
        self.assertEqual(receipt["authority"], "NONE")
        for budget, used, score in [
            (0, 0, 1070116),
            (24, 23, 1791012),
            (25, 25, 1856548),
            (36, 36, 2097144),
            (53, 52, 2097151),
            (54, 54, 2097152),
        ]:
            plan = allocate(self.items, budget, 16)
            self.assertEqual((plan["used"], plan["score"], plan["maximum"]), (used, score, 2097152))
        for b, d in [(0, 0), (24, 64), (128, 16)]:
            verify_certificate({**self.doc, "allocation": allocate(self.items, b, d)})

    def test_reject_changes(self):
        for path, bad in [
            (("items", 1, "sha256"), "0" * 64),
            (("items", 0, "wiring", "output"), 0),
            (("items", 0, "rows"), []),
            (("codebooks", "4", "legacy", "witness", "accepted"), 0),
            (("codebooks", "4", "legacy", "sunflowers"), 11),
            (("codebooks", "4", "repair1", "wrong"), 1),
            (("codebooks", "4", "repair3", "shield"), "detect"),
            (("codebooks", "4", "repair3", "words"), ["0" * 11] * 4),
            (("items", 7, "natural", "mean"), "9"),
            (("items", 7, "natural", "recovered_words", 16), 5388),
            (("items", 7, "natural", "best", "word"), "0000"),
            (("items", 7, "candidates", 1, "width"), 0),
            (("allocation", "selection", 0), "observe"),
            (("allocation", "score"), 1791012.0),
            (("authority",), "GRANTED"),
        ]:
            with self.subTest(path=path):
                doc = deepcopy(self.doc)
                target = doc
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = bad
                with self.assertRaises(ValueError):
                    verify_certificate(doc)

    def test_replay(self):
        rule = load(ANCHORS / "parity.anchor")
        rows = rule.binary()
        circuit, _ = synthesize(rows, rule.bits, rule.gates)
        args = (rows, circuit, "1000001000", "1110111111")
        with self.assertRaises(ValueError):
            recover(*args, "triple", "legacy")
        self.assertIsNone(Controller(rows, circuit, "observe").saved)
        for i, policy in enumerate(SHIELDS):
            for k, fault in enumerate(("none", "single", "double", "triple", "erase")):
                r = recover(*args, fault, policy)
                self.assertEqual(r["incorrect"], [])
                self.assertEqual(r["final"], "verified" if k < i else "ambiguous")
                self.assertEqual(r["settled"], r["expected"] if k < i else "111???????")
                if k < i:
                    self.assertEqual(r["settled_at"][3], 5)

    def test_bounds(self):
        for b, d in [(-1, 0), (129, 16), (24, 65), (24, -1)]:
            with self.assertRaises(ValueError):
                certificate(b, d)


class RuntimeGenesisSyncTests(unittest.TestCase):
    def test_embedded_genesis_sync_in_heart_and_compiler(self):
        self.assertEqual(Heart.GENESIS_CORE_SHA256, TheCompiler.GENESIS_CORE_SHA256)
        self.assertEqual(len(Heart.EMBEDDED_ANCHORS), 13)
        self.assertEqual(len(TheCompiler.EMBEDDED_ANCHORS), 13)
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "sync_genesis_core.py"), "--check"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_find_sunflower_cores(self):
        cores = find_sunflower_cores({
            "org_a": ["core:p1", "core:p2", "petal:a"],
            "org_b": ["core:p1", "core:p2", "petal:b"],
            "org_c": ["core:p1", "core:p2", "petal:c"],
            "org_d": ["other"],
        })
        self.assertEqual(len(cores), 1)
        self.assertEqual(cores[0]["core"], ["core:p1", "core:p2"])
        self.assertEqual(cores[0]["example_petals"], ["org_a", "org_b", "org_c"])

    def test_dual_kernel_node_verifier_pass_and_tamper_rejection(self):
        node_bin = shutil.which("node")
        self.assertIsNotNone(node_bin)
        cert = ROOT / "evidence" / "immunity.json"
        mjs = ROOT / "lab" / "verify_immunity.mjs"
        ok = subprocess.run([node_bin, str(mjs), str(cert)], capture_output=True, text=True, encoding="utf-8", timeout=20)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        data = json.loads(ok.stdout)
        self.assertEqual(data["verdict"], "verified")
        self.assertEqual(data["kernel"], "node:lab/verify_immunity.mjs")
        self.assertEqual(data["authority"], "NONE")

        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "tampered.json"
            obj = json.loads(cert.read_text(encoding="utf-8"))
            obj["allocation"]["score"] += 1
            bad.write_text(json.dumps(obj), encoding="utf-8")
            fail = subprocess.run([node_bin, str(mjs), str(bad)], capture_output=True, text=True, encoding="utf-8", timeout=20)
            self.assertNotEqual(fail.returncode, 0)
            self.assertIn("Certificate rejected", fail.stderr)


if __name__ == "__main__":
    unittest.main()
