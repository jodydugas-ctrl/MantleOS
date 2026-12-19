"""MantleOS Genesis • finite Anchor compiler and reproducible experiments."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from genesis import continuity, immunity, supply as heart  # noqa: E402
from genesis.anchor import load, verify  # noqa: E402
from genesis.audit import verify as verify_certificate  # noqa: E402
from genesis.circuits import G, NAMES, distinguish, search, signature  # noqa: E402
from genesis.closure import audit, by_gate_count, close, complete, optimal  # noqa: E402
from genesis.supply import compile_anchor as _raw_compile_anchor, describe_circuit as describe  # noqa: E402

ANCHORS_DIR = ROOT / "anchors"
LAB_DIR = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / "evidence"


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def compile_anchor(anchor, op=G, supply=None):
    res = _raw_compile_anchor(anchor, op=op, supply=supply)
    res.pop("circuit", None)
    return res


def replay(rows, word):
    state, outputs = 0, []
    for x in word:
        y, state = rows[state][int(x)]
        outputs.append(str(y))
    return "".join(outputs)


def challenges(examples):
    histogram = Counter()
    longest = []
    depth = 0
    for left, right in combinations(sorted(examples), 2):
        word = distinguish(left, right)
        require(word is not None, "Duplicate behavior in catalogue")
        histogram[len(word)] += 1
        if len(word) > depth:
            depth = len(word)
            longest.clear()
        if len(word) == depth:
            longest.append(
                dict(
                    left=signature(left),
                    right=signature(right),
                    word=word,
                    outputs=[replay(left, word), replay(right, word)],
                )
            )
    return dict(
        shortest_witness_lengths=dict(sorted(histogram.items())), hardest=longest
    )


def experiments():
    bounded = search(gates=3)
    original = bounded.original
    check = search()
    baseline = dict(
        wirings=sum(original.values()),
        behaviors=len(original),
        expanded_wirings=sum(check.counts.values()),
        expanded_behaviors=len(check.best),
        cheaper=sum(check.best[key].cost < 4 for key in original),
    )
    require(
        tuple(baseline.values()) == (3600, 48, 19234, 57, 18), "3.1 baseline changed"
    )
    operations = []
    for i, name in enumerate(NAMES):
        op = f"{i:04b}"
        trial = search(op)
        audit(trial.best)
        operations.append(
            dict(
                op=op,
                name=name,
                behaviors=len(trial.best),
                original_overlap=len(trial.best.keys() & original.keys()),
            )
        )
    audit(bounded.best)
    all_g, rounds = complete()
    audit(all_g)
    forward, prefix = by_gate_count(5)
    smallest, totals = optimal()
    audit(smallest)
    require(
        prefix == totals[:6]
        and all(len(smallest[key].gates) == len(c.gates) for key, c in forward.items()),
        "Forward and backward minima disagree",
    )
    require(
        set(bounded.best) == {key for key, c in smallest.items() if len(c.gates) <= 3},
        "Independent searches disagree",
    )
    require(smallest.keys() == all_g.keys(), "Incomplete mathematical closure")
    supports = {n for n in range(256) if any(n & ~tap == 0 for tap in (170, 204, 240))}
    require(supports == set(close()[0]), "Closure does not attain the support bound")
    anchors = {}
    for file in sorted(ANCHORS_DIR.glob("*.anchor")):
        rule = load(file)
        if len(rule.inputs) > 1:
            anchors[rule.name] = dict(
                cases=len(rule.table), status="total and deterministic"
            )
        else:
            anchors[rule.name] = compile_anchor(
                rule, "0110" if file.stem == "parity-xor" else G
            )
    atlas = []
    for key in sorted(all_g, key=lambda k: (len(k), k)):
        circuit = smallest[key]
        if key in bounded.best and len(bounded.best[key].gates) == len(circuit.gates):
            circuit = bounded.best[key]
        atlas.append(
            dict(
                id=signature(key),
                rows=key,
                original=key in original,
                minimum_proven=True,
                **describe(circuit),
            )
        )
    findings = heart.survey()
    ranks = Counter()
    lengths = Counter()
    for group in findings["census"]:
        ranks.update(group["minimum_rank"])
        lengths.update(group["reset_lengths"])
    recovery = dict(
        ranks=dict(sorted(ranks.items())),
        shortest_reset=dict(sorted(lengths.items())),
        codebooks={n: continuity.codebook(n) for n in range(1, 5)},
        scenarios={},
    )
    findings["comparisons"] = {}
    for name in (
        "parity",
        "remember",
        "rhythm",
        "count-four",
        "fourth",
        "inbox",
        "echo",
        "long-reset",
    ):
        rule = load(ANCHORS_DIR / (name + ".anchor"))
        powered = compile_anchor(rule, G, "high")
        original = compile_anchor(rule, G, "none")
        findings["comparisons"][rule.name] = dict(
            high=powered, none=original, rows=rule.binary()
        )
        recovery_circuit, _ = heart.synthesize(rule.binary(), rule.bits, rule.gates)
        word = "1010111011101" if name == "long-reset" else "1000001000"
        signal = "1110" + "1" * (len(word) - 4)
        recovery["scenarios"][rule.name] = {
            fault: continuity.recover(
                rule.binary(), recovery_circuit, word, signal, fault
            )
            for fault in ("none", "single", "double", "erase")
        }
    parity = load(ANCHORS_DIR / "parity.anchor")
    circuit, _ = heart.synthesize(parity.binary(), 2, None)
    findings["interruption"] = heart.trace(circuit, "1000001000", "1110111111")
    report = dict(
        profile="Genesis finite 2.0",
        heart=findings,
        continuity=recovery,
        baseline=baseline,
        operations=operations,
        search_layers=bounded.layers,
        exhaustive_wirings=sum(bounded.counts.values()),
        behaviors_by_gate_budget=totals,
        closure_sizes=rounds,
        column_triples=rounds[-1] ** 3,
        behaviors=len(atlas),
        by_state_count=dict(sorted(Counter(map(len, all_g)).items())),
        probes=challenges(bounded.best),
        anchors=anchors,
    )
    return report, atlas


def publish(directory):
    report, atlas = experiments()
    document = immunity.certificate()
    report["immunity_check"] = verify_certificate(document)
    directory.mkdir(parents=True, exist_ok=True)
    template = (LAB_DIR / "lab.template.html").read_text(encoding="utf-8")
    template = template.replace(
        "@@CONTINUITY@@", (LAB_DIR / "continuity.js").read_text(encoding="utf-8")
    )
    template = template.replace(
        "@@HEART@@", json.dumps(heart.browser_library(), separators=(",", ":"))
    )
    template = template.replace(
        "@@IMMUNITY_JS@@", (LAB_DIR / "immunity.js").read_text(encoding="utf-8")
    )
    for name, data in [
        ("experiment", report),
        ("atlas", atlas),
        ("immunity", document),
    ]:
        browser_data = data
        if name == "immunity":
            browser_data = json.loads(json.dumps(data))
            for item in browser_data["items"]:
                natural = item["natural"]
                natural["recovered_words"] = list(map(str, natural["recovered_words"]))
        encoded = json.dumps(browser_data, ensure_ascii=False, separators=(",", ":"))
        template = template.replace(
            "@@" + name.upper() + "@@", encoded.replace("<", "\\u003c")
        )
        (directory / (name + ".json")).write_text(
            json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    (directory / "Genesis.html").write_text(template, encoding="utf-8", newline="\n")
    summary = {
        key: report[key]
        for key in (
            "baseline",
            "behaviors_by_gate_budget",
            "closure_sizes",
            "behaviors",
        )
    }
    summary["heart"] = report["heart"]["families"][-1]
    summary["continuity"] = report["continuity"]["ranks"]
    summary["immunity"] = report["immunity_check"]
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    explore = commands.add_parser(
        "explore", help="rebuild the report, atlas and offline explorer"
    )
    explore.add_argument("--out", type=Path, default=DEFAULT_OUT)
    for command in ("check", "solve", "run"):
        sub = commands.add_parser(command)
        sub.add_argument("file", type=Path)
        if command == "solve":
            sub.add_argument(
                "--supply", choices=("none", "high"), help="override the Anchor supply"
            )
            sub.add_argument(
                "--op", default=G, help="four truth bits in 00 01 10 11 order"
            )
        if command == "run":
            sub.add_argument(
                "values", nargs="+", help="a stream, or one token per policy input"
            )
    trace = commands.add_parser(
        "trace", help="simulate a high-supply G circuit under interruptions"
    )
    trace.add_argument("file", type=Path)
    trace.add_argument("word")
    trace.add_argument("--signal", help="one H value per input tick, default all high")
    recover = commands.add_parser(
        "recover", help="recover a binary Heart circuit from an outage"
    )
    recover.add_argument("file", type=Path)
    recover.add_argument("word")
    recover.add_argument("--signal", required=True)
    recover.add_argument(
        "--fault",
        choices=("none", "single", "double", "triple", "erase"),
        default="none",
    )
    recover.add_argument(
        "--shield", choices=("legacy", *immunity.SHIELDS), default="legacy"
    )
    immune = commands.add_parser(
        "immune", help="allocate checkpoint bits and verify the eight-Anchor portfolio"
    )
    immune.add_argument("--budget", type=int, default=24)
    immune.add_argument("--deadline", type=int, default=16)
    immune.add_argument("--out", type=Path, help="write a portable JSON certificate")
    verify_file = commands.add_parser(
        "verify", help="independently check an immunity certificate"
    )
    verify_file.add_argument("file", type=Path)
    probe = commands.add_parser("probe", help="find a shortest separating binary input")
    probe.add_argument("left", type=Path)
    probe.add_argument("right", type=Path)
    options = parser.parse_args()
    try:
        if options.command == "explore":
            result = publish(options.out)
        elif options.command == "immune":
            document = immunity.certificate(options.budget, options.deadline)
            result = dict(
                check=verify_certificate(document),
                allocation=document["allocation"],
                order=[entry["anchor"] for entry in document["items"]],
            )
            if options.out:
                with options.out.open("x", encoding="utf-8") as out:
                    json.dump(document, out, indent=2)
                    out.write("\n")
        elif options.command == "verify":
            result = verify_certificate(
                json.loads(options.file.read_text(encoding="utf-8-sig"))
            )
        elif options.command == "probe":
            a, b = load(options.left).binary(), load(options.right).binary()
            word = distinguish(a, b)
            result = dict(
                equivalent=word is None,
                word=word,
                outputs=None if word is None else [replay(a, word), replay(b, word)],
            )
        else:
            rule = load(options.file)
            if options.command == "check":
                result = dict(
                    name=rule.name,
                    cases=len(rule.table),
                    status="total and deterministic",
                )
            elif options.command == "solve":
                result = compile_anchor(rule, options.op, options.supply)
            elif options.command in ("trace", "recover"):
                circuit, info = heart.synthesize(rule.binary(), rule.bits, rule.gates)
                if circuit is None:
                    raise ValueError(info["status"])
                require(verify(rule, circuit)["equivalent"], "Nominal circuit mismatch")
                signal = (
                    "1" * len(options.word)
                    if options.signal is None
                    else options.signal
                )
                if options.command == "recover":
                    result = continuity.recover(
                        rule.binary(),
                        circuit,
                        options.word,
                        signal,
                        options.fault,
                        options.shield,
                    )
                else:
                    result = heart.trace(circuit, options.word, signal)
                result["implementation"] = describe(circuit)
            elif len(rule.inputs) == 1:
                state = rule.states[0]
                trace = []
                tokens = (
                    list(options.values[0])
                    if len(options.values) == 1
                    and all(
                        len(x) == 1
                        for x in (*next(iter(rule.inputs.values())), *rule.boundaries)
                    )
                    else options.values
                )
                for x in tokens:
                    y, after = rule.table[state, x]
                    trace.append(dict(before=state, input=x, output=y, after=after))
                    state = after
                result = trace
            else:
                y, after = rule.table[(rule.states[0], *options.values)]
                result = dict(output=y, after=after)
    except (ValueError, OSError, KeyError) as error:
        parser.error(f"Invalid input or Anchor: {error}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
