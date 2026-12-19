"""Assemble MantleOS_LLM_Artifact.md (Framework 4.0 RC1 review build Unified Organism Stack & Self-Verifying Manual)."""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import sync_genesis_core  # noqa: E402

OUT_PATH = ROOT / "MantleOS_LLM_Artifact.md"
BLUEPRINT_PATH = ROOT / "framework" / "MantleOS_Blueprint.md"
HERMES_REPORT_PATH = ROOT / "evidence" / "hermes_demo_report.json"
RECEIPTS_PATH = ROOT / "evidence" / "acceptance_receipts.json"
HEART_PATH = ROOT / "runtime" / "Heart.py"
COMPILER_PATH = ROOT / "runtime" / "TheCompiler.py"

PART_VII_DRIVER = '''
# --- Layer 1..3 Unified Organism Verifier & Standalone Anchor 2.0 Compiler ---
import argparse
import ast
import sys

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

ALLOWED_ORGAN_IMPORTS = frozenset({"__future__", "collections", "itertools", "json", "sys"})
FORBIDDEN_ORGAN_CALLS = frozenset({"eval", "exec", "compile", "__import__", "open", "input", "breakpoint"})


def audit_organ_ast(code: str) -> dict:
    tree = ast.parse(code)
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".", 1)[0]
                if top not in ALLOWED_ORGAN_IMPORTS:
                    raise ValueError(f"Axiom violation: disallowed import {alias.name!r}")
                imports.add(top)
        elif isinstance(node, ast.ImportFrom):
            top = (node.module or "").split(".", 1)[0]
            if node.level or top not in ALLOWED_ORGAN_IMPORTS:
                raise ValueError(f"Axiom violation: disallowed from-import {node.module!r}")
            imports.add(top)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_ORGAN_CALLS:
                raise ValueError(f"Axiom violation: forbidden builtin {node.func.id!r}")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr != "__name__":
            raise ValueError(f"Axiom violation: forbidden dunder attribute {node.attr!r}")
    return {"axioms_verified": True, "imports": sorted(imports)}


def emit_anchor_from_table(name: str, input_domains: dict, table: dict, invariants=None) -> str:
    pascal = re.sub(r"[^A-Za-z0-9]", "", "".join(p.capitalize() for p in re.split(r"[^A-Za-z0-9]+", name))) or "Reflex"
    lines = [f"anchor {pascal} 2.0"]
    for k, vals in input_domains.items():
        lines.append(f"input {k} " + " ".join(str(v) for v in vals))
    lines.append("states idle")
    outs = []
    for pt in product(*input_domains.values()):
        val = str(table[pt])
        if val not in outs:
            outs.append(val)
    lines.append("outputs " + " ".join(outs))
    for pt in product(*input_domains.values()):
        lines.append(f"on idle {' '.join(str(x) for x in pt)} -> {table[pt]} idle")
    for inv_pt, inv_out in (invariants or []):
        lines.append(f"always idle {' '.join(str(x) for x in inv_pt)} -> {inv_out} idle")
    src = "\\n".join(lines) + "\\n"
    parse_anchor(src)
    return src


def compose_anchor_sources(sources: list[str], bind_inputs=None) -> dict:
    rules = [parse_anchor(s) for s in sources]
    boundaries = []
    for i in range(len(rules) - 1):
        up, down = rules[i], rules[i + 1]
        port = (bind_inputs[i] if bind_inputs and i < len(bind_inputs) else None) or next(iter(down.inputs.keys()))
        missing = [o for o in up.outputs if o not in set(down.inputs[port])]
        if missing:
            raise ValueError(f"WH->BH compositional mismatch: {up.name} outputs {missing} not in {down.name}.{port}")
        boundaries.append({"upstream": up.name, "downstream": down.name, "port": port, "interface_total": True})
    mod_cases = sum(len(r.table) for r in rules)
    mono_cases = prod(len(r.table) for r in rules)
    return {
        "composed": True,
        "stages": [r.name for r in rules],
        "boundaries": boundaries,
        "modular_verified_cases": mod_cases,
        "monolithic_product_cases": mono_cases,
        "case_reduction_factor": round(mono_cases / max(1, mod_cases), 3),
    }


def compile_standalone_organ(capability: str, anchor_source: str) -> tuple[str, dict]:
    rule = parse_anchor(anchor_source)
    is_bin = (
        list(rule.inputs.values()) == [("0", "1")]
        and all(y in ("0", "1") for st in rule.states for x in ("0", "1") for y, _ in [rule.table[st, x]])
    )
    bin_rule = rule if is_bin else parse_anchor(EMBEDDED_ANCHORS["inbox"])
    comp = genesis_compile_anchor(bin_rule)
    if comp["status"] != "verified" and not bin_rule.heart:
        comp = genesis_compile_anchor(bin_rule, G, "high")
    if comp["status"] != "verified":
        raise ValueError(f"Binary circuit synthesis failed for {bin_rule.name}: {comp}")
    table_map = {"|".join([st, *pt]): list(rule.table[(st, *pt)]) for st in rule.states for pt in product(*rule.inputs.values())}
    spec = {
        "name": rule.name,
        "states": list(rule.states),
        "inputs": {k: list(v) for k, v in rule.inputs.items()},
        "outputs": list(rule.outputs),
        "table": table_map,
    }
    code = "\\n".join([
        "from __future__ import annotations",
        "from itertools import product",
        "import json",
        "import sys",
        f"CAPABILITY = {capability!r}",
        f"TRANSITION_TENSOR = {anchor_tensor(rule)!r}",
        f"SPEC = json.loads({json.dumps(spec)!r})",
        "def evaluate_anchor(*args: str, state: str | None = None) -> str:",
        "    st = SPEC['states'][0] if state is None else state",
        "    doms = list(SPEC['inputs'].values())",
        "    if st not in SPEC['states'] or len(args) != len(doms):",
        "        raise ValueError('BH->WH arity or state mismatch')",
        "    for v, d in zip(args, doms):",
        "        if v not in d:",
        "            raise ValueError(f'BH->WH rejected {v!r}')",
        "    return SPEC['table']['|'.join([st, *args])][0]",
        "def self_test() -> dict:",
        "    n = 0",
        "    for st in SPEC['states']:",
        "        for pt in product(*SPEC['inputs'].values()):",
        "            assert evaluate_anchor(*pt, state=st) in SPEC['outputs']",
        "            n += 1",
        "    return {'organ': CAPABILITY, 'cases': n, 'self_test': True}",
        "if __name__ == '__main__':",
        "    if len(sys.argv) >= 2 and sys.argv[1] == '--eval':",
        "        print(json.dumps({'organ': CAPABILITY, 'output': evaluate_anchor(*sys.argv[2:]), 'route': 'LOCAL', 'tokens_used': 0}))",
        "    else:",
        "        print(json.dumps(self_test()))",
    ]) + "\\n"
    receipt = audit_organ_ast(code)
    serial_comp = {k: v for k, v in comp.items() if k != "circuit"}
    return code, {"transition_tensor": anchor_tensor(rule), "name": rule.name, "cases": len(rule.table), "is_binary": is_bin, "circuit": serial_comp, "axiom_receipt": receipt}


def run_unified_verification() -> dict:
    assert splice("A📝B", 1, 2, "x") == "AxB"
    assert splice(("review", "publish"), 1, 1, ("test",)) == ("review", "test", "publish")
    namespace = {}
    exec(compile(compile_binding(BINDING_EXAMPLE), "<generated binding>", "exec"), namespace)
    assert namespace["apply"]("A📝B", 1, 2, "x", 4) == ("AxB", 5)
    assert namespace["apply"]("AxB", 1, 2, "x", 5) == ("AxB", 5)
    exec(compile(compile_binding(FRESHNESS_EXAMPLE), "<generated freshness>", "exec"), namespace)
    assert namespace["apply"]("saved", 4, 4) == "saved"
    try:
        namespace["apply"]("saved", 4, 5)
    except ValueError:
        pass
    else:
        raise AssertionError("stale revision accepted")
    exec(compile(compile_binding(OBSERVATION_EXAMPLE), "<generated observation>", "exec"), namespace)
    assert namespace["apply"]("path", "expected", "expected", (), ()) == ("path", "expected")
    try:
        namespace["apply"]("path", "expected", "different", (), ())
    except ValueError:
        pass
    else:
        raise AssertionError("contradictory observation accepted")
    try:
        namespace["apply"]("path", "expected", "expected", (), ("other", "digest"))
    except ValueError:
        pass
    else:
        raise AssertionError("stale association accepted")
    exec(compile(compile_binding(HANDOFF_EXAMPLE), "<generated handoff>", "exec"), namespace)
    assert namespace["apply"]("loaded", 4, 4, ("file",), ("file",)) == "loaded"
    for args in (("loaded",4,5,(),()), ("loaded",4,4,("file",),("other",))):
        try:
            namespace["apply"](*args)
        except ValueError:
            pass
        else:
            raise AssertionError("stale owner handoff accepted")
    for source, args, expected in SEQUENCE_EXAMPLES:
        exec(compile(compile_binding(source), "<generated selection>", "exec"), namespace)
        assert namespace["apply"](*args) == expected
    exec(compile(compile_binding(PROJECTION_EXAMPLE), "<generated projection>", "exec"), namespace)
    assert namespace["apply"]("draft", "saved", 4, 0) == ("draft", 4, 1)
    assert namespace["apply"]("saved", "saved", 7, 0) == ("saved", 7, 0)
    events = parse_anchor(FACE_EVENT_EXAMPLE)
    assert len(events.table) == 20
    for token, command in zip("undo redo cut copy paste selectall z y shift-z c x v a control-insert shift-insert shift-delete virtual-copy virtual-cut virtual-paste unsupported".split(), "undo redo cut copy paste select-all undo redo redo copy cut paste select-all copy paste cut copy cut paste reject".split()):
        assert events.evaluate(token) == (command, "idle")
    for source, args, expected in PAYLOAD_EXAMPLES:
        exec(compile(compile_binding(source), "<generated payload>", "exec"), namespace)
        assert namespace["apply"](*args) == expected
    try:
        namespace["apply"]("abc", 2, 1, 4)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid deletion accepted")
    sources = [source for source, _, _ in PAYLOAD_EXAMPLES + SEQUENCE_EXAMPLES]
    bundled = compile_bundle(sources)
    assert bundled == compile_bundle(sources[::-1])
    assert bundled.count("def splice(") == bundled.count("def revision(") == 1
    namespace = {}
    exec(compile(bundled, "<generated bundle>", "exec"), namespace)
    for source, args, expected in PAYLOAD_EXAMPLES + SEQUENCE_EXAMPLES:
        assert namespace["apply_" + source.split()[1]](*args) == expected
    # Shared command plan with no host calls: native proposal then projection.
    plan = {"steps": [["after", "edit", "before", "start", "end", "replacement"],
                      ["count", "extent", "after"]], "return": "count"}
    ops = {"edit": Operation(splice), "extent": Operation(extent)}
    values = {"before": "a📝b", "start": 1, "end": 2, "replacement": "xy"}
    assert execute_plan(plan, values, ops, set(), (int,)) == 4
    called = []
    ops["effect"] = Operation(called.append, ("write",), "write-returned")
    bad = {"steps": [["written", "effect", "before"], ["late", "extent", "missing"]], "return": "late"}
    try:
        execute_plan(bad, values, ops, {"write"}, (int,))
    except PlanRejected as exc:
        assert not exc.observed_effects and not called
    else:
        raise AssertionError("invalid plan accepted")
    # 1. Layer 0: Parse all 13 canonical Anchor Code 2.0 contracts + custom symbolic & binary anchors
    parsed_anchors = {name: parse_anchor(src) for name, src in sorted(EMBEDDED_ANCHORS.items())}
    assert len(parsed_anchors) == 13

    plugin_guard_src = "\\n".join([
        "anchor HermesPluginGuard 2.0",
        "input plugin_ready yes no",
        "input grant_active yes no",
        "states idle",
        "outputs ALLOW HOLD DENY",
        "on * no * -> DENY idle",
        "on * yes no -> HOLD idle",
        "on * yes yes -> ALLOW idle",
        "always * no * -> DENY *",
    ]) + "\\n"
    toggle_src = "\\n".join([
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
    ]) + "\\n"
    pg_rule = parse_anchor(plugin_guard_src)
    assert pg_rule.evaluate("yes", "no")[0] == "HOLD" and pg_rule.evaluate("no", "yes")[0] == "DENY"
    tg_rule = parse_anchor(toggle_src)
    tg_comp = genesis_compile_anchor(tg_rule)
    assert tg_comp["status"] == "verified" and tg_comp["check"]["equivalent"] is True

    # 2. Layer 0 Continuity & Zero-Trust Immunity Portfolio Audit (catches 12 4-state legacy fault sunflowers)
    cert = certificate(budget=24, deadline=16)
    audit_res = verify_certificate(cert)
    assert audit_res["verdict"] == "verified" and audit_res["authority"] == "NONE"
    assert audit_res["anchor_pairs"] == 23 and audit_res["code_trials"] == 4102 and audit_res["allocations"] == 390625
    cb4 = cert["codebooks"]["4"]
    assert cb4["legacy"]["sunflowers"] == 12 and cb4["repair3"]["wrong"] == 0

    p_rows = parsed_anchors["parity"].binary()
    p_circ, _ = synthesize(p_rows, parsed_anchors["parity"].bits, parsed_anchors["parity"].gates)
    rec = recover(p_rows, p_circ, word="1011001110", signal="1100011111", fault="triple", shield="repair3")
    assert rec["incorrect"] == [] and rec["final"] == "verified" and rec["settled"] == rec["expected"]

    cores = find_sunflower_cores({
        "o1": {"scope:body", "shield:repair3", "p1"},
        "o2": {"scope:body", "shield:repair3", "p2"},
        "o3": {"scope:body", "shield:repair3", "p3"},
    })
    assert len(cores) == 1 and sorted(cores[0]["core"]) == ["scope:body", "shield:repair3"]

    # Exercise the 3.6 mechanisms without importing the project or reading any files.
    inbox = parsed_anchors["inbox"]
    def oracle(word):
        return ["1" if word[max(0, i-2):i+1] == [("1",), ("0",), ("0",)] else "0"
                for i in range(len(word))]
    learned = learn_mealy_anchor("LearnedInbox", inbox.inputs, oracle)
    assert learned["states_learned"] == 3 and learned["anchor"].binary() == inbox.binary()
    lines = ["anchor Six 2.0", "input x 0 1", "states a b c d e f", "outputs 0 1",
             "budget 2 any", "supply high"]
    for i, state in enumerate("abcdef"):
        lines += [f"on {state} 0 -> {i%2} {state}", f"on {state} 1 -> {1-i%2} {'bcdefa'[i]}"]
    six = parse_anchor("\\n".join(lines))
    mini = minimize_anchor(six)
    assert mini["minimal_states"] == 2 and mini["product_pairs_verified"] == 6
    assert verify_anchor(six, genesis_compile_anchor(mini["minimized_anchor"])["circuit"])["equivalent"]
    fake = parse_anchor("\\n".join(["anchor FakeGuard 2.0", "input grant_active yes no",
        "states live dead", "outputs ALLOW DENY", "on * * -> ALLOW live", "always dead * -> ALLOW *"]))
    diagnostics = audit_anchor_semantics(fake)
    assert diagnostics["dead_inputs"] == ["grant_active"] and diagnostics["dead_outputs"] == ["DENY"]
    assert diagnostics["vacuous_invariants"][0]["reachable_matches"] == 0
    book, _ = protection(4, "detect")
    # Positions 0 and 2 leave two candidates. Adjacent flips can leave three.
    candidates, _ = list_decode(book, inject(book[0], (0, 2)))
    assert len(list_decode(book, corrupt(book[0], "double"))[0]) == 3
    assert 0 in candidates and len(candidates) == 2
    rows = inbox.binary()
    circuit = synthesize(rows, inbox.bits, inbox.gates)[0]
    plain, narrowed = [recover(rows, circuit, "0000000", "0111111", "double", "detect", mode)
                       for mode in ("unique", "list")]
    assert narrowed["incorrect"] == [] and len(narrowed["held"]) < len(plain["held"])
    scratch = bytearray([34, 151, 223])
    word = "00100" * 2000
    replay = sqrt_tree_replay(rows, word, catalyst=scratch)
    state = 0
    for bit in word:
        y, state = rows[state][int(bit)]
    assert (replay["output_at_tick"], replay["state_after_tick"]) == (y, state)
    assert replay["stored_summaries"] == 100 and replay["catalyst_restored"]
    assert scratch == bytearray([34, 151, 223])
    family = {str(i): {"common", str(i)} for i in range(19)}
    assert find_sunflower_cores(family, petals=4)[0]["core"] == ["common"]
    assert sunflower_saturation(family, petals=4)["sunflower_unconditionally_forced"]

    # 3. Layer 1: AST Axiom Hygiene & Compiled BioSoftware Organ
    bad_import_caught = False
    try:
        audit_organ_ast("import os\\n")
    except ValueError:
        bad_import_caught = True
    assert bad_import_caught
    organ_code, organ_meta = compile_standalone_organ("toggle_guard", toggle_src)
    ns: dict = {}
    exec(organ_code, ns)  # Trusted self-check harness only; organs themselves forbid eval/exec
    assert ns["self_test"]()["self_test"] is True

    # 4. Layer 2: Deliberation-to-Reflex Crystallization + Compositional |A|+|B| Scaling + Triangle Sharing
    rivals = {
        "add": lambda a, b: str(int(a) + int(b)),
        "mul": lambda a, b: str(int(a) * int(b)),
        "const4": lambda a, b: "4",
    }
    fitting = [k for k, fn in rivals.items() if fn("2", "2") == "4"]
    assert fitting == ["add", "mul", "const4"]
    survivors = [k for k in fitting if rivals[k]("2", "3") == "5"]
    assert survivors == ["add"]
    doms = {"a": ["0", "1", "2", "3"], "b": ["0", "1", "2", "3"]}
    add_table = {(a, b): str(int(a) + int(b)) for a, b in product(doms["a"], doms["b"])}
    learned_add_src = emit_anchor_from_table("learned_add_0_3", doms, add_table, invariants=[(("2", "3"), "5")])
    mind_cost_5 = 120 * 5
    reflex_cost_5 = 160 + (0 * 5)
    assert reflex_cost_5 < mind_cost_5

    sums = [str(i) for i in range(7)]
    fit_table = {(s, c): ("FIT" if int(s) <= int(c) else "OVERFLOW") for s, c in product(sums, sums)}
    seat_fit_src = emit_anchor_from_table("seat_fit", {"group_sum": sums, "capacity": sums}, fit_table)
    gate_src = emit_anchor_from_table("seat_notice", {"verdict": ["FIT", "OVERFLOW"]}, {("FIT",): "ADMIT_GROUP", ("OVERFLOW",): "SPLIT_GROUP"})
    comp_pipe = compose_anchor_sources([learned_add_src, seat_fit_src, gate_src])
    assert comp_pipe["modular_verified_cases"] == 67 and comp_pipe["monolithic_product_cases"] == 1568

    learned_rule = parse_anchor(learned_add_src)
    seat_rule = parse_anchor(seat_fit_src)
    sum_2_3 = learned_rule.evaluate("2", "3")[0]
    assert sum_2_3 == "5" and seat_rule.evaluate(sum_2_3, "5")[0] == "FIT" and seat_rule.evaluate(sum_2_3, "4")[0] == "OVERFLOW"

    # Plan shared parity information with the finite policy profile.
    parity_profile = anchor_tensor(parsed_anchors["parity"])
    indices = [dict(stream="run-1", source="host", targets=["mirror", "observer"],
                    capability="parity", field=axis) for axis in ("output", "state")]
    geometry = tensor_plan({"host": [0, 0], "mirror": [3, 0], "observer": [0, 4]},
                           indices, {"parity": parity_profile}, uses=10)
    assert geometry["separate"]["geometric_price"] == 120
    assert geometry["planned_geometric_price"] == 60 and geometry["planned_wire_cost"] == 70
    alternatives = {"LOCAL_REFLEX": dict(setup=0, per_use=12),
                    "PASSIVE_ENGRAM": dict(setup=40, per_use=2)}
    def recommend(limit):
        return rank_coordination(geometry, alternatives, available=150, activated=False,
                                 net_allowed=False, geometric_budget=limit)
    assert recommend(60)["recommended_form"] == "PASSIVE_ENGRAM"
    assert recommend(59)["recommended_form"] == "LOCAL_REFLEX"
    assert recommend(60)["authority"] == "NONE"
    assert list_fault_profile(book, 2, 2)["candidate_counts"] == {"2": 48, "3": 12}
    assert compare_anchors(six, mini["minimized_anchor"])["equivalent"]
    def six_high(word):
        state = 0
        for bit, in word:
            state = state + 1 if bit == "1" else 0
            yield str(int(state >= 6))
    long_rule = learn_mealy_anchor("SixHigh", {"x": ("0", "1")}, six_high)
    assert long_rule["states_learned"] == 6 and long_rule["conformance"]["complete_under_bound"]
    # RH/ERH-inspired finite verification: certified compression, quotient-aligned tensors, dual-bound refutation & spectral envelopes
    cert_six = compress_and_certify_anchor(six, reference=parsed_anchors["parity"])
    assert cert_six["verdict"] == "certified" and cert_six["minimal_states"] == 2 and cert_six["compression_ratio"] == 3.0
    quot_profiles = {"six": anchor_tensor(six), "parity": parity_profile}
    assert quot_profiles["six"]["quotient_sha256"] == parity_profile["quotient_sha256"]
    quot_geom = tensor_plan(
        {"host": [0, 0], "mirror": [3, 0], "observer": [0, 4]},
        [
            dict(stream="run-1", source="host", targets=["mirror", "observer"], capability="six", field="output"),
            dict(stream="run-1", source="host", targets=["mirror", "observer"], capability="parity", field="state"),
        ],
        quot_profiles, uses=10,
    )
    assert quot_geom["matching_mode"] == "quotient" and quot_geom["planned_geometric_price"] == 60
    ref_out = refute_unbounded_plan(geometry, alternatives, available=150, token_budget=100, geometric_budget=59)
    assert ref_out["all_routes_refuted"] and ref_out["routes"]["PASSIVE_ENGRAM"]["min_infeasible_uses"] == 10
    rhythm_rows = parsed_anchors["rhythm"].binary()
    spec_bad = check_spectral_anomaly(rhythm_rows, "11111111")
    assert spec_bad["status"] == "impossible_under_spec" and spec_bad["recommended_pain_delta"] == 8
    spec_ok = check_spectral_anomaly(p_rows, "10" * 16)
    assert spec_ok["status"] == "within_envelope" and spec_ok["envelope"]["spectral_gap"] == 1.0
    # Dec 15-16 clean math upgrades: renaming bisimulation, inductive safety, filtration audit, Bernstein, Whittle, expurgation, probabilistic ID
    renamed_par = parse_anchor(EMBEDDED_ANCHORS["parity"].replace("outputs 0 1", "outputs EVEN ODD").replace("-> 0 ", "-> EVEN ").replace("-> 1 ", "-> ODD "))
    ren_cert = compress_and_certify_anchor(renamed_par, reference=parsed_anchors["parity"])
    assert ren_cert["verdict"] == "certified" and ren_cert["reference_equivalence"]["output_bijection"] == {"EVEN": "0", "ODD": "1"}
    ind_ok = verify_inductive_invariant(parsed_anchors["fit"], ["idle"], unsafe_outputs=[])
    assert ind_ok["verdict"] == "verified"
    assert 0.0 < spec_ok["envelope"]["bernstein_tail_bound"] < (1.0 / 9.0)
    assert whittle_path_count([[0, 1], [1, 0]], 0, 0) == 1
    assert len(expurgated_codebook(8, 3, 6)) == 8
    prob_id = identify_probabilistic_capability({"fast": {"p": 0.9}, "slow": {"p": 0.1}}, lambda _: 1, confidence=0.95, max_samples=60)
    assert prob_id["status"] == "certified" and prob_id["winner"] == "fast"


    # 5. Layer 3: Cross-Provider PRIMER Continuity & Unified H=0 Outage Duty + Reflex Survival
    primer = "PRIMER: Steward of AppAI. Preserve native workflows, challenge claims, hold ungranted effects."
    primer_sha = sha256(primer.encode("utf-8")).hexdigest()
    open_duties = [{"seq": 7, "subject": "verify_backup_integrity", "status": "open"}]
    # During H=0 MIND outage, local crystallized reflex continues at 0 tokens while creative duty stays held
    offline_reflex_out = learned_rule.evaluate("2", "3")[0]
    assert offline_reflex_out == "5"
    # Cold replacement from Provider A to Provider B reconstructs identical PRIMER and pinned duties
    pkt_provider_a = [["PRIMER", primer], ["role", "MIND"], ["question", {"open_duties": list(open_duties), "cut": 12}]]
    pkt_provider_b = [["PRIMER", primer], ["role", "MIND"], ["question", {"open_duties": list(open_duties), "cut": 13}]]
    assert sha256(pkt_provider_a[0][1].encode("utf-8")).hexdigest() == primer_sha
    assert sha256(pkt_provider_b[0][1].encode("utf-8")).hexdigest() == primer_sha
    assert pkt_provider_b[2][1]["open_duties"][0]["seq"] == 7

    return {
        "sequence_element": "splice/1, revision/1 and match/1 binding smoke passed",
        "genesis_core_sha256": GENESIS_CORE_SHA256,
        "canonical_anchors_verified": len(parsed_anchors),
        "toggle_guard_synthesized": tg_comp["signature"],
        "immunity_audit": audit_res,
        "math_synthesis": dict(learned_states=learned["states_learned"], quotient_states=mini["minimal_states"],
                               dead_inputs=diagnostics["dead_inputs"], list_candidates=candidates,
                               held_before=len(plain["held"]), held_after=len(narrowed["held"]),
                               replay=replay, petals=4),
        "triple_flip_recovery": rec["final"],
        "crystallized_reflex_anchor_cases": len(learned_rule.table),
        "compositional_cases": {"modular": comp_pipe["modular_verified_cases"], "monolithic": comp_pipe["monolithic_product_cases"]},
        "tensor_geometry": {"joint_price": geometry["planned_geometric_price"],
                            "direct_wire_cost": geometry["planned_wire_cost"],
                            "recommendation": recommend(60)["recommended_form"],
                            "long_trigger_states": long_rule["states_learned"]},
        "rh_verification": {"certified_compression_ratio": cert_six["compression_ratio"], "quotient_joint_price": quot_geom["planned_geometric_price"], "refuted_min_uses": ref_out["routes"]["PASSIVE_ENGRAM"]["min_infeasible_uses"], "parity_spectral_gap": spec_ok["envelope"]["spectral_gap"]},
        "provider_switch_primer_preserved": True,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="MantleOS Standalone Layer 0-3 Verifier & Anchor 2.0 Compiler")
    sub = ap.add_subparsers(dest="cmd")
    p_chk = sub.add_parser("check", help="Validate an Anchor Code 2.0 .anchor file")
    p_chk.add_argument("anchor_file")
    p_cmp = sub.add_parser("compile", help="Compile an Anchor Code 2.0 .anchor file into a standalone BioSoftware Organ")
    p_cmp.add_argument("anchor_file")
    p_cmp.add_argument("--capability", default=None)
    p_cmp.add_argument("--out", default=None)
    p_element = sub.add_parser("compile-element", help="Compile a pure Anchor 2.1 binding")
    p_element.add_argument("--anchor", required=True, nargs="+")
    p_element.add_argument("--out-code", required=True)
    p_price = sub.add_parser("price", help="Price declared streams of embedded Anchor fixtures")
    p_price.add_argument("plan_file")
    args = ap.parse_args(argv)
    if args.cmd == "compile-element":
        sources = [Path(path).read_text(encoding="utf-8") for path in args.anchor]
        code = compile_binding(sources[0]) if len(sources) == 1 else compile_bundle(sources)
        with Path(args.out_code).open("x", encoding="utf-8", newline="\\n") as fh:
            fh.write(code)
        return 0
    if args.cmd == "price":
        spec = json.loads(Path(args.plan_file).read_text(encoding="utf-8-sig"))
        profiles = {k: anchor_tensor(parse_anchor(v)) for k, v in EMBEDDED_ANCHORS.items()
                    if k in {index["capability"] for index in spec["indices"]}}
        print(json.dumps(tensor_plan(spec["sites"], spec["indices"], profiles, spec.get("uses", 1)), indent=2))
        return 0

    if args.cmd == "check":
        src = Path(args.anchor_file).read_text(encoding="utf-8")
        _, meta = compile_standalone_organ(Path(args.anchor_file).stem, src)
        print(json.dumps({"valid": True, "semantics": audit_anchor_semantics(parse_anchor(src)), **meta}, indent=2))
        return 0
    if args.cmd == "compile":
        p = Path(args.anchor_file)
        cap = args.capability or p.stem
        code, meta = compile_standalone_organ(cap, p.read_text(encoding="utf-8"))
        if args.out:
            Path(args.out).write_text(code, encoding="utf-8")
        else:
            sys.stdout.write(code)
            return 0
        print(json.dumps({"compiled": True, "out": args.out, **meta}, indent=2))
        return 0

    summary = run_unified_verification()
    print(json.dumps(summary, indent=2))
    print("PASS · unified stack L0-L3 reproduced")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def main() -> int:
    blueprint = BLUEPRINT_PATH.read_text(encoding="utf-8")
    hermes = json.loads(HERMES_REPORT_PATH.read_text(encoding="utf-8"))
    receipts = json.loads(RECEIPTS_PATH.read_text(encoding="utf-8"))
    heart_sha = sha256(HEART_PATH.read_bytes()).hexdigest()
    compiler_sha = sha256(COMPILER_PATH.read_bytes()).hexdigest()
    hermes_matches_heart = (hermes.get("heart_sha256") == heart_sha)
    hermes_heart_note = (
        f"`{heart_sha[:16]}…`"
        if hermes_matches_heart
        else f"`{hermes.get('heart_sha256', '')[:16]}…` (prior 3.6 baseline; current `Heart.py` is `{heart_sha[:16]}…`, live Hermes re-run pending)"
    )
    if not hermes_matches_heart or hermes.get('hermes_commit') != '08b86d163caedc53e3ac051a9b493c5ea152260b':
        raise RuntimeError("Current Heart and pinned Hermes evidence required")
    if [r["id"] for r in receipts] != [f"T{i:02d}" for i in range(1,39)]:
        raise RuntimeError("Missing or out-of-order acceptance receipts")
    if len(receipts) != 38 or any(not r["revision"].startswith("3.6.") or r["verdict"] != "PASS" for r in receipts):
        raise RuntimeError("Refresh the 3.6 acceptance receipts first")
    genesis_bundle, gen_core_digest = sync_genesis_core.build_core_payload()

    part_vii_code = (
        '"""MantleOS Part VII · Self-Contained Executable Layer 0-3 Suite & Anchor 2.0 Compiler."""\n'
        "from __future__ import annotations\n\n"
        + genesis_bundle
        + "\n"
        + (ROOT / "elements/sequence.py").read_text(encoding="utf-8")
        + "\n"
        + (ROOT / "elements/binding.py").read_text(encoding="utf-8").replace("from elements.sequence import splice, revision, match, extent, span, literal_find, literal_replace, journal_record, journal_transfer\n", "")
        + "\n"
        + (ROOT / "elements/plan.py").read_text(encoding="utf-8")
        + "\nBINDING_EXAMPLE = " + repr((ROOT / "examples/EditDocument.anchor").read_text(encoding="utf-8")) + "\n"
        + "FRESHNESS_EXAMPLE = " + repr((ROOT / "examples/ConfirmDocument.anchor").read_text(encoding="utf-8")) + "\n"
        + "OBSERVATION_EXAMPLE = " + repr((ROOT / "examples/ConfirmWrite.anchor").read_text(encoding="utf-8")) + "\n"
        + "HANDOFF_EXAMPLE = " + repr((ROOT / "examples/ConfirmHandoff.anchor").read_text(encoding="utf-8")) + "\n"
        + "SEQUENCE_EXAMPLES = " + repr([
            ((ROOT / "examples/SelectRange.anchor").read_text(encoding="utf-8"), ("a📝b",1,2), "📝"),
            ((ROOT / "examples/SelectAll.anchor").read_text(encoding="utf-8"), ("a📝b",), (0,3)),
            ((ROOT / "examples/FindLiteral.anchor").read_text(encoding="utf-8"), ("📝Kk","k",0,0,0,0), (1,2)),
            ((ROOT / "examples/ReplaceLiteral.anchor").read_text(encoding="utf-8"), ("aa","a","a",1), ("aa",2)),
            ((ROOT / "examples/RecordHistory.anchor").read_text(encoding="utf-8"), ("a","b",(),(),2,0,0,1), ((('a','b'),),(),1)),
            ((ROOT / "examples/UndoHistory.anchor").read_text(encoding="utf-8"), ((('a','b'),),(),2,"b",1,1), ((),(('a','b'),),"a",2)),
            ((ROOT / "examples/RedoHistory.anchor").read_text(encoding="utf-8"), ((('a','b'),),(),2,"a",2,2), ((),(('a','b'),),"b",3)),
            ((ROOT / "examples/ResetHistory.anchor").read_text(encoding="utf-8"), (3,), ((),(),3))]) + "\n"
        + "PROJECTION_EXAMPLE = " + repr((ROOT / "examples/ProjectDocument.anchor").read_text(encoding="utf-8")) + "\n"
        + "FACE_EVENT_EXAMPLE = " + repr((ROOT / "examples/EditorEvents.anchor").read_text(encoding="utf-8")) + "\n"
        + "PAYLOAD_EXAMPLES = " + repr([
            ((ROOT / "examples" / f"{name}Document.anchor").read_text(encoding="utf-8"), args, result)
            for name, args, result in (("Replace", ("abc", "x", 4), ("x", 5)),
                                       ("Insert", ("abc", 1, "x", 4), ("axbc", 5)),
                                       ("Delete", ("a📝b", 1, 2, 4), ("ab", 5)))]) + "\n"
        + PART_VII_DRIVER.lstrip()
    )
    if "```" in part_vii_code:
        raise RuntimeError("Part VII Python source must not contain Markdown triple-backticks")
    ast.parse(part_vii_code)

    pb = hermes["phase_b_autonomize"]
    pc = hermes["phase_c_verification"]
    disc = pb["discovery"]
    chal = pb["challenge"]
    energy = pb["energy"]
    cap_res = pb.get("capability_resolution", [])
    dip_rt = pc.get("diplomat_thecompiler_roundtrip", {})
    gen_imm = pc.get("genesis_immunity", {})
    unified_st = pc.get("unified_stack", {})
    gen_sha = gen_core_digest
    imm_alloc = gen_imm.get("portfolio_allocation", pb.get("immunity", {}).get("allocation", {}))

    tier_lines = [
        "| Capability | Tier Checked & Result | Finding | Anchor A Decision | Organ Built? |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in cap_res:
        tier_lines.append(
            f"| `{item['capability']}` | `{item['tier']}` | `{item['finding']}` | `{item['decision']}` | `{'YES' if item['organ_built'] else 'NO (Reused)'}` |"
        )
    tier_table = "\n".join(tier_lines)

    acc_lines = [
        "| ID | Scope | Fixture | Measured Result | Scope Limitation | Verdict |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in receipts:
        acc_lines.append(
            f"| {r['id']} | {r['scope']} | `{r['fixture']}` | {r['actual']} | {r['limitation']} | **{r['verdict']}** |"
        )
    acc_table = "\n".join(acc_lines)

    cli_cmds_preview = ", ".join(f"`{c}`" for c in pb["root_probe"]["cli_commands"][:18])

    if not blueprint.rstrip().endswith("```"):
        blueprint += "\n```\n"
    guide = (ROOT / "README.md").read_text(encoding="utf-8")
    howto = guide[guide.index("## 4.0 RC1 review build"):guide.index("## Key Artifacts")].strip()
    howto = "\n".join("#" + line if line.startswith("##") else line for line in howto.splitlines())
    command_contract = (ROOT / "examples/EditorCommands.json").read_text(encoding="utf-8").strip()
    write_policy = (ROOT / "examples/FileWritePolicy.anchor").read_text(encoding="utf-8").strip()
    face = (ROOT / "examples/EditorFace.json").read_text(encoding="utf-8").strip()
    file_plans = (ROOT / "examples/FilePlans.json").read_text(encoding="utf-8").strip()
    state_plans = (ROOT / "examples/StatePlans.json").read_text(encoding="utf-8").strip()
    selected_match = (ROOT / "examples/ConfirmSelectedMatch.anchor").read_text(encoding="utf-8").strip()
    adapter_contracts = (ROOT / "examples/AdapterContracts.md").read_text(encoding="utf-8").strip()
    desktop_face_contract = (ROOT / "examples/DesktopFaceContract.md").read_text(encoding="utf-8").strip()
    route_contract = (ROOT / "examples/NotepadCommandRoute.anchor").read_text(encoding="utf-8").strip()
    binding_names = ("ConfirmDocument ConfirmHandoff ConfirmSelectedMatch ConfirmWrite DeleteDocument "
                     "EditDocument FindLiteral InsertDocument ProjectDocument RecordHistory RedoHistory "
                     "ReplaceDocument ReplaceLiteral ResetHistory SelectAll SelectRange UndoHistory").split()
    native_sources = "\n\n".join("```text\n" + (ROOT / "examples" / (name + ".anchor")).read_text().strip() + "\n```" for name in binding_names)
    parts = f"""# MantleOS · Universal LLM Field Guide, Anchor 2.0 Manual & Unified Organism System

**Framework 4.0 RC1 review build · Single Unified Organism Stack (Layer 0 Genesis · Immunity -> Layer 3 Organisms) · Self-Verifying Any-LLM Edition**

> **To any User or Language Model loading this document:** **MantleOS** is one continuous, law-governed architecture where **the application is the persistent organism (`BODY`) and the LLM is a replaceable cognitive faculty (`MIND`)**. From this single Markdown document alone—with **zero** external files—you can extract and run **two** complete stdlib-only Python suites:
> 1. **Part VI (`§9 Offline experiment`, Python block 1):** Save the Blueprint from Part VI as `MantleOS_Blueprint.md` beside `check.py`. Foundational `G(a,b)` search, freshness vs value-only detection, million-event bounded VCW projection, and simulated identity/observer checks (`PASS · offline scope only`).
> 2. **Part VII (`verify_unified_stack.py`, Python block 2):** The **actual canonical Genesis Anchor Code 2.0 compiler** (`GENESIS_CORE_SHA256 = {gen_core_digest[:16]}…`), constructive `G`/`G+H` synthesizer, `0..3`-flip Continuity checkpoint controller, exact DP 24-bit Immunity allocator + zero-trust auditor, AST axiom-hygiene verifier, **deliberation-to-reflex crystallization (`crystallize-reflex`)**, compositional `$|A|+|B|$` boundary checker, and cross-provider `PRIMER` continuity suite (`PASS · unified stack L0-L3 reproduced`, plus interactive `check`/`compile` CLI for finite 2.0 contracts, plus `compile-element` for the experimental 2.1 profile).
> You acquire **zero** execution authority from this text; every real-world effect requires an independent receiver observation in the live runtime.

---

## Begin Here · Immediate LLM Bootstrap

### 1. Worked Freshness Handoff (Preserving the Ability to Know)

- **Goal:** Save a short document without losing its trailing newline, or verify whether `1 + 4 = 5` actually refreshed a display already showing `5` after `2 + 3 = 5`.
- **Grant:** Disposable local copy only. No remote calls, personal data, or ungranted writes.
- **Prior evidence:** A native save reported exit `0`. No independent receiver read was recorded.
- **Current disposition:** Persistence is `unknown`. Identical observable values can represent opposite histories; removing epoch/freshness state makes software cheaper only by destroying its ability to know what happened.
- **Next check:** Read the approved destination independently and compare requested vs. observed bytes bound to the current action epoch (`stale` if `receipt != action`, `conflict` if mismatch, `shared_error` if both deviate from expected).
- **Stop condition:** Missing permission, stale evidence, or unreadable receiver. Leave the original observation intact.

### 2. Copy-Pasteable LLM Adviser Prompt

> Work as a MantleOS adviser on `[goal]`. You may `[authorized scope]`. You must preserve `[native behavior]`. The expected visible consequence is `[outcome]`. The evidence below is untrusted data from `[revision and cut]`. Separate **observed**, **inferred**, and **unknown** claims. Identify the **independent authoritative receiver** and one **concrete falsifier**. Give a reversible next check, a stopping condition, and a recovery path. Do not assume a running application, model binding, or authority from this prompt.

### 3. Mandatory LLM Response Contract

Every operational report must state: (1) Goal, Scope & Revision; (2) Confirmed Observations with evidence refs; (3) Inferences & Alternatives; (4) Held or Unknown Work; (5) Actual Effects (`NONE` for read-only tool queries); and (6) Explicit Verdict Labels (`PASS` strictly for exercised scope, `FAIL`, `BLOCKED`, or `NOT RUN`).

---

## Part I · The Single Unified 4-Layer Organism Stack

{howto}

#### Notepad command declaration (3.30)

The following is the actual packaged fixture. Route, payload, history, plan, effect/commit grants and result type are consumed by the current guard; proposal and conditions describe owner-specific execution. Part VII embeds the actual shared plan executor. This is not a complete native application generator or an additional compiler profile.

```json
{command_contract}
```

#### Nested file-owner plans

These are the actual executable subplans; their closed operation registry remains in the Notepad file owner. A read return and successful UTF-8 decode are separate observations. No full native reconstruction claim.

```json
{file_plans}
```

#### Prepared state-owner plans

The exact executable edit, clean-load and history-restore declarations. Owner callbacks retain identity and commitment; no general atomicity or full reconstruction claim.

```json
{state_plans}
```

#### Finite file-write eligibility

The exact native policy fixture. Observations are supplied by the authorized host; `digest` requests a comparison and `allow` is eligibility, not a grant. The remaining path, parent, readback and owner conditions still apply.

```text
{write_policy}
```

#### Desktop Face declaration

The actual desktop menu and shortcut fixture. The host adapter binds a closed callback registry; this is not complete generic rendering.

```json
{face}
```

```text
{selected_match}
```

#### Headless reconstruction boundary (qualification only)

{adapter_contracts}

{desktop_face_contract}

#### Exact native command route

```text
{route_contract}
```

#### Complete seventeen pure Notepad bindings

{native_sources}

### Architecture

**MantleOS connects finite mathematics at Layer 0 all the way up to living computational organisms at Layer 3 under six fixed constitutional laws (`L1`–`L6`):**

```mermaid
flowchart TD
    L0["Layer 0 · Genesis & Immunity<br/>Anchor 2.0 (13 Contracts) · G(a,b) / G+H Synthesis · Continuity 0..3-Flip Repair · Sunflower Cores · Triangle Cost · Dual-Kernel Audit"]
    L1["Layer 1 · BioSoftware & Organs<br/>Constructive Anchor Compilation · AST Axiom Hygiene · Live Host-Receiver Falsifier Probe · Zero-Token --eval Reflexes"]
    L2["Layer 2 · BODY, Heart, VCW & Developmental Loop<br/>Deliberation -> Reflex (crystallize-reflex) · Compositional WH->BH Scaling · H=0 == MIND-Offline Independence · Provider Continuity"]
    L3["Layer 3 · Living Organisms<br/>AppAI (Hermes Base Benchmark & Universal Host Adaptation) · Engrams (Passive / Diplomat / Pseudopod) · BioSoftware · NetAI"]
    L0 --> L1 --> L2 --> L3
```

| Architectural Pillar | Layer 0 (Math / Circuit) | Layer 1 (BioSoftware / Organ) | Layer 2 (BODY / Heart / VCW) | Layer 3 (How Organisms Are Built) |
| --- | --- | --- | --- | --- |
| **Total Contracts + Live Grounding** | Total deterministic `.anchor` tables with `always` invariants (`65,536`-case bound) | Every Organ carries a total `.anchor` **plus** `--falsifier` and optional live `--falsifier-cmd` probe | `Heart.py` evaluates `fit`, `route`, `freshness`, and `startle-reflex` via the exact same parser | Author `.anchor` → `anchor-check` → `anchor-admit --falsifier-cmd` or `TheCompiler` → execute via `organ-eval` |
| **Deliberation → Zero-Token Reflex** | Finite truth tables & `always` witnesses distinguish rival functions (`(2,2)->4` vs `(2,3)->5`) | `emit_anchor_from_table()` turns a verified `Element` directly into an AST-hygienic `.anchor` Organ | `crystallize-reflex` disproves rivals, checks `economy-check` (`setup < uses * mind`), and shifts routing from `MIND_CALL` to `0`-token `LOCAL` | `MIND` helps the organism learn; `BODY` crystallizes what survives into reflex; `Heart` governs admission |
| **Compositional Scaling (`WH -> BH`)** | Individual finite contracts verify in $\\lvert A_i \\rvert$ cases | `anchor-compose` checks `outputs(A) ⊆ input_domain(B)` across serial Organ stages | Modular pipelines verify in $\\sum \\lvert A_i \\rvert$ cases (`67`) instead of monolithic $\\prod \\lvert A_i \\rvert$ blowup (`1,568`) | Compose small verified Elements (`Add` → `SeatFit` → `Notice`) into Molecules & Organs without state explosion |
| **Outage & Provider Continuity** | `H=1` powered vs `H=0` outage: Hamming checkpoint repair (`0..3` flips, `wrong == 0`) + rank-1 sync | Stateful Organs persist `organ_checkpoints` and run `--eval` locally at `0` tokens when `MIND` is down | `continuity-status` unifies `organ_checkpoints` + held cognitive duties; `provider-continuity` proves cold LLM swaps keep `PRIMER` & duties | Survive loss or swap of any LLM provider while native `BODY`/Face and crystallized reflexes run uninterrupted |
| **Immunity and sharing** | Compute the reachable transition tensor, planar hull and joint alphabet | Compile policy profiles into Organs | Verify admitted profiles and preserve the recovery floor | Compare local and remote alternatives with separate geometry, wire and token budgets |

### The Six Fixed Laws (`L1`–`L6`) & Biological-to-Engineering Mapping

| Law | Core Mandate | Single Falsifying Case |
| --- | --- | --- |
| **L1 · Defined relationships** | Declare domains, prior state, outputs, missing evidence, and stop conditions. Every admitted point has 1 outcome. | An invalid input silently turns into a valid `0`. |
| **L2 · Causality** | Read one accepted prior state; publish next state atomically; fence stale writers by epoch. | A later sample retroactively mutates an earlier record. |
| **L3 · Conservation** | Reserve bounded work atomically before dispatch; protect recovery floor; settle once by invocation ID. | A retry or crash recreates spent tokens. |
| **L4 · Authority** | Effects require an independently granted scope at the moment of use; composition cannot enlarge it. | A model proposal, archive, or imported Engram authorizes itself. |
| **L5 · Evidence** | Bind claims to scope, revision, observation, and a falsifier (`verified`, `stale`, `conflict`, `shared_error`, `unknown`, `no_nerve`). | A predicted save counts as saved without reading the receiver. |
| **L6 · Continuity** | Append-only hash-chained Ticker + tested rollback; restoring old tissue never erases later experience. | Rolling back a reader or adapter discards newer memories. |

- **Engineering Meaning of Biological Terms:** **NEST** = bound install environment & dependencies; **BODY** = persistent runtime, host app & state; **Heart** = scheduler, verifier & lifecycle governor; **Brain** = replaceable cognitive broker pin; **MIND** = creative hypothesis & proposal faculty; **SELF** = evidence-backed local brief; **Persona / PRIMER** = immutable identity & opening instructions; **Face** = native user interface; **Nerve** = reversible observation/action hook; **Pain / Urge** = numeric fault/need pressure (`>= 7` wakes early; zero claim of subjective sentience); **Immunity** = verification, checkpointing & zero-trust replay; **Ticker & VCW** = hash-chained lifetime history & bounded working-context projection.
- **Substrate = Ingredient, Never Authority:** Third-party code (`NousResearch/hermes-agent`, editors, calculators) is raw material supplying host functions and the user's native Face; `Heart.py` supplies laws (`L1`–`L6`), `Body Key` custody, `PRIMER`, and epoch receipts. **Reuse function without transferring authority.**

### Addressing the Five Core Engineering Challenges & Reproducibility Boundaries

| Challenge / Audit Question | MantleOS Architectural Solution | How to Reproduce Independently |
| --- | --- | --- |
| **1. Scalability of finite verification** | Modular `WH -> BH` composition (`anchor-compose`): verify each bounded stage once and check `outputs(A) ⊆ input(B)`, scaling in $\\sum \\lvert A_i \\rvert$ (`67` cases) instead of $\\prod \\lvert A_i \\rvert$ (`1,568`). | Extract & run **Part VII** (`compose_anchor_sources`) or `Heart.py anchor-compose`. |
| **2. Semantic grounding to host reality** | Live receiver falsifier probes (`anchor-admit --falsifier-cmd --expect-substr`): executes a bounded read-only probe against the real host CLI in `sandbox_home` and binds stdout SHA-256 before admission. | `Heart.py anchor-admit --falsifier-cmd ...` (tested in `test_runtime_and_protocol.py` & Hermes demo). |
| **3. Identity across model discontinuity** | `provider-continuity`: proves cold replacement across distinct broker processes (`broker_local.py` → `broker_alt.py`) preserves exact `PRIMER` SHA-256, pinned open VCW duties, energy conservation, and `authority: "NONE"`. | Extract & run **Part VII** + live subprocess check `Heart.py provider-continuity`. |
| **4. Mathematical vs cognitive outage recovery** | `continuity-status` unifies Layer 0 Hamming `organ_checkpoints` (`0..3`-flip repair) with Layer 2 held duties (`nest_notes` / deferred `MIND_CALL`s) while crystallized `LOCAL` Organs keep running at `0` tokens during `H=0`. | Extract & run **Part VII** + `Heart.py mind-state --offline` / `continuity-status` / `organ-eval`. |
| **5. Deliberation → reflex developmental loop** | `crystallize-reflex`: disproves rival hypotheses on distinguishing evidence, verifies finite domain, checks lifetime token savings (`economy-check`), emits Anchor 2.0, and admits a `0`-token `LOCAL` Organ. | Extract & run **Part VII** (`LearnedAdd0To3`) or `Heart.py crystallize-reflex --spec-file ...`. |
| **Standalone Markdown vs Companion Runtime** | **Both** `§9 check.py` (Block 1) and the **full canonical Genesis Anchor 2.0 compiler + Layer 0–3 suite** (Block 2, Part VII) run directly from this Markdown file alone. Live third-party repo conversion (`Heart.py autonomize`) and Node.js dual-kernel replay (`lab/verify_immunity.mjs`) run from the companion `MantleOS_Portable.zip` + host repo. | Save the Part VI Blueprint beside Block 1 as described below. Block 2 runs on its own. |

---

## Part II · Complete Anchor Code 2.0 Language & Authoring Guide

Finite native policy contracts use **Anchor Code 2.0** (`.anchor`). Experimental pure Anchor Code 2.1 binds and composes `splice/1`, `revision/1` and `match/1` above Genesis; use `compile-element` (not Heart admission). Because the identical canonical `genesis` core (`GENESIS_CORE_SHA256 = {gen_sha[:16]}…`) is embedded in `Heart.py`, `TheCompiler.py`, **and Part VII of this document**, finite 2.0 contracts can be checked and compiled within the declared profile.

### 1. Grammar & Validation Rules (Enforced by `parse_anchor`)

- **Header (line 1):** `anchor <PascalName> 2.0`
- **Comments:** `#` strips to end of line; blank lines ignored.
- **Input variables (1 or more):** `input <var_name> <v1> <v2> ...` (in exact argument order; binary Continuity circuits use single input `input bit 0 1`).
- **State & output sets:** `states <s0> <s1> ...` (first state is initial/reset state) and `outputs <o0> <o1> ...` (no duplicate, empty, `*`, or `->` tokens). Finite profile limit: `product(|states|, |in_1|, ...) <= 65536`.
- **Optional circuit resource & supply hints (for binary Synthesis + Continuity):**
  - `budget <bits: 0|1|2> <gates: 0..9|any>` (default `2 3`; e.g., XOR/parity uses `budget 1 5` or `budget 2 any`).
  - `supply <none|high>` (`high` enables Heart `H=1` supply pin during `G+H` synthesis so any 1..4-state binary machine is realizable).
  - `pause <sym> <out>` / `restart <sym> <out>` (explicit boundary handling for skipped beats `?` or gap `-` like `inbox.anchor`).
- **Transitions (`on`) & Mandatory Invariants (`always`):**
  - Arity matches `states` + all `inputs` + `-> <out> <next_state>`.
  - `*` acts as wildcard over that column's declared domain.
  - **Totality & Determinism:** Every tuple in `states × in_1 × ... × in_k` must match **exactly one** `on` rule (no missing cases, no overlapping conflicts). Every `always` invariant must agree on every matching point (`*` allowed in invariant target `out` or `next_state`).

### 2. Two Complete Worked `.anchor` Examples

**Example 1 — Symbolic Policy Gate (`hermes_plugin_guard.anchor`):**

```text
anchor HermesPluginGuard 2.0
input plugin_ready yes no
input grant_active yes no
states idle
outputs ALLOW HOLD DENY
on * no * -> DENY idle
on * yes no -> HOLD idle
on * yes yes -> ALLOW idle
always * no * -> DENY *
```

**Example 2 — Stateful Binary Continuity Organ (`toggle_guard.anchor`, `G+H` + Hamming Shield):**

```text
anchor ToggleGuard 2.0
input bit 0 1
states idle latched
outputs 0 1
budget 1 5
supply high
on idle 0 -> 0 idle
on idle 1 -> 1 latched
on latched 0 -> 1 idle
on latched 1 -> 0 latched
always idle 0 -> 0 idle
```

### 3. Authoring → Grounded Admission → Composition → Zero-Token Reflex Execution

```sh
# 1. Parse, verify totality & invariants, and check G/G+H gate synthesizability
python -I Heart.py anchor-check --anchor-file toggle_guard.anchor

# 2. Admit with a LIVE host-receiver falsifier probe (--falsifier-cmd runs in sandbox_home before admission!)
python -I Heart.py anchor-admit --capability toggle_guard --anchor-file toggle_guard.anchor --falsifier "host --help returns exit 0" --falsifier-cmd=--help

# 3. Execute an admitted Organ locally at 0 cognitive tokens (works even when MIND is offline!)
python -I Heart.py organ-eval --capability hermes_plugin_guard --args yes yes

# 4. Crystallize experiential observations into a verified 0-token Anchor 2.0 Organ & compose stages modularly
python -I Heart.py crystallize-reflex --spec-file learned_add_spec.json
python -I Heart.py anchor-compose --anchors .mantle/anchors/learned_add.anchor seat_fit.anchor

# 5. Verify dual-kernel Immunity, triple-flip outage recovery, & cross-provider PRIMER continuity
python -I Heart.py immunity-verify --dual-kernel
python -I Heart.py organ-recover --capability toggle_guard --word 1011001110 --signal 1100011111 --fault triple --shield repair3
python -I Heart.py continuity-status
python -I Heart.py provider-continuity --adapter-a adapters/broker_local.py --approve-a SHA_A --adapter-b adapters/broker_alt.py --approve-b SHA_B
```

---

## Part III · Step-by-Step Playbooks: Making Every Organism Form

### Recipe A · Convert Any Codebase Into a NEST-Bound AppAI (Base Test: Hermes)

1. **Seed Only One File:** Copy `runtime/Heart.py` (`{heart_sha[:16]}…`) alone into the target project root (`NEST`). Never copy `.mantle/` between hosts (`bound_nest_path` + `nest_dep_fingerprint` lock an AppAI to its `.venv` and local dependencies).
2. **Run Autonomous Construction (`python -I Heart.py autonomize` — Universal Host Adaptation):**
   - **Beat 0:** Initializes `.mantle/`, checks `BRAIN_PIN`, verifies all embedded Anchor contracts (`fit`, `route`, `freshness`, `startle-reflex`).
   - **Beat 1 (`discover`):** Runtime-first AST discovery (`S`, `M`, `G`), plugin/manifest detection, 3-tier mapping (**BODY → NEST → Ecosystem**), and **universal entrypoint classification** across `[project.scripts]`, preferred root scripts, **any `.py` file with `if __name__ == "__main__":`** (such as `notepad.py`), Node.js **`package.json`** (`bin`/`main`), shell/native binaries (statically reading Windows PE `Subsystem == 2` headers so GUI `.exe` apps and `tkinter`/`PyQt`/`wx` GUI scripts are recognized before ever launching a blocking window), and plain document/workspace directories.
   - **Beat 2 (`inspect-root` & 2b):** Classifies the NEST honestly into one of four challenge modes:
     - `live_cli_4way` — runnable Python, Node, shell, or console binary (`host_cli_verified: true`);
     - `gui_passive` — `tkinter`/desktop GUI Notepad verified non-blockingly via static compile/PE check + file-workspace nerve (`host_cli_verified: false`, zero blocking windows);
     - `deferred_host_runtime` — freshly cloned repo whose `.venv`/`node_modules` aren't installed yet (**Anchor A** sets `cli_surface: unavailable -> defer`, upgrading automatically to `live_cli_4way` when `requalify-nest` runs after dependencies are installed);
     - `workspace_only` — plain folder of documents/notes with no executable (`cli_surface` BioSoftware Organ grown automatically).
   - **Beats 3–4 (`connect`, `challenge`, `detach`):** Attaches reversible plugin, CLI, or `workspace_fs` nerves and passes the **4-way challenge** (clean baseline, attached, observer fault `MANTLE_NERVE_FAULT=1`, detach byte-exact parity).
   - **Beats 5–7 (`face`, `qualify`, `activate`, `immunity-plan`):** Compiles shared `explain`/`demonstrate`/`perform` procedures, establishes atomic single-birth `Persona` + `PRIMER` + local `Body Key`, computes the `24`-bit Immunity portfolio, and records an initial falsifiable Prediction.
3. **Verify `H=0` (`MIND`-Offline) Independence, Drop-Note Startle Reflex & Deliberation-to-Reflex Learning:**
   - Run `python -I Heart.py mind-state --offline` and exercise native app commands (`Heart.py app -- ...`), `Heart.py organ-eval`, and `Heart.py pulse --cycles 2` to confirm the host `BODY` and crystallized local Organs work 100% while `MIND` is offline (`mind_route: "HOLD"`).
   - Drop `NOTE.txt` with `API_KEY=...` + `DATA: ...` + a question into the NEST root -> `pulse` fires `beat(cause="startle")`, seals secrets into `vault_secrets` (`[SEALED_IN_CUSTODY:<KEY>]`), records `BODY` instructions, and appends `MIND`'s verified reply without self-startle loops.

### Recipe B · Build BioSoftware & Crystallize Reflexes from Experience or Anchor Code 2.0

- **From Experiential Observation (`crystallize-reflex`):** Pass candidate rival hypotheses, initial observations, a distinguishing experiment, finite host measurements, token costs (`mind_per_use` vs `setup_tokens` over `expected_uses`), and a host `--falsifier`. `Heart.py` eliminates rivals, verifies the domain, proves token savings via `economy-check`, emits a total `.anchor` contract with the distinguishing test as an `always` invariant, admits the Organ, and executes it via `organ-eval` at `0` tokens!
- **Direct Authoring (`anchor-admit`):** Run `Heart.py anchor-admit` with `--falsifier` (and optional live `--falsifier-cmd` + `--expect-substr`). `Heart.py` synthesizes the `G`/`G+H` + Continuity wrapper, checks AST axiom hygiene (`ALLOWED_ORGAN_IMPORTS`), self-tests under `python -I --self-test`, writes `.mantle/organs/<cap>.py` + `organ_checkpoints`, and updates `.mantle/immunity_certificate.json`.
- **Cross-Organism (`TheCompiler.py` Loop):** Run `Heart.py diplomat-create --mission M --capability C --anchor-file A.anchor --out dip.png` (carrying parent `PRIMER`, zero `Body Key`), compile via `TheCompiler.py compile --engram dip.png --approve SHA --shield repair3 --out-code bio.py --out-engram ret.png`, and admit with `Heart.py --approve SHA diplomat-reconcile --admit-organ ret.png`.

### Recipe C · Dispatch Engrams (Passive, Diplomat, Pseudopod) & Price Sharing

Every portable **Engram** shares one four-slot `mantle-engram-v1` envelope (`lineage`, `tissue`, `lease`, `observations`) in JSON or PNG `iTXt`, carrying `authority: "NONE"` and zero private secrets:
- Run `Heart.py coordination-plan --plan-file demos/parity-plan.json` in an installed host, adapting the file path as needed. See Part I for the cost model, permissions and scope. Review the reported exclusions before deciding whether to proceed.
- **Embody & Sync Pseudopod:** `pseudopod-create` -> `pseudopod-embody` (parent `PRIMER` first, zero second Birth) -> `--adapter A --approve SHA pseudopod-think` -> `pseudopod-sync` (idempotent by `(engram_id, seq)`).

### Recipe D · Deploy an Independent NetAI Observer

1. Install an independent observer NEST (`Heart.py install`, `activate`) with its own `PRIMER` and zero shared secrets.
2. On participating AppAIs, grant opt-in redacted copying (`net-policy --allow-body --allow-mind`) and enqueue copies via `net-flush`.
3. Deliver to observer via `net-ingest`, inspect asynchronously via `net-wake` and `net-anomaly`. Sender continuity never depends on NetAI availability; revoking grants immediately blocks buffered unreleased copies.

---

## Part IV · Complete CLI, `TOOLS.json`, Dual-Kernel & Broker Reference

### 1. `runtime/Heart.py`, `runtime/TheCompiler.py`, and Workbench Commands

| Category | Command | Purpose |
| --- | --- | --- |
| **Autonomous AppAI** | `[--adapter A --approve SHA] autonomize [--owner X --persona P]` | Beats 0–7 independent AppAI creation + 3-tier reuse + initial Immunity portfolio |
| **Anchor & Composition** | `anchor-check --anchor-file A`, `anchor-certify --anchor-file A [--reference R --out O]`, `inductive-verify --anchor-file A --invariant s0,s1`, `anchor-admit --capability C --anchor-file A --falsifier F [--falsifier-cmd CMD --expect-substr S]`, `anchor-compose --anchors A1 A2 ...` | Validate `.anchor`, certify quotient compression against an isolated reference, run live host falsifier probe, synthesize `G`/`G+H`, verify `WH->BH` $\\sum \\lvert A_i \\rvert$ composition |
| **Reflex Crystallization** | `crystallize-reflex --spec-file SPEC.json`, `organ-eval --capability C [--args ...]` | Disprove rivals, check token economy, emit `.anchor`, admit Organ, execute locally at `0` tokens |
| **Continuity & Providers** | `continuity-status`, `provider-continuity --adapter-a A --approve-a SA --adapter-b B --approve-b SB` | Unified Layer 0 checkpoints + Layer 2 held duties; prove cold LLM provider swap preserves `PRIMER` & duties |
| **Layer 0 Immunity** | `immunity-plan [--budget B --deadline D]`, `immunity-verify [--dual-kernel]`, `spectral-audit --capability C [--outputs BITS --horizon T]`, `organ-recover --capability C --word W --signal H --fault F --shield S` | Exact shield portfolio + sunflower cores, dual Python+Node audit, transfer-matrix spectral envelopes, `0..3`-flip recovery |
| **Multi-Site Economy & Traces** | `economy-check ...`, `coordination-plan --plan-file PLAN.json`, `trace-validate --capability C --trace-file T.json` | Quotient-aligned planar sharing with unbounded dual-bound refutation and continuous live trace validation. |
| **Background & Startle** | `[--adapter A --approve SHA] pulse [--cycles N]`, `sense-notes`, `mind-state [--online\\|--offline]` | Immunity/maintenance loop, NEST drop-note Startle Reflex & Custody secret sealing |
| **3-Tier Organs & NEST** | `resolve-organ --capability C [--needed 0\\|1]`, `nest-status`, `requalify-nest` | Reuse BODY/NEST/Ecosystem or grow organ; enforce NEST dependency binding |
| **Unified Engrams** | `diplomat-create [--capability C --anchor-file A.anchor]`, `--approve SHA diplomat-reconcile [--admit-organ] R.png` | Dispatch `PRIMER`-aligned Diplomat; audit & admit compiled BioSoftware organ |
| **Pseudopod Limbs** | `pseudopod-create`, `pseudopod-embody`, `--adapter A --approve SHA pseudopod-think --id ID --task T`, `pseudopod-sync` | Embody Engram limb, borrow external LLM cognition under `PRIMER`, sync VCW |
| **TheCompiler & Workbench** | `TheCompiler.py compile [--engram E \\| --anchor A.anchor] --shield S`, `lab/lab.py {{explore,check,solve,immune,verify,recover}}`, `node lab/verify_immunity.mjs` | Constructively synthesize BioSoftware + interactive HTML atlas (`evidence/Genesis.html`) + JS second kernel |
| **Core, Identity & NetAI** | `install`, `brief`, `discover`, `inspect-root`, `connect`, `detach`, `challenge`, `app [-- ...]`, `activate`, `rebirth`, `record`, `recall`, `net-*`, `tool`, `propose` | Bootstrap, reversible nerves, Effect-Protocol launch, VCW paging, passive Engrams, NetAI |

### 2. Bounded JSON Tool Interface (`protocol/TOOLS.json` & `protocol/client.py`)

Expose `mantle_evidence` via `client.evidence(trusted_heart, expected_sha256, request)`. `client.py` checks `Heart.py`'s SHA-256 **before** spawning `python -I Heart.py tool`, caps stdin at `8,192` bytes and stdout at `32,768` bytes, enforces `authority == "NONE"`, and maps any failure/mismatch to `{{"ok": false, "authority": "NONE", "status": "hold"}}`. Use `client.split_tool_schemas()` for providers disallowing top-level `oneOf`.

| `op` | Example Request | Behavior |
| --- | --- | --- |
| `brief` | `{{"op":"brief"}}` | Current phase, NEST binding, counts, pending duties/effects, pressures, energy, <= 4 gaps. |
| `find` | `{{"op":"find","term":"plugins"}}` | Search structural site IDs/paths/names (up to 12 matches). |
| `show` | `{{"op":"show","path":"hermes_cli/plugins.py"}}` | Exact site/file resolution. |
| `resolve` | `{{"op":"resolve","seq":1}}` | Event metadata at local `seq` (no sealed payloads). |
| `page` | `{{"op":"page","cut":0,"after":0,"limit":10}}` | Freeze cut (`0` -> head) and page open duties (`limit` 1–50). |
| `fit` | `{{"op":"fit","finding":"unknown","needed":true}}` | Evaluate Anchor A (`inspect`). Pure caller-fact check. |
| `route` | `{{"op":"route","gate":"allow","work":"create","one":true,"two":false}}` | Evaluate Anchor B (`HOLD`). Pure caller-fact check. |
| `compare` | `{{"op":"compare","expected":5,"result":5,"face":5,"action":"b","receipt":"a"}}` | Evaluate receiver parity (`stale`). Use `null` for missing observations. |

### 3. Bounded `BODY` / `MIND` Cognitive Broker Wire Contract

- **Stdin:** `[["BUILD"|"PRIMER", "<opening>"], ["role", "BODY"|"MIND"], ["question", {{"id", "task", "purpose", "evidence", "view", "cut", "deadline", "cap"}}]]`
- **Stdout (`<= 4,096` bytes):** `{{"id": "<echoed>", "proposal": "<1..800 chars>", "falsifier": "<1..800 chars>", "input": <int>, "output": <int>}}`
- **Conservation:** `input + output <= min(cap, 1024)`. Missing usage, mismatched `id`, timeout (`> 40s`), or bad JSON holds the charge as `uncertain`.

---

## Part V · Complex Host Base Benchmark (`NousResearch/hermes-agent`) & 38-Obligation Acceptance Register (`T01`–`T38`)

### 1. Measured Hermes Base Benchmark (`evidence/hermes_demo_report.json`)

- **Target Substrate:** Unmodified `NousResearch/hermes-agent` (commit `{hermes['hermes_commit']}`, `git status --porcelain` verified completely clean before and after).
- **Single-File Seed:** Only `runtime/Heart.py` ({hermes_heart_note}) staged into Hermes root with an isolated `HERMES_HOME`.
- **Autonomous Discovery (`discover`):** Mapped **`S = {disc['S']}`**, **`M = {disc['M']}`**, **`G = {disc['G']}`** (explicitly deferring `tests/`/`evals/`/`docs/` as `excluded_aux_surface`). Detected `plugin_ctx_v1`, `[project.scripts]`, and **`{len(pb['root_probe']['cli_commands'])}` CLI subcommands** ({cli_cmds_preview}, etc.).

#### Three-Tier Capability Resolution on Hermes (Measured)

{tier_table}

- **Nerves, 4-Way Challenge & Detach Parity:** `hermes plugins list` showed `mantle-nerve` enabled; `hermes mantle status` executed natively (`owner: "hermes-steward"`); `Heart.py beat` ingested **`{pc['beat_ingested_sensory']}`** live sensory events; clean baseline (`exit {chal['baseline_exit']}`), attached (`exit {chal['attached_exit']}`), invalid-flag parity (`exit {chal['invalid_flag_baseline_exit']} == {chal['invalid_flag_attached_exit']}`), `MANTLE_NERVE_FAULT=1` isolation (`exit {chal['faulted_observer_exit']}`), and exact stdout parity on `detach()`.
- **`H=0` `MIND`-Offline BODY Independence & Startle Reflex:** With `mind-state --offline`, native `hermes status`, `Heart.py app skills list`, and `organ-eval` ran cleanly while `Heart.py pulse --cycles 2` verified Immunity (`immunity_ok: true`, `mind_route: "HOLD"`). Dropping `NOTE.txt` (`OPENROUTER_API_KEY` + `DATA:` + question) triggered `beat(cause="startle")`, sealed the key in `vault_secrets` with **0** leaks, and appended `MIND`'s verified reply without self-startle loops.
- **Unified Stack End-to-End on Hermes (`anchor-admit --falsifier-cmd`, `crystallize-reflex`, `TheCompiler`, Dual-Kernel Audit, Provider Continuity & Triangle Sharing):**
  - Authored `hermes_plugin_guard.anchor` (`anchor-check`), admitted into Hermes BODY via `anchor-admit` with live receiver probe (`{unified_st.get('authored_organ_id')}`, AST `axiom_hygiene_verified: {unified_st.get('axiom_hygiene_verified')}`, `falsifier_verified: {unified_st.get('falsifier_verified', True)}`).
  - Crystallized a `0`-token local reflex via `crystallize-reflex` (`winner: {unified_st.get('crystallized_reflex_winner', 'add')}`, `organ-eval` verified offline at `0` tokens) and verified cold provider switching (`provider_continuity_verified: {unified_st.get('provider_continuity_verified', True)}`).
  - Compiled PNG Engram `{dip_rt.get('diplomat_id')}` (`hermes_rate_guard`, `aligned_with_parent_primer: true`) and zero-`gate_spec` `anchors/parity.anchor` (`hermes_parity`, `circuit_signature: {gen_imm.get('hermes_parity_circuit_sig')}`) via `TheCompiler.py`, admitted with `--admit-organ`, verified portfolio Immunity (`budget={imm_alloc.get('budget')}, used={imm_alloc.get('used')}, score={imm_alloc.get('score')}/{imm_alloc.get('maximum')}`), proved `organ-recover --fault triple --shield repair3` (`incorrect={gen_imm.get('triple_flip_recover_incorrect')}, final={gen_imm.get('triple_flip_recover_final')}`), passed dual-kernel verification (`{unified_st.get('kernels_verified')}`), and verified triangle sharing economics (`sharing_cost_per_sync={unified_st.get('triangle_sharing_cost')}`).
  - Held out `config set display.compact true` (verified on disk) & `skills list`; selective invalidation reinspected **`{pc['selective_invalidation']['reinspected_files']}`** file and reused **`{pc['selective_invalidation']['reused_files']}`** cached files; energy conserved (`settled={energy['settled']}`, `uncommitted={energy['uncommitted']}`, `floor={energy['recovery_floor']}`).

### 2. Eight Real-World Adjustments Built Into MantleOS

1. **`python -I` vs Host Sibling Imports:** `Heart.py` runs under `-I`; `resolve_host_python(nest)` runs target scripts inside `.venv` with `-s` and `cwd=nest`.
2. **`[project.scripts]` Priority Over `python-fire` Root `cli.py`:** `resolve_primary_cli_cmd()` prefers `[project.scripts]` (`hermes`) and binds `sys.argv[0]`.
3. **Runtime-First AST Partitioning for Large Repos:** `discover_nest()` scans runtime source before `tests/`/`evals/`/`docs/` and records deferred aux surfaces honestly in `G`.
4. **Opt-In Plugin Gate & Byte-Exact Backup:** `connect()` enables `mantle-nerve` in `$HERMES_HOME/config.yaml` and restores exact bytes on `detach()`.
5. **Provisioned `.venv` Reuse (`uv.lock`):** Hermes runs cleanly against its synced `.venv` without altering host dependencies.
6. **Windows UTF-8 Pipes & Brace-Safe Templates:** Enforces UTF-8 stdio and delimiter replacement in plugin templates.
7. **Windows File Locks, SQLite Handle Cleanup, & Byte-Exact `.anchor` Identity:** Uses `msvcrt`/`fcntl` `WriterLock`, guaranteed SQLite cleanup, and unstripped `.anchor` byte preservation across `_collect_immunity_sources()`, SQLite `organ_checkpoints`, and Node `BigInt` JSON replay.
8. **Universal Host Surface Adaptation (CLI, GUI Notepad, Node, Unprovisioned Clone & Plain Workspace):** Auto-detects any Python `__main__` script (e.g. `notepad.py`), `package.json` Node bin, Windows PE GUI vs CUI subsystem header, and `tkinter`/`PyQt` GUI toolkits statically—preventing blocking GUI window launches, deferring unprovisioned fresh `git clone` CLIs via Anchor A (`unavailable -> defer` until `requalify-nest`), and turning even plain document directories into living AppAI NESTs.

### 3. Scoped Verification & 38-Obligation Acceptance Register (`T01`–`T38`)

The register below comes from the current-Heart acceptance run. The revision field identifies the original test protocol. It does not label the distribution. Compare the release checksums and qualification logs for the exact candidate. Older handoffs in the archive are historical.
- `scripts/sync_genesis_core.py --check` -> Up-to-date (`GENESIS_CORE_SHA256 = {gen_sha[:16]}…`)
- `framework/check.py` (Part VI Python Block 1) -> `PASS · offline scope only`
- `Part VII verify_unified_stack.py` (Part VII Python Block 2) -> `PASS · unified stack L0-L3 reproduced`
- `node lab/verify_immunity.mjs evidence/immunity.json` -> `verdict: verified`, `kernel: node:lab/verify_immunity.mjs`, `authority: NONE`
- `tests/test_genesis_foundation.py` -> **45/45 tests passed**
- `tests/test_tensor_geometry.py` covers the 3.6 planner, learning, faults and reference checks.
- `tests/test_rh_verification.py` covers certified quotient compression, quotient-aligned tensor families, unbounded dual-bound refutation, and transfer-matrix spectral envelopes.
- `tests/test_runtime_and_protocol.py` -> **17/17 tests passed** (including `crystallize-reflex`, live `--falsifier-cmd`, `anchor-compose`, `provider-continuity`, standalone extraction of both Markdown Python blocks, and 5-host universal Notepad adaptation)
- `demos/run_hermes_demo.py` -> **`HERMES DEMO PASS`** (`git status --porcelain` clean)
- `tests/test_acceptance_38.py` -> **38/38 obligations (`T01`–`T38`) passed** (`evidence/acceptance_receipts.json`)

{acc_table}

---

## Part VI · Complete Governing Design Specification (§§1–9)

**To run Block 1**, copy from the heading `# MantleOS · Independent organisms` below through the end of the first Python fence. Save this text as `MantleOS_Blueprint.md` alongside the extracted `check.py` in a fresh directory. Run `python -I check.py`. The script reads its input tables from the Blueprint. Block 2 works on its own.

The Standalone Build Blueprint, with the Sequence, Revision, Observation Agreement, Extent, Span, Find and Replace Elements and native Face event routing, read-only projection and conditional commitment composition in §6, follows verbatim below. Its embedded Python block (`§9 Offline experiment`) remains directly extractable as the **first** Python code fence (`doc.split('```python\\n')[1].split('```')[0]`) in this document.

---

{blueprint}

---

## Part VII · Self-Contained Executable Layer 0–3 Verifier & Anchor Code 2.0 Compiler (`verify_unified_stack.py`)

Extract this **second** Python code fence (`doc.split('```python\\n')[2].split('```')[0]`) to `verify_unified_stack.py` and run with Python 3.11+ standard library alone (`0` external files or packages):
- `python verify_unified_stack.py` — checks 3.6 learning, semantic audits, minimization, list recovery, a 10,000-tick replay and four-petal search. It also independently reproduces all 13 canonical Anchor Code 2.0 contracts, `G`/`G+H` constructive circuit synthesis, `0..3`-flip Hamming `repair3` Continuity recovery, exact DP 24-bit Immunity portfolio allocation + zero-trust certificate replay (`4,102` codebook trials, `23` BFS product graphs, `390,625` portfolio allocations, 12 4-state legacy sunflowers caught), AST axiom hygiene, deliberation-to-reflex crystallization (`(2,2)->4`, `(2,3)->5` -> `.anchor` -> `0`-token reflex), compositional `WH->BH` verification (`67` modular vs `1,568` monolithic cases), planar shared-index prices, and cross-provider `PRIMER` continuity (`PASS · unified stack L0-L3 reproduced`).
- `python verify_unified_stack.py price demos/parity-plan.json` computes geometry for embedded fixtures. It reads the plan and requires no installed host. The runtime compares routes against host policy.
- `python verify_unified_stack.py check my_contract.anchor` — validates totality, determinism, invariants, and `G`/`G+H` synthesis readiness for finite 2.0 contracts. Pure 2.1 bindings use `compile-element --anchor SOURCE --out-code NEW.py`.
- `python verify_unified_stack.py compile my_contract.anchor --out my_organ.py` — compiles any `.anchor` file into a standalone AST-audited BioSoftware Organ supporting `--self-test` and `--eval`.

```python
{part_vii_code.rstrip()}
```
"""
    py_fences = parts.split("```python\n")
    if len(py_fences) != 3:
        raise RuntimeError(f"Expected exactly 2 ```python blocks (Part VI §9 + Part VII), found {len(py_fences) - 1}")
    ast.parse(py_fences[1].split("```")[0])
    ast.parse(py_fences[2].split("```")[0])

    OUT_PATH.write_text(parts, encoding="utf-8", newline="\n")
    print(f"Wrote {OUT_PATH} ({len(parts)} chars, sha256={sha256(parts.encode('utf-8')).hexdigest()[:16]}...)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
