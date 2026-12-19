#!/usr/bin/env python3
"""MantleOS TheCompiler — Constructive Genesis-Powered BioSoftware & Organ Compiler.

Built directly on Layer 0 (MantleOS-Genesis · Immunity):
1. Parses Anchor Code 2.0 contracts (.anchor or converted from JSON anchor_spec).
2. Constructively synthesizes verified G(a,b) / G+H circuits directly from Anchors
   with zero pre-wired gate tables required, verified via BFS equivalence (anchor.verify).
3. Assesses fault immunity (0..3 bit flips) and wraps stateful BioSoftware inside
   a Continuity Controller with Hamming checkpoint repair & observational sync.
4. Emits standalone dependency-free BioSoftware Micro Code + an audited Return Engram
   (mantle-engram-v1 JSON or PNG iTXt) with authority=NONE and zero Body Key.

Standard library only (Python 3.11+).
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import time
from typing import Any
import zlib

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

COMPILER_VERSION = "3.6.0-tensor-geometry"


class CompilerError(Exception):
    """Raised when an Engram, Anchor, synthesis, or Immunity check fails."""


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def canonical_bytes(obj: Any) -> bytes:
    return canonical_json(obj).encode("utf-8")


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def encode_engram_png(payload: dict[str, Any]) -> bytes:
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = _png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
    idat = _png_chunk(b"IDAT", zlib.compress(b"\x00\x30\x70\xc0\xff"))
    itxt = _png_chunk(b"iTXt", b"MantleOSEngram\x00\x00\x00\x00\x00" + canonical_bytes(payload))
    iend = _png_chunk(b"IEND", b"")
    return sig + ihdr + idat + itxt + iend


def decode_engram_png(png_bytes: bytes) -> dict[str, Any]:
    if not png_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raise CompilerError("Invalid PNG signature")
    pos = 8
    while pos + 8 <= len(png_bytes):
        length = struct.unpack(">I", png_bytes[pos:pos + 4])[0]
        ctype = png_bytes[pos + 4:pos + 8]
        data = png_bytes[pos + 8:pos + 8 + length]
        crc_expected = struct.unpack(">I", png_bytes[pos + 8 + length:pos + 12 + length])[0]
        crc_actual = zlib.crc32(ctype + data) & 0xFFFFFFFF
        if crc_actual != crc_expected:
            raise CompilerError(f"Corrupted PNG chunk CRC for {ctype!r}")
        if ctype == b"iTXt" and data.startswith(b"MantleOSEngram\x00"):
            parts = data.split(b"\x00", 5)
            if len(parts) == 6:
                return json.loads(parts[5].decode("utf-8"))
        pos += 12 + length
    raise CompilerError("No MantleOSEngram iTXt chunk in PNG")


# === BEGIN GENESIS FOUNDATION CORE ===
GENESIS_CORE_SHA256 = "ca9ac481c9c67b47a07b7a2faaf967e3a9a3267dbc22be5d090719be4796d0f6"
from fractions import Fraction
from fractions import Fraction as Q
from functools import cache, lru_cache
from itertools import combinations, combinations_with_replacement, permutations, product
from math import prod
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from hashlib import sha256
import json
from pathlib import Path
import re

EMBEDDED_ANCHORS: dict[str, str] = {
    'count-four': 'anchor CountFour 2.0\n# Emit on each fourth high, even when separated by long quiet periods.\ninput x 0 1\nstates zero one two three\noutputs 0 1\nsupply high\nbudget 2 any\non zero 0 -> 0 zero\non one 0 -> 0 one\non two 0 -> 0 two\non three 0 -> 0 three\non zero 1 -> 0 one\non one 1 -> 0 two\non two 1 -> 0 three\non three 1 -> 1 zero\nalways * 0 -> 0 *\n',
    'echo': 'anchor Echo 2.0\ninput x 0 1\nstates clear pending\noutputs 0 1\nbudget 1 0\non clear 0 -> 0 clear\non clear 1 -> 0 pending\non pending 0 -> 1 clear\non pending 1 -> 1 pending\n',
    'fit': 'anchor Fit 2.0\ninput finding verified denied unavailable broken unknown absent\ninput needed yes no\nstates idle\noutputs reuse refuse defer repair inspect propose stop\non * denied * -> refuse idle\non * verified yes -> reuse idle\non * unavailable yes -> defer idle\non * broken yes -> repair idle\non * unknown yes -> inspect idle\non * absent yes -> propose idle\non * verified no -> stop idle\non * unavailable no -> stop idle\non * broken no -> stop idle\non * unknown no -> stop idle\non * absent no -> stop idle\nalways * denied * -> refuse *\n',
    'fourth': 'anchor Fourth 2.0\n# Emit on every fourth consecutive high. Low rearms immediately.\ninput x 0 1\nstates start first second third\noutputs 0 1\nbudget 2 4\non * 0 -> 0 start\non start 1 -> 0 first\non first 1 -> 0 second\non second 1 -> 0 third\non third 1 -> 1 start\nalways * 0 -> 0 start\n',
    'freshness': 'anchor Freshness 2.0\ninput internal yes no\ninput face yes no\ninput epoch_match yes no\ninput face_eq_internal yes no\ninput matches_expected yes no\nstates idle\noutputs no_nerve unknown stale conflict shared_error verified\non * no yes * * * -> no_nerve idle\non * no no * * * -> unknown idle\non * yes no * * * -> unknown idle\non * yes yes no * * -> stale idle\non * yes yes yes no * -> conflict idle\non * yes yes yes yes no -> shared_error idle\non * yes yes yes yes yes -> verified idle\nalways * yes yes no * * -> stale *\nalways * no yes * * * -> no_nerve *\n',
    'inbox': 'anchor Inbox 2.0\n# Signal once on a trailing 100. A missing observation breaks continuity.\ninput x 0 1\nstates idle active gap\noutputs 0 1 hold\nbudget 2 2\npause - 0\nrestart ? hold\non * 1 -> 0 active\non idle 0 -> 0 idle\non active 0 -> 0 gap\non gap 0 -> 1 idle\nalways * 1 -> 0 active\n',
    'long-reset': 'anchor LongReset 2.0\n# Four states on a cycle under 1. Zero merges only D into A.\ninput x 0 1\nstates A B C D\noutputs 0 1\nsupply high\nbudget 2 any\non A 0 -> 0 A\non B 0 -> 0 B\non C 0 -> 0 C\non D 0 -> 1 A\non A 1 -> 0 B\non B 1 -> 0 C\non C 1 -> 0 D\non D 1 -> 1 A\n',
    'parity-xor': 'anchor ParityXor 2.0\n# Same behavior, tighter budget. Try lab.py solve ... --op 0110\ninput x 0 1\nstates even odd\noutputs 0 1\nbudget 1 1\non even 0 -> 0 even\non even 1 -> 1 odd\non odd 0 -> 1 odd\non odd 1 -> 0 even\nalways odd 0 -> 1 odd\n',
    'parity': 'anchor Parity 2.0\n# Output the parity of every high seen since reset, including this sample.\ninput x 0 1\nstates even odd\noutputs 0 1\nbudget 2 any\non even 0 -> 0 even\non even 1 -> 1 odd\non odd 0 -> 1 odd\non odd 1 -> 0 even\nalways odd 0 -> 1 odd\n',
    'remember': 'anchor Remember 2.0\n# Hold the first observed high until reset.\ninput x 0 1\nstates clear seen\noutputs 0 1\nsupply high\nbudget 1 any\non clear 0 -> 0 clear\non clear 1 -> 1 seen\non seen * -> 1 seen\nalways seen * -> 1 seen\n',
    'rhythm': 'anchor Rhythm 2.0\n# Alternate on every tick, regardless of external activity.\ninput x 0 1\nstates ready quiet\noutputs 0 1\nsupply high\nbudget 1 1\non ready * -> 1 quiet\non quiet * -> 0 ready\n',
    'route': 'anchor Route 2.0\ninput gate deny hold allow\ninput work reflex judge create\ninput one ready down\ninput two ready down\nstates idle\noutputs DENY HOLD LOCAL BODY_CALL MIND_CALL\non * deny * * * -> DENY idle\non * hold * * * -> HOLD idle\non * allow reflex * * -> LOCAL idle\non * allow judge ready * -> BODY_CALL idle\non * allow judge down * -> HOLD idle\non * allow create * ready -> MIND_CALL idle\non * allow create * down -> HOLD idle\nalways * deny * * * -> DENY *\nalways * hold * * * -> HOLD *\n',
    'startle-reflex': 'anchor StartleReflex 2.0\ninput digest_changed yes no\ninput self_authored yes no\ninput has_secret yes no\ninput mind_ready yes no\nstates idle\noutputs IGNORE SEAL_AND_WAKE_MIND SEAL_AND_HOLD_DUTY WAKE_MIND HOLD_DUTY\non * no * * * -> IGNORE idle\non * yes yes * * -> IGNORE idle\non * yes no yes yes -> SEAL_AND_WAKE_MIND idle\non * yes no yes no -> SEAL_AND_HOLD_DUTY idle\non * yes no no yes -> WAKE_MIND idle\non * yes no no no -> HOLD_DUTY idle\nalways * no * * * -> IGNORE *\nalways * yes yes * * -> IGNORE *\n',
}

def _load_anchor_with_bytes(path_or_stem):
    p = Path(path_or_stem)
    if p.is_file():
        raw = p.read_bytes()
        return parse_anchor(raw.decode("utf-8-sig")), raw, p.name
    stem = p.stem
    if stem in EMBEDDED_ANCHORS:
        txt = EMBEDDED_ANCHORS[stem]
        return parse_anchor(txt), txt.encode("utf-8"), f"{stem}.anchor"
    raise FileNotFoundError(str(path_or_stem))

# --- genesis/circuits.py ---
G = "0010"  # truth bits in 00, 01, 10, 11 order
NAMES = (
    "zero",
    "AND",
    "a AND NOT b",
    "a",
    "b AND NOT a",
    "b",
    "XOR",
    "OR",
    "NOR",
    "XNOR",
    "NOT b",
    "b implies a",
    "NOT a",
    "a implies b",
    "NAND",
    "one",
)


def canonical(rows):
    """Minimize a complete binary Mealy machine, then number from reset in BFS order."""
    groups = (0,) * len(rows)
    while True:
        labels = {}
        new_groups = []
        for row in rows:
            label = tuple((y, groups[t]) for y, t in row)
            new_groups.append(labels.setdefault(label, len(labels)))
        if tuple(new_groups) == groups:
            break
        groups = tuple(new_groups)

    pending = deque([0])
    seen = {groups[0]: 0}
    result = []
    while pending:
        edges = []
        for output, target in rows[pending.popleft()]:
            if groups[target] not in seen:
                seen[groups[target]] = len(seen)
                pending.append(target)
            edges.append((output, seen[groups[target]]))
        result.append(tuple(edges))
    return tuple(result)


def signature(rows):
    return ".".join("".join(f"{y}{t}" for y, t in row) for row in rows)


def distinguish(left, right):
    """Shortest distinguishing word, or None for observational equivalence."""
    pending = deque([(0, 0, "")])
    seen = {(0, 0)}
    while pending:
        a, b, word = pending.popleft()
        for bit in (0, 1):
            y, u = left[a][bit]
            z, v = right[b][bit]
            extended = word + str(bit)
            if y != z:
                return extended
            if (u, v) not in seen:
                seen.add((u, v))
                pending.append((u, v, extended))
    return None


@dataclass(frozen=True)
class Circuit:
    op: str
    gates: tuple
    wires: tuple
    out: int
    heart: bool = False

    @property
    def cost(self):
        return len(self.gates) + len(self.wires)

    def step(self, state, bit, high=1):
        # Scalar interpreter used by the checker, independent of bit-parallel search.
        values = [bit, *state]
        if self.heart:
            if high not in (0, 1):
                raise ValueError("H must be a bit")
            values.append(high)
        for a, b in self.gates:
            values.append(int(self.op[2 * values[a] + values[b]]))
        return values[self.out], tuple(values[w] for w in self.wires)

    def equations(self):
        names = ["x"] + [f"q{i}" for i in range(len(self.wires))]
        if self.heart:
            names.append("H")
        result = []
        for i, (a, b) in enumerate(self.gates):
            result.append(f"g{i} = F({names[a]}, {names[b]})")
            names.append(f"g{i}")
        result.append(f"y = {names[self.out]}")
        result.extend(f"q{i}' = {names[w]}" for i, w in enumerate(self.wires))
        return result


def gate_columns(op, columns, count, gates=()):
    """One bit per (old memory, input) case. Gate sources are earlier columns only."""
    if len(gates) == count:
        yield gates, columns
        return
    base_inputs = len(columns) - len(gates)
    mask = (1 << (1 << base_inputs)) - 1
    for i, a in enumerate(columns):
        for j, b in enumerate(columns):
            result = 0
            for include, term in zip(op, (~a & ~b, ~a & b, a & ~b, a & b)):
                if include == "1":
                    result |= term
            yield from gate_columns(
                op, columns + (result & mask,), count, gates + ((i, j),)
            )


@lru_cache(maxsize=100000)
def behavior(wires, output):
    rows = []
    for state in range(1 << len(wires)):
        row = []
        for bit in (0, 1):
            index = 2 * state + bit
            target = sum(((wire >> index) & 1) << i for i, wire in enumerate(wires))
            row.append(((output >> index) & 1, target))
        rows.append(tuple(row))
    return canonical(rows)


@dataclass
class Catalogue:
    best: dict = field(default_factory=dict)
    counts: Counter = field(default_factory=Counter)
    original: Counter = field(default_factory=Counter)
    layers: list = field(default_factory=list)


def search(op=G, bits=2, gates=2):
    if op not in {f"{i:04b}" for i in range(16)} or not (
        0 <= bits <= 2 and 0 <= gates <= 3
    ):
        raise ValueError("Expected four truth bits, 0..2 memory bits and 0..3 gates")
    book = Catalogue()
    for m, k in product(range(bits + 1), range(gates + 1)):
        size = 2 << m
        columns = tuple(
            sum(((n >> i) & 1) << n for n in range(size)) for i in range(m + 1)
        )
        taps = range(1 + m + k)
        distinct = set()
        count = 0
        for layout, values in gate_columns(op, columns, k):
            for wires in product(taps, repeat=m):
                next_columns = tuple(values[i] for i in wires)
                for out, column in enumerate(values):
                    key = behavior(next_columns, column)
                    count += 1
                    distinct.add(key)
                    book.counts[key] += 1
                    if (m, k, out) == (2, 2, 4):
                        book.original[key] += 1
                    if key not in book.best or book.best[key].cost > m + k:
                        book.best[key] = Circuit(op, layout, wires, out)
        book.layers.append(
            dict(bits=m, gates=k, wirings=count, behaviors=len(distinct))
        )
    return book

# --- genesis/anchor.py ---
from collections import deque



@dataclass
class Anchor:
    name: str
    inputs: dict
    states: tuple
    outputs: tuple
    table: dict
    boundaries: dict
    bits: int
    gates: int | None
    heart: bool = False
    source: str = ""

    def binary(self):
        if list(self.inputs.values()) != [("0", "1")]:
            raise ValueError("Synthesis requires one input with domain 0 1")
        index = {state: i for i, state in enumerate(self.states)}
        rows = []
        for state in self.states:
            row = []
            for x in "01":
                y, target = self.table[state, x]
                if y not in ("0", "1"):
                    raise ValueError(
                        "Synthesis requires binary outputs on binary inputs"
                    )
                row.append((int(y), index[target]))
            rows.append(tuple(row))
        return canonical(rows)

    def evaluate(self, *values: str, state: str | None = None) -> tuple[str, str]:
        """Evaluate one transition deterministically against declared domains."""
        cur_state = self.states[0] if state is None else state
        if cur_state not in self.states:
            raise ValueError(f"Unknown state {cur_state!r} not in {self.states}")
        if len(values) != len(self.inputs):
            raise ValueError(f"Expected {len(self.inputs)} inputs for {self.name}, got {len(values)}")
        for idx, (val, (inp_name, dom)) in enumerate(zip(values, self.inputs.items())):
            valid_boundary = (idx == 0 and len(self.inputs) == 1 and val in self.boundaries)
            if val not in dom and not valid_boundary:
                raise ValueError(f"Invalid value {val!r} for input {inp_name!r} (expected {dom})")
        return self.table[(cur_state, *values)]


def anchor_from_legacy_dict(spec: dict) -> str:
    """Translate a MantleOS 3.1 JSON anchor_spec dict into Anchor Code 2.0 text."""
    if isinstance(spec.get("anchor_source"), str):
        return spec["anchor_source"]
    raw_name = re.sub(r"[^A-Za-z0-9_.-]", "_", str(spec.get("name", "Policy"))) or "Policy"
    fields = spec.get("fields", [])
    domains = spec.get("domains", [])
    outputs = spec.get("outputs", [])
    rows = spec.get("rows", [])
    if not fields or len(fields) != len(domains):
        raise ValueError("Legacy anchor_spec fields/domains mismatch")
    lines = [f"anchor {raw_name} 2.0"]
    for fname, dom in zip(fields, domains):
        safe_f = re.sub(r"\s+", "_", str(fname))
        vals = " ".join(re.sub(r"\s+", "_", str(v)) for v in dom)
        lines.append(f"input {safe_f} {vals}")
    lines.append("states idle")
    lines.append("outputs " + " ".join(re.sub(r"\s+", "_", str(o)) for o in outputs))
    for r in rows:
        conds = " ".join("*" if c == "*" else re.sub(r"\s+", "_", str(c)) for c in r[:-1])
        out = re.sub(r"\s+", "_", str(r[-1]))
        lines.append(f"on * {conds} -> {out} idle")
    return "\n".join(lines) + "\n"


def parse_anchor(source):
    lines = [line.partition("#")[0].split() for line in source.splitlines()]
    lines = [line for line in lines if line]
    if not lines or len(lines[0]) != 3 or lines[0][::2] != ["anchor", "2.0"]:
        raise ValueError("Expected anchor NAME 2.0")
    name = lines[0][1]
    inputs, boundaries, declarations = {}, {}, {}
    rules, invariants = [], []
    for command, *args in lines[1:]:
        if command == "input" and len(args) >= 2 and args[0] not in inputs:
            inputs[args[0]] = tuple(args[1:])
        elif (
            command in ("states", "outputs", "budget", "supply")
            and command not in declarations
        ):
            declarations[command] = tuple(args)
        elif (
            command in ("pause", "restart")
            and len(args) == 2
            and args[0] not in boundaries
        ):
            boundaries[args[0]] = (command, args[1])
        elif command in ("on", "always"):
            (rules if command == "on" else invariants).append(args)
        else:
            raise ValueError(f"Malformed or duplicate declaration: {command} {args}")
    if not inputs or not {"states", "outputs"} <= declarations.keys():
        raise ValueError("Declare inputs, states and outputs")
    states, outputs = declarations["states"], declarations["outputs"]
    domains = [states, *inputs.values()]
    for domain in [*domains, outputs]:
        if not domain or len(set(domain)) != len(domain) or set(domain) & {"*", "->"}:
            raise ValueError(f"Empty, reserved or duplicate domain value: {domain}")
    if prod(map(len, domains)) > 65536:
        raise ValueError("Finite profile limited to 65536 ordinary cases")
    budget = declarations.get("budget", ("2", "3"))
    if (
        len(budget) != 2
        or budget[0] not in ("0", "1", "2")
        or budget[1] not in (*"0123456789", "any")
    ):
        raise ValueError("budget expects memory bits 0..2 and gates 0..9 or any")
    bits = int(budget[0])
    gates = None if budget[1] == "any" else int(budget[1])
    supply = declarations.get("supply", ("none",))
    if supply not in (("none",), ("high",)):
        raise ValueError("supply expects none or high")
    heart = supply == ("high",)
    table = {}
    for assertion, group in [(False, rules), (True, invariants)]:
        for rule in group:
            width = len(domains)
            if len(rule) != width + 3 or rule[width] != "->":
                raise ValueError(f"Bad arity or arrow: {rule}")
            choices = []
            for token, domain in zip(rule[:width], domains):
                if token == "*":
                    choices.append(domain)
                elif token in domain:
                    choices.append((token,))
                else:
                    raise ValueError(f"Undeclared pattern value: {token}")
            expected = tuple(rule[-2:])
            for token, domain in zip(expected, (outputs, states)):
                if token not in domain and not (assertion and token == "*"):
                    raise ValueError(f"Undeclared consequence: {token}")
            for point in product(*choices):
                if assertion:
                    if point not in table or any(
                        a != "*" and a != b for a, b in zip(expected, table[point])
                    ):
                        raise ValueError(
                            f"Invariant failed at {point}: expected {expected}, got {table.get(point)}"
                        )
                elif point in table:
                    raise ValueError(f"Overlapping rules at {point}")
                else:
                    table[point] = expected
    for point in product(*domains):
        if point not in table:
            raise ValueError(f"Missing case at {point}")
    for symbol, (mode, output) in boundaries.items():
        if (
            len(inputs) != 1
            or symbol in domains[1]
            or symbol in ("*", "->")
            or output not in outputs
        ):
            raise ValueError(f"Invalid boundary: {symbol}")
        for state in states:
            table[state, symbol] = (output, state if mode == "pause" else states[0])
    return Anchor(name, inputs, states, outputs, table, boundaries, bits, gates, heart, source)


def load_anchor(path):
    return parse_anchor(Path(path).read_text(encoding="utf-8-sig"))


def verify_anchor(anchor, circuit):
    """BFS over original named states × physical registers. Return a shortest witness."""
    anchor.binary()
    reset = (0,) * len(circuit.wires)
    start = (anchor.states[0], reset)
    queue = deque([(*start, ())])
    seen = {start}
    edges = 0
    while queue:
        state, memory, prefix = queue.popleft()
        for token in ("0", "1", *anchor.boundaries):
            expected, successor = anchor.table[state, token]
            if token in anchor.boundaries:
                mode, actual = anchor.boundaries[token]
                after = memory if mode == "pause" else reset
            else:
                value, after = circuit.step(memory, int(token))
                actual = str(value)
            edges += 1
            if actual != expected:
                return dict(
                    equivalent=False,
                    witness=[*prefix, token],
                    expected=expected,
                    actual=actual,
                )
            if (successor, after) not in seen:
                seen.add((successor, after))
                queue.append((successor, after, (*prefix, token)))
    return dict(equivalent=True, pairs=len(seen), transitions=edges)


def audit_anchor_semantics(anchor: Anchor) -> dict:
    """Audit an Anchor 2.0 contract for translation-gap defects (arXiv:2610.08144):
    unreachable states, dead outputs, zero-influence dummy inputs, and vacuous invariants.
    """
    alphabet = list(product(*anchor.inputs.values()))
    seen_states = {anchor.states[0]}
    queue = deque([anchor.states[0]])
    seen_outputs = set()
    while queue:
        st = queue.popleft()
        for pt in alphabet:
            out, nxt = anchor.table[(st, *pt)]
            seen_outputs.add(out)
            if nxt not in seen_states:
                seen_states.add(nxt)
                queue.append(nxt)
        for sym in anchor.boundaries:
            b_out, b_nxt = anchor.table[(st, sym)]
            seen_outputs.add(b_out)
            if b_nxt not in seen_states:
                seen_states.add(b_nxt)
                queue.append(b_nxt)

    reachable_states = [s for s in anchor.states if s in seen_states]
    unreachable_states = [s for s in anchor.states if s not in seen_states]
    dead_outputs = [o for o in anchor.outputs if o not in seen_outputs]

    input_names = list(anchor.inputs.keys())
    input_doms = list(anchor.inputs.values())
    input_influence: dict[str, dict] = {}
    dead_inputs: list[str] = []
    for j, (inp_name, dom) in enumerate(zip(input_names, input_doms)):
        other_doms = [d for idx, d in enumerate(input_doms) if idx != j]
        other_tuples = list(product(*other_doms)) if other_doms else [()]
        total_ctx = len(reachable_states) * len(other_tuples)
        influential_ctx = 0
        if len(dom) > 1:
            for st in reachable_states:
                for oth in other_tuples:
                    outcomes = set()
                    for val in dom:
                        full_pt = list(oth[:j]) + [val] + list(oth[j:])
                        outcomes.add(anchor.table[(st, *full_pt)])
                    if len(outcomes) > 1:
                        influential_ctx += 1
        input_influence[inp_name] = {
            "influential_contexts": influential_ctx,
            "total_contexts": total_ctx,
            "ratio": round(influential_ctx / max(1, total_ctx), 4),
        }
        if influential_ctx == 0:
            dead_inputs.append(inp_name)

    domains = [anchor.states, *input_doms]
    always_rules = []
    if anchor.source:
        raw_lines = [ln.partition("#")[0].split() for ln in anchor.source.splitlines()]
        always_rules = [ln[1:] for ln in raw_lines if ln and ln[0] == "always"]

    vacuous_invariants = []
    # Intersect the allowed output/state choices per point. Count each
    # changed consequence once even when multiple assertions overlap.
    constrained = {}
    outcomes = len(anchor.outputs) * len(anchor.states)
    for idx, rule in enumerate(always_rules):
        choices = [dom if tok == "*" else (tok,) for tok, dom in zip(rule, domains)]
        fixes_output, fixes_state = (token != "*" for token in rule[-2:])
        matches = 0
        for pt in product(*choices):
            if pt[0] not in seen_states:
                continue
            matches += 1
            y, s = constrained.get(pt, (False, False))
            constrained[pt] = (y or fixes_output, s or fixes_state)
        allowed = (1 if fixes_output else len(anchor.outputs)) * (1 if fixes_state else len(anchor.states))
        if not matches or outcomes == allowed:
            vacuous_invariants.append(dict(index=idx, rule=" ".join(rule),
                                           reachable_matches=matches, mutations_killed=0))

    killed = sum(outcomes - (1 if y else len(anchor.outputs)) * (1 if s else len(anchor.states))
                 for y, s in constrained.values())
    total_mutations = len(reachable_states) * len(alphabet) * (outcomes - 1)
    semantically_sound = (
        not unreachable_states
        and not dead_outputs
        and not dead_inputs
        and not vacuous_invariants
    )
    return {
        "name": anchor.name,
        "semantically_sound": semantically_sound,
        "scope": "finite structural checks only",
        "host_intent_verified": False,
        "reachable_states": reachable_states,
        "unreachable_states": unreachable_states,
        "emitted_outputs": [o for o in anchor.outputs if o in seen_outputs],
        "dead_outputs": dead_outputs,
        "input_influence": input_influence,
        "dead_inputs": dead_inputs,
        "invariant_count": len(always_rules),
        "vacuous_invariants": vacuous_invariants,
        "mutations_killed": killed,
        "mutation_kill_rate": killed / total_mutations if total_mutations else None,
        "total_reachable_mutations": total_mutations,
    }


def minimize_anchor(anchor: Anchor) -> dict:
    """Mealy congruence quotient:
    prune unreachable states, collapse bisimilar states, and emit shortest apartness witnesses.
    """
    alphabet = list(product(*anchor.inputs.values()))
    seen = {anchor.states[0]}
    reach_order = [anchor.states[0]]
    queue = deque([anchor.states[0]])
    while queue:
        st = queue.popleft()
        for pt in alphabet:
            _, nxt = anchor.table[(st, *pt)]
            if nxt not in seen:
                seen.add(nxt)
                reach_order.append(nxt)
                queue.append(nxt)

    witnesses: dict[tuple[str, str], tuple[tuple[str, ...], ...]] = {}
    for i, p in enumerate(reach_order):
        for q in reach_order[i + 1:]:
            for x in alphabet:
                if anchor.table[(p, *x)][0] != anchor.table[(q, *x)][0]:
                    witnesses[(p, q)] = (x,)
                    witnesses[(q, p)] = (x,)
                    break

    changed = True
    while changed:
        changed = False
        pending_updates: dict[tuple[str, str], tuple[tuple[str, ...], ...]] = {}
        for i, p in enumerate(reach_order):
            for q in reach_order[i + 1:]:
                if (p, q) in witnesses:
                    continue
                for x in alphabet:
                    np = anchor.table[(p, *x)][1]
                    nq = anchor.table[(q, *x)][1]
                    if np != nq and (np, nq) in witnesses:
                        w = (x, *witnesses[(np, nq)])
                        pending_updates[(p, q)] = w
                        pending_updates[(q, p)] = w
                        break
        if pending_updates:
            witnesses.update(pending_updates)
            changed = True

    assigned = set()
    classes: list[tuple[str, ...]] = []
    state_to_rep: dict[str, str] = {}
    for p in reach_order:
        if p in assigned:
            continue
        cls = tuple(q for q in reach_order if q not in assigned and (p, q) not in witnesses)
        for q in cls:
            assigned.add(q)
            state_to_rep[q] = cls[0]
        classes.append(cls)

    rep_states = tuple(c[0] for c in classes)
    min_bits = anchor.bits  # Keep the authored hardware ceiling.
    gate_tok = "any" if anchor.gates is None else str(anchor.gates)
    lines = [f"anchor {anchor.name} 2.0"]
    for inp_name, dom in anchor.inputs.items():
        lines.append(f"input {inp_name} " + " ".join(dom))
    lines.append("states " + " ".join(rep_states))
    lines.append("outputs " + " ".join(anchor.outputs))
    lines.append(f"budget {min_bits} {gate_tok}")
    lines.append(f"supply {'high' if anchor.heart else 'none'}")
    for sym, (mode, b_out) in anchor.boundaries.items():
        lines.append(f"{mode} {sym} {b_out}")
    for rep in rep_states:
        for pt in alphabet:
            out, nxt = anchor.table[(rep, *pt)]
            lines.append(f"on {rep} {' '.join(pt)} -> {out} {state_to_rep[nxt]}")
    assertions = set()
    for line in anchor.source.splitlines():
        fields = line.partition("#")[0].split()
        if fields[:1] != ["always"]:
            continue
        if fields[1] != "*":
            if fields[1] not in state_to_rep:
                continue
            fields[1] = state_to_rep[fields[1]]
        if fields[-1] != "*":
            fields[-1] = state_to_rep[fields[-1]]
        assertions.add(" ".join(fields))
    lines.extend(sorted(assertions))
    minimized_source = "\n".join(lines) + "\n"
    min_anchor = parse_anchor(minimized_source)

    # Product BFS behavioral equivalence proof between original and quotient Mealy machine
    q_prod = deque([(anchor.states[0], min_anchor.states[0])])
    seen_prod = {(anchor.states[0], min_anchor.states[0])}
    while q_prod:
        s_orig, s_min = q_prod.popleft()
        for pt in [*alphabet, *((sym,) for sym in anchor.boundaries)]:
            y1, n1 = anchor.table[(s_orig, *pt)]
            y2, n2 = min_anchor.table[(s_min, *pt)]
            if y1 != y2:
                raise RuntimeError(f"Quotient mismatch at {(s_orig, s_min, pt)}: {y1} != {y2}")
            if (n1, n2) not in seen_prod:
                seen_prod.add((n1, n2))
                q_prod.append((n1, n2))

    apartness_list = []
    for i, c1 in enumerate(classes):
        for c2 in classes[i + 1:]:
            apartness_list.append({
                "states": [c1[0], c2[0]],
                "witness": [" ".join(step) for step in witnesses[(c1[0], c2[0])]],
            })
    return {
        "name": anchor.name,
        "original_states": len(anchor.states),
        "reachable_states": len(reach_order),
        "minimal_states": len(classes),
        "already_minimal": len(classes) == len(anchor.states),
        "equivalence_classes": [list(c) for c in classes],
        "apartness_witnesses": apartness_list,
        "product_pairs_verified": len(seen_prod),
        "equivalent": True,
        "minimized_source": minimized_source,
        "minimized_anchor": min_anchor,
    }


def compare_anchors(candidate: Anchor, reference: Anchor, *, allow_renaming: bool = False) -> dict:
    """Exact output equivalence from reset, optionally up to output-label bijection (arXiv:2612.24695)."""
    if (list(candidate.inputs.items()) != list(reference.inputs.items())
            or set(candidate.boundaries) != set(reference.boundaries)):
        raise ValueError("Reference alphabet mismatch")
    alphabet = list(product(*candidate.inputs.values())) + [(s,) for s in sorted(candidate.boundaries)]
    start = (candidate.states[0], reference.states[0])
    parents = {start: None}
    queue = deque([start])
    out_map: dict[str, str] = {}
    inv_map: dict[str, str] = {}
    while queue:
        pair = queue.popleft()
        for x in alphabet:
            y, p = candidate.table[(pair[0], *x)]
            z, q = reference.table[(pair[1], *x)]
            if allow_renaming:
                mapped = out_map.get(y)
                rev = inv_map.get(z)
                if (mapped is not None and mapped != z) or (rev is not None and rev != y):
                    steps = [list(x)]
                    cur = pair
                    while parents[cur] is not None:
                        cur, symbol = parents[cur]
                        steps.append(list(symbol))
                    return dict(equivalent=False, witness=steps[::-1], actual=y, expected=z,
                                output_bijection=dict(out_map))
                out_map[y] = z
                inv_map[z] = y
            elif y != z:
                steps = [list(x)]
                cur = pair
                while parents[cur] is not None:
                    cur, symbol = parents[cur]
                    steps.append(list(symbol))
                return dict(equivalent=False, witness=steps[::-1], actual=y, expected=z)
            if (p, q) not in parents:
                parents[p, q] = (pair, x)
                queue.append((p, q))
    res = dict(equivalent=True, pairs=len(parents), witness=None)
    if allow_renaming:
        res["output_bijection"] = dict(out_map)
    return res


def learn_mealy_anchor(
    name: str,
    input_domains: dict[str, list[str] | tuple[str, ...]],
    oracle_trace,
    *,
    max_states: int = 8,
    probe_depth: int | None = None,
    query_budget: int = 100000,
    extra_test_words: list[tuple[tuple[str, ...], ...]] | None = None,
    gates: int | str = "any",
    supply: str = "high",
) -> dict:
    """Observation table and W-method tests for a deterministic resettable teacher.
    Full coverage is conditional on the caller's state bound. Shorter probes
    are evidence only. Exhausting the budget never returns a partial success.
    """
    if type(query_budget) is not int or query_budget < 1:
        raise ValueError("Expected a positive query budget")
    if type(max_states) is not int or max_states < 1 or (probe_depth is not None and (type(probe_depth) is not int or probe_depth < 1)):
        raise ValueError("State and probe limits must be positive")
    if not input_domains:
        raise ValueError("learn_mealy_anchor requires at least one input domain")
    clean_domains = {str(k): tuple(str(v) for v in vals) for k, vals in input_domains.items()}
    alphabet = list(product(*clean_domains.values()))
    if not alphabet:
        raise ValueError("Empty input alphabet")

    cache_traces: dict[tuple[tuple[str, ...], ...], tuple[str, ...]] = {(): ()}
    oracle_calls = 0

    def query(word: tuple[tuple[str, ...], ...]) -> tuple[str, ...]:
        nonlocal oracle_calls
        if word in cache_traces:
            return cache_traces[word]
        if oracle_calls >= query_budget:
            raise ValueError("Conformance query budget exhausted")
        oracle_calls += 1
        out = tuple(str(y) for y in oracle_trace(list(word)))
        if len(out) != len(word):
            raise ValueError(f"Oracle trace length mismatch: len({out}) != len({word})")
        for k in range(1, len(word) + 1):
            if cache_traces.setdefault(word[:k], out[:k]) != out[:k]:
                raise ValueError("Oracle gave inconsistent outputs on a shared prefix")
        return out

    def eval_suffix(prefix: tuple[tuple[str, ...], ...], suffix: tuple[tuple[str, ...], ...]) -> tuple[str, ...]:
        full = query(prefix + suffix)
        return full[len(prefix):]

    counterexamples = []
    access_prefixes: list[tuple[tuple[str, ...], ...]] = [()]
    suffixes: list[tuple[tuple[str, ...], ...]] = [(a,) for a in alphabet]

    def row_sig(prefix: tuple[tuple[str, ...], ...]) -> tuple[tuple[str, ...], ...]:
        return tuple(eval_suffix(prefix, e) for e in suffixes)

    while True:
        # 1. Close observation table keeping pairwise-apart canonical access prefixes
        while True:
            sig_to_prefix = {row_sig(s): s for s in access_prefixes}
            added = False
            for s in list(access_prefixes):
                for a in alphabet:
                    cand = s + (a,)
                    csig = row_sig(cand)
                    if csig not in sig_to_prefix:
                        if len(access_prefixes) >= max_states:
                            raise ValueError(f"Target exceeds max_states={max_states}")
                        access_prefixes.append(cand)
                        sig_to_prefix[csig] = cand
                        added = True
                        break
                if added:
                    break
            if not added:
                break

        # 2. Construct candidate Mealy machine over S
        sig_to_idx = {row_sig(s): idx for idx, s in enumerate(access_prefixes)}
        n_states = len(access_prefixes)
        trans: list[dict[tuple[str, ...], tuple[str, int]]] = [{} for _ in range(n_states)]
        for idx, s in enumerate(access_prefixes):
            for a in alphabet:
                y = eval_suffix(s, (a,))[0]
                nxt_idx = sig_to_idx[row_sig(s + (a,))]
                trans[idx][a] = (y, nxt_idx)

        def sim_hypothesis(word: tuple[tuple[str, ...], ...]) -> tuple[list[str], list[int]]:
            st = 0
            outs: list[str] = []
            visited = [0]
            for sym in word:
                y, st = trans[st][sym]
                outs.append(y)
                visited.append(st)
            return outs, visited

        # 3. Bounded W-method conformance check + extra_test_words
        required_depth = max_states - n_states + 1
        eff_depth = probe_depth if probe_depth is not None else required_depth
        # Every suffix must distinguish the same rows in the hypothesis and
        # the observation table. Access prefixes are prefix-closed.
        for idx, prefix in enumerate(access_prefixes):
            if sim_hypothesis(prefix)[1][-1] != idx:
                raise ValueError("Invalid state cover")
            for suffix in suffixes:
                predicted = sim_hypothesis(prefix + suffix)[0]
                if tuple(predicted) != query(prefix + suffix):
                    raise ValueError("Inconsistent characterizing suffix")
        counterexample: tuple[tuple[str, ...], ...] | None = None
        for s in access_prefixes:
            for d in range(1, eff_depth + 1):
                for mid in product(alphabet, repeat=d):
                    for e in suffixes:
                        w = s + mid + e
                        hyp_out, _ = sim_hypothesis(w)
                        if tuple(hyp_out) != query(w):
                            counterexample = w
                            break
                    if counterexample is not None:
                        break
                if counterexample is not None:
                    break
            if counterexample is not None:
                break

        if counterexample is None and extra_test_words:
            for raw_w in extra_test_words:
                w = tuple(tuple(str(x) for x in step) for step in raw_w)
                if not w:
                    continue
                if any(a not in trans[0] for a in w):
                    raise ValueError("Test word outside input alphabet")
                hyp_out, _ = sim_hypothesis(w)
                if tuple(hyp_out) != query(w):
                    counterexample = w
                    break

        if counterexample is None:
            break

        counterexamples.append([" ".join(a) for a in counterexample])
        # 4. Rivest-Schapire counterexample breakpoint decomposition -> add distinguishing suffix
        _, states_visited = sim_hypothesis(counterexample)
        m = len(counterexample)
        added_suffix = False
        for t in range(1, m):
            u_t = access_prefixes[states_visited[t]]
            rem = counterexample[t:]
            cur_tail = eval_suffix(u_t, rem)
            # Compare behavior from u_{t-1} + (cex[t-1],) vs u_t on rem
            u_prev_step = access_prefixes[states_visited[t - 1]] + (counterexample[t - 1],)
            step_tail = eval_suffix(u_prev_step, rem)
            if step_tail != cur_tail:
                for k in range(len(rem)):
                    suf = rem[k:]
                    if suf and suf not in suffixes:
                        suffixes.append(suf)
                        added_suffix = True
                break
        if not added_suffix:
            for k in range(m):
                suf = counterexample[k:]
                if suf and suf not in suffixes:
                    suffixes.append(suf)

    # Emit verified stateful Anchor Code 2.0 contract
    pascal = re.sub(r"[^A-Za-z0-9]", "", "".join(p.capitalize() for p in re.split(r"[^A-Za-z0-9]+", name))) or "LearnedMealy"
    if not pascal[0].isalpha():
        pascal = f"Mealy{pascal}"
    state_names = [f"s{i}" for i in range(n_states)]
    emitted_outs: list[str] = []
    for idx in range(n_states):
        for a in alphabet:
            y = trans[idx][a][0]
            if y not in emitted_outs:
                emitted_outs.append(y)
    bits = 0 if n_states == 1 else (1 if n_states == 2 else 2)
    lines = [f"anchor {pascal} 2.0"]
    for inp_name, dom in clean_domains.items():
        lines.append(f"input {inp_name} " + " ".join(dom))
    lines.append("states " + " ".join(state_names))
    lines.append("outputs " + " ".join(emitted_outs))
    if n_states <= 4 and list(clean_domains.values()) == [("0", "1")] and set(emitted_outs) <= {"0", "1"}:
        lines.append(f"budget {bits} {gates}")
        lines.append(f"supply {supply}")
    for idx, sname in enumerate(state_names):
        for a in alphabet:
            y, nxt = trans[idx][a]
            lines.append(f"on {sname} {' '.join(a)} -> {y} {state_names[nxt]}")
    # Pin the transitions exercised by the distinguishing suffixes.
    for i, state in enumerate(state_names):
        for step in alphabet:
            y, nxt = trans[i][step]
            lines.append(f"always {state} {' '.join(step)} -> {y} {state_names[nxt]}")
    anchor_source = "\n".join(lines) + "\n"
    learned_anchor = parse_anchor(anchor_source)
    return {
        "name": pascal,
        "states_learned": n_states,
        "conformance": dict(method="W", state_bound=max_states, required_depth=required_depth,
                            tested_depth=eff_depth, complete_under_bound=eff_depth >= required_depth,
                            assumptions="total deterministic resettable Mealy machine within state bound",
                            counterexamples=counterexamples),
        "access_prefixes": [[" ".join(step) for step in p] for p in access_prefixes],
        "distinguishing_suffixes": [[" ".join(step) for step in e] for e in suffixes],
        "oracle_queries": oracle_calls,
        "cached_prefixes": len(cache_traces),
        "anchor_source": anchor_source,
        "anchor": learned_anchor,
    }

def compress_and_certify_anchor(
    candidate: Anchor,
    reference: Anchor | None = None,
    *,
    allow_renaming: bool = True,
) -> dict:
    """Distill a candidate Anchor to its minimal quotient and certify equivalence.

    Verifies exact self-equivalence against the original candidate and, when an isolated
    canonical reference is provided, verifies bisimulation equivalence (up to output-label
    bijection when allow_renaming=True, per arXiv:2612.24695).
    """
    mini = minimize_anchor(candidate)
    minimized = mini["minimized_anchor"]
    self_eq = compare_anchors(minimized, candidate, allow_renaming=False)
    ref_eq = (
        compare_anchors(minimized, reference, allow_renaming=allow_renaming)
        if reference is not None
        else None
    )
    certified = bool(self_eq["equivalent"] and (ref_eq is None or ref_eq["equivalent"]))
    orig_n = len(candidate.states)
    min_n = len(minimized.states)
    ref_sha = (
        sha256(reference.source.encode("utf-8")).hexdigest()
        if reference is not None and reference.source
        else None
    )
    return {
        "name": candidate.name,
        "verdict": "certified" if certified else "rejected",
        "original_states": orig_n,
        "minimal_states": min_n,
        "compression_ratio": round(orig_n / max(1, min_n), 4),
        "self_equivalence": self_eq,
        "reference_equivalence": ref_eq,
        "reference_sha256": ref_sha,
        "minimized_source": mini["minimized_source"],
        "minimized_anchor": minimized,
        "authority": "NONE",
    }


def verify_inductive_invariant(
    anchor: Anchor,
    invariant_states,
    unsafe_outputs=(),
) -> dict:
    """Verify a public inductive safety certificate I in O(|I| * |Sigma|) (ZK-HMC pattern, arXiv:2612.24596).

    Checks initiation (s0 in I), consecution (I closed under all transitions), and safety
    (no transition from I emits an unsafe output) without exposing internal circuit wiring.
    """
    inv = tuple(dict.fromkeys(str(s) for s in invariant_states))
    inv_set = set(inv)
    unsafe = set(str(o) for o in unsafe_outputs)
    unknown = [s for s in inv if s not in anchor.states]
    if unknown:
        raise ValueError(f"Unknown invariant states: {unknown}")
    alphabet = list(product(*anchor.inputs.values())) + [(k,) for k in sorted(anchor.boundaries)]
    initiation = anchor.states[0] in inv_set
    consecution = True
    safety = True
    counterexample = None
    if not initiation:
        counterexample = {"kind": "initiation", "initial_state": anchor.states[0]}
    else:
        for st in inv:
            for x in alphabet:
                out, nxt = anchor.table[(st, *x)]
                if nxt not in inv_set:
                    consecution = False
                    counterexample = {"kind": "consecution", "state": st, "input": list(x), "next_state": nxt}
                    break
                if out in unsafe:
                    safety = False
                    counterexample = {"kind": "safety", "state": st, "input": list(x), "output": out}
                    break
            if counterexample is not None:
                break
    verified = initiation and consecution and safety
    cert_digest = sha256(
        json.dumps(
            [anchor.name, list(inv), sorted(unsafe), verified],
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    return {
        "profile": "mantle-inductive-cert-v1",
        "name": anchor.name,
        "verdict": "verified" if verified else "refuted",
        "initiation": initiation,
        "consecution": consecution,
        "safety": safety,
        "invariant_size": len(inv),
        "transitions_checked": len(inv) * len(alphabet),
        "counterexample": counterexample,
        "certificate_sha256": cert_digest,
        "authority": "NONE",
    }


def audit_filtration_paths(
    original: Anchor,
    quotient: Anchor,
    state_map: dict[str, str],
) -> dict:
    """Detect spurious 2-step quotient paths created by state merging (arXiv:2612.24713).

    In a filtration quotient, consecutive edges q1 -> q2 -> q3 may be witnessed by different
    representatives of q2, fabricating a 2-step path absent in the original transition system.
    """
    if set(state_map.keys()) != set(original.states) or not set(state_map.values()) <= set(quotient.states):
        raise ValueError("state_map must map every original state to a valid quotient state")
    alphabet = list(product(*original.inputs.values()))
    orig_edges: set[tuple[str, str]] = set()
    for s in original.states:
        for x in alphabet:
            orig_edges.add((s, original.table[(s, *x)][1]))
    orig_two_step = {
        (state_map[a], state_map[b], state_map[c])
        for (a, b) in orig_edges
        for (b2, c) in orig_edges
        if b == b2
    }
    quot_edges: set[tuple[str, str]] = set()
    for q in quotient.states:
        for x in alphabet:
            quot_edges.add((q, quotient.table[(q, *x)][1]))
    spurious = []
    checked = 0
    for q1, q2 in sorted(quot_edges):
        for q2b, q3 in sorted(quot_edges):
            if q2 != q2b:
                continue
            checked += 1
            if (q1, q2, q3) not in orig_two_step:
                spurious.append({"path": [q1, q2, q3]})
    return {
        "profile": "mantle-filtration-v1",
        "original": original.name,
        "quotient": quotient.name,
        "path_faithful": len(spurious) == 0,
        "two_step_paths_checked": checked,
        "spurious_paths": spurious,
        "authority": "NONE",
    }


def identify_probabilistic_capability(
    hypotheses: dict[str, dict[str, float]],
    probe_fn,
    *,
    confidence: float = 0.95,
    max_samples: int = 200,
) -> dict:
    """Certify a hidden capability in a noisy/probabilistic host via Hoeffding separation (arXiv:2612.24038).

    Selects the most discriminating probe among surviving hypotheses and eliminates models whose
    predicted success rate lies outside the empirical Hoeffding interval until one survives or
    max_samples is exhausted (returning status='uncertain' with zero false certainty).
    """
    from math import isfinite, log, sqrt

    if not hypotheses or len(hypotheses) < 2:
        raise ValueError("Provide at least 2 competing capability hypotheses")
    if not (0.0 < confidence < 1.0) or not isfinite(confidence):
        raise ValueError("confidence must lie strictly in (0, 1)")
    if type(max_samples) is not int or max_samples < 1:
        raise ValueError("max_samples must be a positive integer")
    probes = sorted({p for model in hypotheses.values() for p in model})
    if not probes:
        raise ValueError("Hypotheses must declare at least one probe")
    for h_name, model in hypotheses.items():
        if set(model) != set(probes) or any(not (0.0 <= float(v) <= 1.0) for v in model.values()):
            raise ValueError(f"Hypothesis {h_name!r} must assign probabilities in [0, 1] to all probes")

    counts = {p: 0 for p in probes}
    wins = {p: 0 for p in probes}
    survivors = sorted(hypotheses.keys())
    delta = (1.0 - confidence) / (len(hypotheses) * len(probes))
    samples_used = 0

    while samples_used < max_samples and len(survivors) > 1:
        # Pick probe maximizing minimum pairwise separation among current survivors
        best_probe = max(
            probes,
            key=lambda p: (
                max(hypotheses[h][p] for h in survivors) - min(hypotheses[h][p] for h in survivors),
                -counts[p],
            ),
        )
        outcome = int(bool(probe_fn(best_probe)))
        counts[best_probe] += 1
        wins[best_probe] += outcome
        samples_used += 1

        next_survivors = []
        for h_name in survivors:
            consistent = True
            for p in probes:
                n = counts[p]
                if n == 0:
                    continue
                emp = wins[p] / n
                rad = sqrt(log(2.0 / delta) / (2.0 * n))
                if abs(emp - hypotheses[h_name][p]) > rad:
                    consistent = False
                    break
            if consistent:
                next_survivors.append(h_name)
        survivors = next_survivors

    if len(survivors) == 1:
        status = "certified"
        winner = survivors[0]
    elif len(survivors) == 0:
        status = "all_refuted"
        winner = None
    else:
        status = "uncertain"
        winner = None
    return {
        "profile": "mantle-prob-id-v1",
        "status": status,
        "winner": winner,
        "survivors": survivors,
        "confidence": confidence,
        "samples_used": samples_used,
        "empirical_rates": {p: round(wins[p] / counts[p], 4) for p in probes if counts[p]},
        "authority": "NONE",
    }

# --- genesis/geometry.py ---
from math import floor, fsum, hypot, isfinite, log2



def _tensor_digest(value):
    return sha256(json.dumps(value, ensure_ascii=True, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _summarize_rule_tensor(rule):
    alphabet = list(product(*rule.inputs.values())) + [(k,) for k in sorted(rule.boundaries)]
    states = [rule.states[0]]
    ids = {states[0]: 0}
    edges, symbols, joint = [], set(), set()
    for state in states:
        for i, x in enumerate(alphabet):
            y, target = rule.table[(state, *x)]
            if target not in ids:
                ids[target] = len(states)
                states.append(target)
            edges.append((ids[state], i, y, ids[target]))
            symbols.add(y)
            joint.add((y, ids[target]))
    fingerprint = _tensor_digest([list(rule.inputs.items()), rule.boundaries, edges])
    return dict(
        fingerprint=fingerprint,
        shape=[len(states), len(alphabet), len(symbols), len(states)],
        nonzero_entries=len(edges),
        cardinalities=dict(state=len(states), output=len(symbols), joint=len(joint)),
    )


def anchor_tensor(rule):
    """Summarize the sparse deterministic transition tensor T[state,input,output,next].

    Number states in reset traversal order. Retain input and output semantics,
    including boundary symbols. Also compute the canonical minimized quotient
    fingerprint so quotient-aligned Organ families can be recognized without
    requiring byte-identical state tables. Identical structure alone never
    establishes that two executions have the same input stream or reset epoch.
    """
    raw = _summarize_rule_tensor(rule)
    q_rule = minimize_anchor(rule)["minimized_anchor"]
    quot = _summarize_rule_tensor(q_rule)
    return dict(
        profile="mantle-transition-v1",
        transition_sha256=raw["fingerprint"],
        quotient_sha256=quot["fingerprint"],
        quotient_states=quot["cardinalities"]["state"],
        quotient_cardinalities=quot["cardinalities"],
        shape=raw["shape"],
        nonzero_entries=raw["nonzero_entries"],
        cardinalities=raw["cardinalities"],
    )


def _plane_points(sites):
    if not isinstance(sites, dict) or not sites:
        raise ValueError("Expected named planar sites")
    points = {}
    for name, pt in sites.items():
        if (not isinstance(name, str) or not name.strip()
                or not isinstance(pt, (list, tuple)) or len(pt) != 2
                or any(type(v) is not int or abs(v) > 10**12 for v in pt)):
            raise ValueError("Expected a site name and two integer coordinates within +/-10^12")
        points[name] = tuple(pt)
    return points


def _convex_vertices(points):
    """Andrew monotone chain with exact integer orientation tests."""
    ordered = sorted(set(points))
    if len(ordered) <= 1:
        return ordered

    def chain(seq):
        result = []
        for x, y in seq:
            while len(result) >= 2:
                (a, b), (c, d) = result[-2:]
                if (c-a)*(y-b) > (d-b)*(x-a):
                    break
                result.pop()
            result.append((x, y))
        return result

    return chain(ordered)[:-1] + chain(reversed(ordered))[:-1]


def shared_index_price(sites, cardinality, source):
    """Half-perimeter times log2(d), plus a separate fixed-width fan-out baseline."""
    pts = _plane_points(sites)
    if type(cardinality) is not int or cardinality < 1 or source not in pts:
        raise ValueError("Expected positive integer cardinality and a known source")
    hull = _convex_vertices(pts.values())
    def length(a, b):
        return hypot(a[0]-b[0], a[1]-b[1])
    half = fsum(length(hull[i-1], v) for i, v in enumerate(hull)) / 2
    bits = log2(cardinality)
    width = (cardinality - 1).bit_length()
    direct = fsum(length(pts[source], pt) for pt in pts.values()) * width
    return dict(hull=[list(pt) for pt in hull], half_perimeter=half, cardinality=cardinality,
                log2_cardinality=bits, fixed_width_bits=width,
                geometric_price=half * bits, direct_wire_cost=direct)


def tensor_plan(sites, indices, profiles, uses=1):
    """Price declared streams. Coalesce copies with equal source, stream and tensor.

    When match_quotient is True, indices from distinct Organs that share the same
    canonical minimized quotient (quotient_sha256) and stream are coalesced using
    their quotient-minimal cardinalities. Distinct stream IDs remain separate.
    """
    points = _plane_points(sites)
    if type(uses) is not int or not 1 <= uses <= 10**12:
        raise ValueError("Expected 1..10^12 uses")
    if not isinstance(indices, list) or not indices:
        raise ValueError("Expected a nonempty list of indices")
    fp_key = "quotient_sha256"
    card_key = "quotient_cardinalities"
    groups, separate = {}, []
    for item in indices:
        if not isinstance(item, dict) or set(item) != {"source", "targets", "capability", "stream", "field"}:
            raise ValueError("Each index needs source, targets, capability, stream and field")
        src, cap, stream, field = (item[k] for k in ("source", "capability", "stream", "field"))
        targets = item["targets"]
        if (not all(isinstance(x, str) and x.strip() for x in (src, cap, stream, field))
                or src not in points or cap not in profiles or field not in ("state", "output", "joint")
                or not isinstance(targets, list) or not targets
                or any(not isinstance(t, str) or t not in points or t == src for t in targets)
                or len(set(targets)) != len(targets)):
            raise ValueError("Invalid index field, stream, capability or endpoints")
        profile = profiles[cap]
        fp = profile.get(fp_key, profile["transition_sha256"])
        key = (src, stream, fp)
        group = groups.setdefault(key, dict(state=set(), output=set(), caps=set()))
        group["caps"].add(cap)
        for axis in (("state", "output") if field == "joint" else (field,)):
            group[axis].update(targets)
        separate.append(shared_index_price({k: points[k] for k in [src, *targets]},
                                           profile["cardinalities"][field], src))
    merged = []
    for (src, stream, fingerprint), group in sorted(groups.items()):
        caps = sorted(group["caps"])
        sizes = profiles[caps[0]].get(card_key, profiles[caps[0]]["cardinalities"])
        axes = ("joint",) if group["state"] == group["output"] else ("state", "output")
        for axis in axes:
            targets = sorted(group["state" if axis == "joint" else axis])
            if not targets:
                continue
            cost = shared_index_price({k: points[k] for k in [src, *targets]}, sizes[axis], src)
            merged.append(dict(source=src, targets=targets, stream=stream, capabilities=caps,
                               transition_sha256=fingerprint, field=axis, **cost))

    def totals(items):
        return {key: fsum(i[key] for i in items) * uses
                for key in ("geometric_price", "direct_wire_cost")}
    # Splitting a joint request across unequal recipient sets can cost more.
    # Preserve the original representation whenever fan-out would regress.
    raw, combined = totals(separate), totals(merged)
    prefer_combined = combined["direct_wire_cost"] <= raw["direct_wire_cost"]
    return dict(profile="mantle-sharing-v1", units="bit_distance", uses=uses,
                matching_mode="quotient",
                assumption="same stream means identical reset, inputs and tick",
                separate=raw, grouped=combined, groups=merged,
                representation="grouped" if prefer_combined else "separate",
                planned_wire_cost=min(raw["direct_wire_cost"], combined["direct_wire_cost"]),
                planned_geometric_price=(combined if prefer_combined else raw)["geometric_price"],
                input_sha256=_tensor_digest([sites, indices, profiles, uses]),
                authority="NONE")


def refute_unbounded_plan(geometry, routes, *, available, wire_budget=None,
                          token_budget=None, geometric_budget=None, purpose="snapshot"):
    """Closed-form competing-bounds refutation over unbounded integer uses U >= 1.

    Pairs per-use structural lower bounds (tokens, planar geometric price, direct wire fan-out)
    against hard budget upper bounds to certify exact feasibility ceilings and rule out all
    infeasible horizons U >= min_infeasible_uses in O(1) without enumerating finite traces.
    """
    forms = {"snapshot": "PASSIVE_ENGRAM", "observe": "NETAI_ONE_WAY",
             "delegate": "ACTIVE_PSEUDOPOD"}
    if purpose not in forms or not isinstance(routes, dict) or not routes:
        raise ValueError("Declare a purpose and candidate routes")
    if type(available) is not int or available < 0:
        raise ValueError("Invalid available token balance")
    if token_budget is not None and (type(token_budget) is not int or token_budget < 0):
        raise ValueError("Invalid token budget")
    for budget in (wire_budget, geometric_budget):
        if budget is not None and (type(budget) not in (int, float)
                                   or (type(budget) is float and not isfinite(budget)) or budget < 0):
            raise ValueError("Invalid geometry or wire budget")
    uses = geometry["uses"]
    if type(uses) is not int or uses < 1:
        raise ValueError("Invalid uses in geometry")
    ceiling = min(available, token_budget) if token_budget is not None else available
    per_use_geom = geometry["planned_geometric_price"] / uses
    per_use_wire = geometry["planned_wire_cost"] / uses

    def _cap_float(per_use, budget):
        if budget is None or per_use <= 0:
            return None
        cap = floor(budget / per_use)
        while (cap + 1) * per_use <= budget + 1e-12:
            cap += 1
        while cap > 0 and cap * per_use > budget + 1e-12:
            cap -= 1
        return max(0, cap)

    per_route = {}
    any_feasible_at_uses = False
    for form, costs in sorted(routes.items()):
        if form not in ("LOCAL_REFLEX", *forms.values()) or not isinstance(costs, dict):
            raise ValueError("Unknown coordination form or invalid cost record")
        if (set(costs) != {"setup", "per_use"} or
                any(type(c) is not int or c < 0 for c in costs.values())):
            raise ValueError("Expected nonnegative integer setup and per_use tokens")
        local = form == "LOCAL_REFLEX"
        purpose_ok = local or form == forms[purpose]
        setup, per_tok = costs["setup"], costs["per_use"]
        if not purpose_ok:
            per_route[form] = dict(
                purpose_eligible=False,
                refuted_at_uses=True,
                max_feasible_uses=0,
                min_infeasible_uses=1,
                limiting_bound="purpose_mismatch",
            )
            continue
        caps = []
        if setup > ceiling:
            caps.append(("token_budget", 0, setup, ceiling))
        elif per_tok > 0:
            caps.append(("token_budget", (ceiling - setup) // per_tok, setup + per_tok * uses, ceiling))
        if not local:
            g_cap = _cap_float(per_use_geom, geometric_budget)
            if g_cap is not None:
                caps.append(("geometric_budget", g_cap, per_use_geom * uses, geometric_budget))
            w_cap = _cap_float(per_use_wire, wire_budget)
            if w_cap is not None:
                caps.append(("wire_budget", w_cap, per_use_wire * uses, wire_budget))
        if not caps:
            per_route[form] = dict(
                purpose_eligible=True,
                refuted_at_uses=False,
                max_feasible_uses="unbounded",
                min_infeasible_uses=None,
                limiting_bound=None,
            )
            any_feasible_at_uses = True
        else:
            limiting = min(caps, key=lambda entry: entry[1])
            bound_name, max_u, lb_val, ub_val = limiting
            refuted_here = uses > max_u
            if not refuted_here:
                any_feasible_at_uses = True
            per_route[form] = dict(
                purpose_eligible=True,
                refuted_at_uses=refuted_here,
                max_feasible_uses=max_u,
                min_infeasible_uses=max_u + 1,
                limiting_bound=bound_name,
                lower_bound_at_uses=lb_val,
                upper_bound=ub_val,
            )
    return dict(
        profile="mantle-dual-bound-v1",
        scope="all integer uses U >= 1 (unbounded)",
        requested_uses=uses,
        token_ceiling=ceiling,
        all_routes_refuted=not any_feasible_at_uses,
        routes=per_route,
        authority="NONE",
    )


def rank_coordination(geometry, routes, *, available, net_allowed, activated,
                      wire_budget=None, token_budget=None, geometric_budget=None, purpose="snapshot"):
    """Rank declared functional alternatives, without converting distance into tokens."""
    forms = {"snapshot": "PASSIVE_ENGRAM", "observe": "NETAI_ONE_WAY",
             "delegate": "ACTIVE_PSEUDOPOD"}
    if purpose not in forms or not isinstance(routes, dict) or not routes:
        raise ValueError("Declare a purpose and candidate routes")
    if token_budget is not None and (type(token_budget) is not int or token_budget < 0):
        raise ValueError("Invalid token budget")
    for budget in (wire_budget, geometric_budget):
        if budget is not None and (type(budget) not in (int, float)
                                   or (type(budget) is float and not isfinite(budget)) or budget < 0):
            raise ValueError("Invalid geometry or wire budget")
    ceiling = min(available, token_budget) if token_budget is not None else available
    rows = []
    for form, costs in sorted(routes.items()):
        if form not in ("LOCAL_REFLEX", *forms.values()) or not isinstance(costs, dict):
            raise ValueError("Unknown coordination form or invalid cost record")
        if (set(costs) != {"setup", "per_use"} or
                any(type(c) is not int or c < 0 for c in costs.values())):
            raise ValueError("Expected nonnegative integer setup and per_use tokens")
        local = form == "LOCAL_REFLEX"
        tokens = costs["setup"] + costs["per_use"] * geometry["uses"]
        wire = 0 if local else geometry["planned_wire_cost"]
        price = 0 if local else geometry["planned_geometric_price"]
        reasons = []
        if geometric_budget is not None and price > geometric_budget:
            reasons.append("geometric_budget")
        if not local and form != forms[purpose]:
            reasons.append("purpose_mismatch")
        if form == "NETAI_ONE_WAY" and not net_allowed:
            reasons.append("net_policy")
        if form == "ACTIVE_PSEUDOPOD" and not activated:
            reasons.append("activation_required")
        if wire_budget is not None and wire > wire_budget:
            reasons.append("wire_budget")
        if tokens > ceiling:
            reasons.append("token_budget")
        rows.append(dict(form=form, estimated_tokens=tokens, geometric_price=price,
                         direct_wire_cost=wire, excluded=reasons))
    eligible = [row for row in rows if not row["excluded"]]
    best = min(eligible, key=lambda r: (r["estimated_tokens"], r["direct_wire_cost"],
                                        r["form"] != "LOCAL_REFLEX")) if eligible else None
    refutation = refute_unbounded_plan(
        geometry, routes, available=available, wire_budget=wire_budget,
        token_budget=token_budget, geometric_budget=geometric_budget, purpose=purpose,
    )
    return dict(geometry=geometry, purpose=purpose, candidates=rows, token_ceiling=ceiling,
                recommended_form=best["form"] if best else "HOLD",
                refutation=refutation, authority="NONE",
                effects=[], basis="separate geometric, direct fan-out and caller token budgets")

# --- genesis/closure.py ---
def primary(bits=2, heart=False):
    # Row index = 2 * old state + input. H supplies a fixed column.
    size = 2 << bits
    columns = tuple(
        sum(((i >> j) & 1) << i for i in range(size)) for j in range(bits + 1)
    )
    return columns + ((1 << size) - 1,) if heart else columns


def close(bits=2, heart=False):
    recipes = dict.fromkeys(primary(bits, heart))
    rounds = [len(recipes)]
    while True:
        previous = tuple(recipes)
        for a, b in product(previous, repeat=2):
            recipes.setdefault(a & ~b, (a, b))
        if len(recipes) == len(previous):
            return recipes, rounds
        rounds.append(len(recipes))


def materialize(recipes, columns, heart=False):
    inputs = primary(len(columns) - 1, heart)
    taps = {column: i for i, column in enumerate(inputs)}
    gates = []

    def build(column):
        if column not in taps:
            a, b = recipes[column]
            sources = build(a), build(b)
            gates.append(sources)
            taps[column] = len(inputs) + len(gates) - 1
        return taps[column]

    y, *wires = map(build, columns)
    return Circuit(G, tuple(gates), tuple(wires), y, heart)


def complete():
    recipes, rounds = close()
    examples = {}
    for y, u, v in product(recipes, repeat=3):
        key = behavior((u, v), y)
        if key not in examples:
            examples[key] = materialize(recipes, (y, u, v))
    return examples, rounds


def scalar_rows(circuit):
    memory = len(circuit.wires)
    rows = []
    for n in range(1 << memory):
        state = tuple((n >> i) & 1 for i in range(memory))
        row = []
        for bit in (0, 1):
            y, new = circuit.step(state, bit)
            row.append((y, sum(v << i for i, v in enumerate(new))))
        rows.append(tuple(row))
    return tuple(rows)


def audit_closure(examples):
    for key, circuit in examples.items():
        word = distinguish(key, scalar_rows(circuit))
        if word is not None:
            raise ValueError(f"Scalar replay disagrees with {signature(key)} on {word}")


def by_gate_count(bound=4, bits=2, heart=False):
    """Minimum G count at fixed memory, including designs that leave bits unused.

    Merge prefixes with identical available columns. A repeated column can always
    be replaced by fan-out. The last useful gate must drive at least one tap.
    """
    base = primary(bits, heart)
    frontier = {frozenset(base): dict.fromkeys(base)}
    examples = {}
    totals = []
    for depth in range(bound + 1):
        following = {}
        for available, proof in frontier.items():
            last = next(reversed(proof))
            for columns in product(proof, repeat=bits + 1):
                if depth and last not in columns:
                    continue
                key = behavior(columns[1:], columns[0])
                if key not in examples:
                    examples[key] = materialize(proof, columns, heart)
            if depth < bound:
                for a, b in product(proof, repeat=2):
                    result = a & ~b
                    if result not in available:
                        extended = available | {result}
                        if extended not in following:
                            following[extended] = proof | {result: (a, b)}
        totals.append(len(examples))
        frontier = following
    return examples, totals


@cache
def optimal():
    """Prove the least G count for each behavior by eliminating the last useful gate."""
    recipes, _ = close()
    base = frozenset((170, 204, 240))
    sources = defaultdict(list)
    for a, b in product(recipes, repeat=2):
        result = a & ~b
        if result not in base and result not in (a, b):
            sources[result].append((a, b))

    goals = defaultdict(dict)
    for y, u, v in product(recipes, repeat=3):
        key = behavior((u, v), y)
        goals[key][frozenset((y, u, v)) - base] = (y, u, v)

    @cache
    def plan(needed, remaining):
        if len(needed) > remaining:
            return None
        if not needed:
            return ()
        for result in sorted(needed):
            rest = needed - {result}
            for a, b in sources[result]:
                prior = rest | ({a, b} - base)
                if len(prior) >= remaining:
                    continue
                prefix = plan(prior, remaining - 1)
                if prefix is not None:
                    return prefix + ((result, a, b),)
        return None

    winners = {}
    totals = []
    for depth in range(len(recipes) - len(base) + 1):
        for key, choices in goals.items():
            if key in winners:
                continue
            for needed, columns in choices.items():
                steps = plan(needed, depth)
                if steps is not None:
                    proof = {z: (a, b) for z, a, b in steps}
                    winners[key] = materialize(proof, columns)
                    break
        totals.append(len(winners))
        if len(winners) == len(goals):
            plan.cache_clear()
            return winners, totals
    raise RuntimeError("A reachable behavior has no constructive witness")

# --- genesis/continuity.py ---
from collections import deque



def rank_search(edges):
    """Shortest input reaching the minimum possible image of all starting states."""
    start = frozenset(range(len(edges) // 2))
    queue = deque([(start, "")])
    seen = {start}
    best = start
    witness = ""
    while queue:
        states, word = queue.popleft()
        if len(states) < len(best):
            best, witness = states, word
        if len(best) == 1:
            break
        for bit in (0, 1):
            image = frozenset(edges[2 * s + bit] for s in states)
            if image not in seen:
                seen.add(image)
                queue.append((image, word + str(bit)))
    return dict(rank=len(best), word=witness, destinations=sorted(best))


@cache
def codebook(size):
    """Search shortest distance-four binary codes. XOR translation fixes label 0."""
    if size not in range(1, 5):
        raise ValueError("Expected one to four states")
    if size == 1:
        return ("",)
    for width in range(4, 7):
        candidates = [v for v in range(1 << width) if v.bit_count() >= 4]
        for selected in combinations(candidates, size - 1):
            if all((a ^ b).bit_count() >= 4 for a, b in combinations(selected, 2)):
                return tuple(format(value, f"0{width}b") for value in (0, *selected))
    raise RuntimeError("Distance-four code missing")


def decode(book, evidence, radius=1):
    if not book[0]:
        return 0, "stateless"
    if evidence is None:
        return None, "missing"
    if len(evidence) != len(book[0]) or set(evidence) - set("01"):
        return None, "invalid"
    for i, word in enumerate(book):
        distance = sum(a != b for a, b in zip(word, evidence))
        if distance <= radius:
            return i, "corrected" if distance else "intact"
    return None, "damaged"


def code_distance(book) -> int:
    """Minimum pairwise Hamming distance of a checkpoint codebook."""
    if len(book) <= 1 or not book[0]:
        return 0
    return min(
        sum(a != b for a, b in zip(w1, w2))
        for w1, w2 in combinations(book, 2)
    )


def list_decode(book, evidence, max_flips: int | None = None):
    """List-decode checkpoint evidence by scanning a finite Hamming ball.
    Guarantees true state inclusion with zero false exclusions whenever actual flips <= max_flips.
    """
    if not book[0]:
        return [0], "stateless"
    if evidence is None:
        return [], "missing"
    if len(evidence) != len(book[0]) or set(evidence) - set("01"):
        return [], "invalid"
    d = code_distance(book)
    eff_radius = max(0, d - 2) if max_flips is None else max_flips
    if type(eff_radius) is not int or eff_radius < 0:
        raise ValueError("Expected a nonnegative integer flip bound")
    candidates = [
        i
        for i, word in enumerate(book)
        if sum(a != b for a, b in zip(word, evidence)) <= eff_radius
    ]
    if not candidates:
        return [], "beyond_list_radius"
    if len(candidates) == 1:
        return candidates, "list_unique"
    return candidates, "list_narrowed"


def list_fault_profile(book, flips, radius):
    """Exhaust the finite checkpoint fault shell, independently of the input trace."""
    if not 0 <= flips <= radius <= 3:
        raise ValueError("Expected flips <= radius <= 3")
    histogram = {}
    excluded = 0
    for state, stored in enumerate(book):
        for mask in combinations(range(len(stored)), min(flips, len(stored))):
            damaged = "".join(str(1-int(b)) if i in mask else b for i, b in enumerate(stored))
            candidates, _ = list_decode(book, damaged, radius)
            excluded += int(state not in candidates)
            size = str(len(candidates))
            histogram[size] = histogram.get(size, 0) + 1
    return dict(flips=flips, radius=radius, trials=sum(histogram.values()),
                candidate_counts=histogram, true_state_exclusions=excluded)


def corrupt(word, fault):
    if fault == "erase":
        return None
    flips = {"none": 0, "single": 1, "double": 2, "triple": 3}[fault]
    return "".join(str(1 - int(c)) if i < flips else c for i, c in enumerate(word))


def paths_from_reset(rows):
    paths = {0: ""}
    queue = deque([0])
    while queue:
        state = queue.popleft()
        for bit, (_, target) in enumerate(rows[state]):
            if target not in paths:
                paths[target] = paths[state] + str(bit)
                queue.append(target)
    return paths


def rooted(rows, start):
    """Relabel a machine so start becomes state zero for product verification."""
    order = [start] + [i for i in range(len(rows)) if i != start]
    positions = {s: i for i, s in enumerate(order)}
    return tuple(tuple((y, positions[t]) for y, t in rows[i]) for i in order)


class Controller:
    """Hold during H=0, verify a fresh circuit, then settle delayed observations."""

    def __init__(self, rows, circuit, shield="legacy", decode_mode="unique"):
        if decode_mode not in ("unique", "list"):
            raise ValueError(f"Unknown decode_mode: {decode_mode!r}")
        self.rows = rows
        self.circuit = circuit
        self.shield = shield
        self.decode_mode = decode_mode
        self.radius = 1
        if shield in ("legacy", "observe"):
            self.book = codebook(len(rows))
        else:

            self.book, self.radius = protection(len(rows), shield)
        self.paths = paths_from_reset(rows)
        self.checked = {}
        self.memory = self.rebuild(0)
        self.saved = None if shield == "observe" else self.book[0]
        self.possible = {0}
        self.pending = []
        self.down = False
        self.events = []
        self.settlements = {}

    def challenge(self, logical, memory):
        pair = (logical, memory)
        if pair not in self.checked:
            physical = sum(bit << i for i, bit in enumerate(memory))
            witness = distinguish(
                rooted(self.rows, logical), rooted(scalar_rows(self.circuit), physical)
            )
            if witness is not None:
                raise ValueError(f"Restoration refused. Distinguishing input {witness}")
            self.checked[pair] = True

    def rebuild(self, logical):
        """Start with blank registers. No probe output reaches the receiver."""
        memory = (0,) * len(self.circuit.wires)
        for token in self.paths[logical]:
            _, memory = self.circuit.step(memory, int(token))
        self.challenge(logical, memory)
        return memory

    def advance(self, tick, x, now):
        candidates = [self.rows[s][x] for s in sorted(self.possible)]
        after = {t for _, t in candidates}
        values = {y for y, _ in candidates}
        if self.memory is not None:
            y, physical = self.circuit.step(self.memory, x)
            if values != {y} or len(after) != 1:
                raise ValueError("Output disagreement before settlement")
            self.challenge(next(iter(after)), physical)
            self.memory = physical
        elif len(after) == 1:
            for prior in self.possible:
                y, registers = self.circuit.step(self.rebuild(prior), x)
                expected, target = self.rows[prior][x]
                if y != expected:
                    raise ValueError("Recovery output conflict")
                self.challenge(target, registers)
            state = next(iter(after))
            self.memory = self.rebuild(state)
            self.events.append(
                dict(
                    event="synchronized",
                    source=tick,
                    at=now,
                    state=state,
                    path=self.paths[state],
                )
            )
        self.possible = after
        self.saved = (
            self.book[next(iter(after))]
            if len(after) == 1 and self.shield != "observe"
            else None
        )
        if len(values) == 1 and self.memory is not None:
            if tick in self.settlements:
                raise ValueError("Duplicate settlement")
            self.settlements[tick] = (next(iter(values)), now)

    def accept(self, tick, x, high, fault):
        if self.shield == "legacy" and fault == "triple":
            raise ValueError(
                "Three flips exceed the legacy guarantee. Select a tested --shield."
            )
        if not high:
            if not self.down:
                self.events.append(dict(event="outage", at=tick))
                self.outage_bound = 3 if fault == "triple" else 2
                self.saved = (
                    corrupt(self.saved, fault)
                    if self.saved is not None and self.shield != "observe"
                    else None
                )
                self.possible = set()
                self.memory = None
                self.checked.clear()
                self.down = True
            self.pending.append((tick, x))
            return
        if self.down:
            state, status = decode(self.book, self.saved, self.radius)
            narrowed_list: list[int] | None = None
            if (
                state is None
                and self.decode_mode == "list"
                and self.shield != "observe"
                and self.saved is not None
            ):
                l_cands, l_status = list_decode(
                    self.book, self.saved, max_flips=max(self.radius, self.outage_bound)
                )
                if len(l_cands) == 1:
                    state = l_cands[0]
                    status = "list_unique"
                elif 1 < len(l_cands) < len(self.rows):
                    narrowed_list = l_cands
                    status = l_status
            self.possible = (
                {state}
                if state is not None
                else set(narrowed_list)
                if narrowed_list is not None
                else set(range(len(self.rows)))
            )
            self.events.append(
                dict(
                    event="checkpoint",
                    at=tick,
                    status=status,
                    replay=len(self.pending),
                    state=state,
                    candidates=sorted(self.possible),
                )
            )
            if state is not None:
                self.memory = self.rebuild(state)
            self.down = False
            for earlier, bit in self.pending:
                self.advance(earlier, bit, tick)
            self.pending.clear()
        self.advance(tick, x, tick)


def recover(rows, circuit, word, signal, fault="none", shield="legacy", decode_mode="unique"):
    if not word or len(word) != len(signal) or set(word + signal) - set("01"):
        raise ValueError("Expected equally long nonempty binary input and signal")
    if fault not in ("none", "single", "double", "erase", "triple"):
        raise ValueError("Unknown checkpoint fault")
    controller = Controller(rows, circuit, shield, decode_mode=decode_mode)
    for tick, (x, h) in enumerate(zip(word, signal), 1):
        controller.accept(tick, int(x), int(h), fault)
    expected = []
    raw = []
    logical = 0
    memory = (0,) * len(circuit.wires)
    for x, h in zip(word, signal):
        y, logical = rows[logical][int(x)]
        expected.append(str(y))
        z, memory = circuit.step(memory, int(x), int(h))
        raw.append(str(z))
    accepted = []
    times = []
    for tick in range(1, len(word) + 1):
        value, when = controller.settlements.get(tick, ("?", None))
        accepted.append(str(value))
        times.append(when)
    errors = [
        i + 1 for i, (a, b) in enumerate(zip(accepted, expected)) if a != "?" and a != b
    ]
    return dict(
        input=word,
        signal=signal,
        fault=fault,
        expected="".join(expected),
        unprotected="".join(raw),
        settled="".join(accepted),
        settled_at=times,
        held=[i + 1 for i, v in enumerate(times) if v is None],
        incorrect=errors,
        events=controller.events,
        final="offline"
        if controller.down
        else "verified"
        if controller.memory is not None
        else "ambiguous",
        shield=shield,
        decode_mode=decode_mode,
        **({"list_profile": list_fault_profile(controller.book,
            {"none": 0, "single": 1, "double": 2, "triple": 3}[fault],
            max(controller.radius, 3 if fault == "triple" else 2))}
            if decode_mode == "list" and fault != "erase" and shield != "observe" else {}),
        checkpoint_bits=0 if shield == "observe" else len(controller.book[0]),
        pending=len(controller.pending),
        candidates=sorted(controller.possible),
        best_observation=rank_search(tuple(t for row in rows for _, t in row)),
    )


class ReplayIndex:
    """Build O(sqrt(T)) state maps once, then answer repeated cuts in O(sqrt(T)) time."""

    def __init__(self, rows, word, catalyst=None):
        from math import isqrt
        if not rows or not word or set(word) - set("01"):
            raise ValueError("Expected a machine and a nonempty binary word")
        self.rows = tuple(tuple(row) for row in rows)
        self.word = word
        self.block_size = isqrt(len(word) - 1) + 1
        self.summaries = []
        n = len(rows)
        scratch = [0] * n if catalyst is None else catalyst
        original = tuple(scratch[:n])
        try:
            if len(scratch) < n:
                scratch.extend([0] * (n - len(scratch)))
            for start in range(0, len(word), self.block_size):
                for s in range(n):
                    scratch[s] = s
                for ch in word[start:start + self.block_size]:
                    x = int(ch)
                    for s in range(n):
                        scratch[s] = self.rows[scratch[s]][x][1]
                self.summaries.append(tuple(scratch[:n]))
        finally:
            scratch[:n] = original
        self.restored = tuple(scratch[:n]) == original

    def cuts(self, ticks):
        """Account for one build across all requested cuts."""
        if not ticks:
            raise ValueError("Supply at least one tick")
        cuts = [self.cut(tick) for tick in ticks]
        return dict(build_transitions=len(self.word) * len(self.rows),
                    stored_summaries=len(self.summaries),
                    replay_steps=sum(c["replay_steps"] for c in cuts),
                    cuts=[{k: c[k] for k in ("target_tick", "state_after_tick",
                          "output_at_tick", "replay_steps")} for c in cuts])

    def cut(self, target_tick=None):
        k = len(self.word) if target_tick is None else target_tick
        if not isinstance(k, int) or not 1 <= k <= len(self.word):
            raise ValueError(f"target_tick {k} outside 1..{len(self.word)}")
        block = (k - 1) // self.block_size
        state = 0
        for i in range(block):
            state = self.summaries[i][state]
        start = block * self.block_size
        for pos in range(start, k):
            output, state = self.rows[state][int(self.word[pos])]
        return dict(horizon=len(self.word), target_tick=k, block_size=self.block_size,
                    stored_summaries=len(self.summaries), peak_stored_checkpoints=len(self.summaries),
                    build_transitions=len(self.word) * len(self.rows), replay_steps=block + k - start,
                    output_at_tick=output, state_after_tick=state, catalyst_restored=self.restored)


def sqrt_tree_replay(rows, word: str, target_tick: int | None = None, catalyst=None) -> dict:
    """One-shot build and query. Reuse ReplayIndex for multiple cuts."""
    return ReplayIndex(rows, word, catalyst).cut(target_tick)

# --- genesis/supply.py ---
def accessible(n):
    """Reachable transition graphs, uniquely numbered in BFS order from state 0."""
    for edges in product(range(n), repeat=2 * n):
        known = 1
        for position, target in enumerate(edges):
            if position >= 2 * known or target > known:
                break
            if target == known:
                known += 1
        else:
            if known == n:
                yield edges


def census(n):
    """Count minimal binary Mealy machines. One bit per assignment of output labels."""
    if n not in range(1, 5):
        raise ValueError("Expected 1..4 states")
    pairs = tuple(combinations(range(n), 2))
    assignments = 4**n
    full = (1 << assignments) - 1
    equal = {
        (u, v): sum(
            1 << labels
            for labels in range(assignments)
            if (labels >> (2 * u)) & 3 == (labels >> (2 * v)) & 3
        )
        for u, v in pairs
    }
    graphs = total = retained = indefinite = 0
    ranks = Counter()
    lengths = Counter()
    for edges in accessible(n):
        graphs += 1
        indistinguishable = 0
        for start in pairs:
            pending, visited = [start], {start}
            mask = full
            while pending:
                u, v = pending.pop()
                mask &= equal[u, v]
                for bit in (0, 1):
                    a, b = edges[2 * u + bit], edges[2 * v + bit]
                    pair = (min(a, b), max(a, b))
                    if a != b and pair not in visited:
                        visited.add(pair)
                        pending.append(pair)
            indistinguishable |= mask
        count = assignments - indistinguishable.bit_count()
        total += count
        recovery = rank_search(edges)
        ranks[recovery["rank"]] += count
        if recovery["rank"] == 1:
            lengths[len(recovery["word"])] += count
        after_two = {edges[2 * edges[2 * state]] for state in range(n)}
        if len(after_two) > 1:
            retained += count
        if len({edges[2 * state] for state in after_two}) > 1:
            indefinite += count
    return dict(
        states=n,
        graphs=graphs,
        minimal_behaviors=total,
        retain_after_00=retained,
        retain_indefinitely=indefinite,
        minimum_rank=dict(sorted(ranks.items())),
        reset_lengths=dict(sorted(lengths.items())),
    )


@cache
def library(bits):
    gate_limit = (1, 6, 4)[bits]
    return by_gate_count(gate_limit, bits, True)


@cache
def basis(bits):
    return close(bits, True)


def encode(rows, codes, bits):
    """Truth columns for output, next q0, next q1. Unused states return to zero."""
    columns = [0] * (bits + 1)
    for old, row in enumerate(rows):
        for x, (y, new) in enumerate(row):
            offset = 2 * codes[old] + x
            columns[0] |= y << offset
            for index in range(bits):
                columns[1 + index] |= ((codes[new] >> index) & 1) << offset
    return tuple(columns)


def construct(rows):
    """A total constructive compiler for all minimal machines with up to four states."""
    bits = (len(rows) - 1).bit_length()
    if bits > 2:
        raise ValueError("More than four distinct states")
    recipes, _ = basis(bits)
    candidates = []
    for rest in permutations(range(1, 1 << bits), len(rows) - 1):
        columns = encode(rows, (0, *rest), bits)
        candidates.append(materialize(recipes, columns, True))
    return min(candidates, key=lambda c: len(c.gates))


def synthesize(rows, bits, budget):
    required = (len(rows) - 1).bit_length()
    if required > bits:
        return None, dict(
            status="unrealizable in declared family", minimum_bits=required
        )
    if required < 2:
        small = library(required)[0][rows]
        if budget is None or len(small.gates) <= budget:
            return small, dict(
                minimum_bits=required, minimum_gates_at_minimum_bits=len(small.gates)
            )
    bounded, totals = library(bits)
    if rows in bounded:
        circuit = bounded[rows]
        if budget is None or len(circuit.gates) <= budget:
            return circuit, dict(
                minimum_bits=required, minimum_gates=len(circuit.gates)
            )
        return None, dict(
            status="unrealizable in declared family", minimum_gates=len(circuit.gates)
        )
    if budget is not None and budget < len(totals):
        return None, dict(
            status="unrealizable in declared family", searched_through=budget
        )
    circuit = construct(rows)
    if budget is not None and len(circuit.gates) > budget:
        return None, dict(
            status="undetermined within budget",
            searched_through=len(totals) - 1,
            known_construction=len(circuit.gates),
        )
    return circuit, dict(minimum_bits=required, gate_lower_bound=len(totals))


def describe_circuit(circuit):
    return dict(
        op=circuit.op,
        supply="high" if circuit.heart else "none",
        bits=len(circuit.wires),
        gates=len(circuit.gates),
        equations=circuit.equations(),
        wiring=dict(gates=circuit.gates, registers=circuit.wires, output=circuit.out),
    )


def genesis_compile_anchor(anchor, op=G, supply=None):
    """Constructively synthesize and verify a binary circuit from any Anchor Code 2.0 contract."""
    target = anchor.binary()
    powered = anchor.heart if supply is None else supply == "high"
    base = dict(
        anchor=anchor.name,
        signature=signature(target),
        op=op,
        maximum_bits=anchor.bits,
        maximum_gates=anchor.gates,
        supply="high" if powered else "none",
    )
    if powered:
        if op != G:
            raise ValueError("The high supply experiment uses G (0010)")
        circuit, info = synthesize(target, anchor.bits, anchor.gates)
        if circuit is None:
            return dict(**base, **info)
        proof = verify_anchor(anchor, circuit)
        if not proof["equivalent"]:
            raise RuntimeError(f"Heart synthesis mismatch: {proof}")
        return dict(
            **base,
            **info,
            status="verified",
            implementation=describe_circuit(circuit),
            check=proof,
            circuit=circuit,
        )
    if anchor.bits < 2 and (anchor.gates is None or anchor.gates > 3):
        if op != G:
            raise ValueError("Use a finite budget of 0..3 for other operations")
        recipes, _ = close(anchor.bits)
        examples, _ = by_gate_count(len(recipes) - anchor.bits - 1, anchor.bits)
        examples = {
            key: c
            for key, c in examples.items()
            if anchor.gates is None or len(c.gates) <= anchor.gates
        }
    elif anchor.gates is None or anchor.gates > 3:
        if op != G:
            raise ValueError("Use a finite budget of 0..3 for other operations")
        if anchor.gates == 4:
            examples, _ = by_gate_count(4)
        else:
            winners, _ = optimal()
            examples = {
                key: c
                for key, c in winners.items()
                if anchor.gates is None or len(c.gates) <= anchor.gates
            }
    else:
        examples = search(op, anchor.bits, anchor.gates).best
    circuit = examples.get(target)
    if circuit is None:
        return dict(
            **base,
            status="unrealizable in declared family",
            behaviors_checked=len(examples),
        )
    proof = verify_anchor(anchor, circuit)
    if not proof["equivalent"]:
        raise RuntimeError(f"Synthesis mismatch: {proof}")
    return dict(
        **base,
        status="verified",
        implementation=describe_circuit(circuit),
        check=proof,
        circuit=circuit,
    )


def genesis_trace(circuit, word, supply):
    """Inject low samples while clocks keep advancing. Compare with the nominal run."""
    if not word or len(word) != len(supply) or set(word + supply) - set("01"):
        raise ValueError("Input and H must be equal-length nonempty binary strings")
    memory = nominal = (0,) * len(circuit.wires)
    expected, observed, states = [], [], []
    for x, h in zip(word, supply):
        correct, nominal = circuit.step(nominal, int(x))
        actual, memory = circuit.step(memory, int(x), int(h))
        expected.append(str(correct))
        observed.append(str(actual))
        states.append(memory)
    return dict(
        input=word,
        supply=supply,
        nominal="".join(expected),
        observed="".join(observed),
        after=states,
        disagreements=[
            i + 1 for i, (a, b) in enumerate(zip(expected, observed)) if a != b
        ],
    )


def genesis_survey():
    counts = [census(n) for n in range(1, 5)]
    families = []
    for bits in range(3):
        recipes, rounds = basis(bits)
        if len(recipes) != 2 ** (2 << bits):
            raise RuntimeError("Incomplete Boolean closure")
        for column in recipes:
            circuit = materialize(recipes, [column] + [0] * bits, True)
            truth = sum(
                y << (2 * s + x)
                for s, row in enumerate(scalar_rows(circuit))
                for x, (y, _) in enumerate(row)
            )
            if truth != column:
                raise RuntimeError("Column failed scalar replay")
        circuits, totals = library(bits)
        audit_closure(circuits)
        total = sum(row["minimal_behaviors"] for row in counts[: 1 << bits])
        if bits < 2 and total != len(circuits):
            raise RuntimeError("Census and enumeration disagree")
        families.append(
            dict(
                bits=bits,
                closure=rounds,
                behaviors_by_gate_budget=totals,
                total=total,
                labeled_implementations=len(recipes) ** (bits + 1),
            )
        )
    return dict(
        census=counts,
        families=families,
        retain_after_00=sum(r["retain_after_00"] for r in counts),
        retain_indefinitely=sum(r["retain_indefinitely"] for r in counts),
    )


def browser_library():
    """Compact witnesses for small budgets plus all recipes for the general case."""
    designs = {}
    for bits in range(3):
        for key, circuit in library(bits)[0].items():
            designs.setdefault(
                signature(key), (circuit.gates, circuit.wires, circuit.out)
            )
    return dict(designs=designs, recipes=basis(2)[0])

# --- genesis/immunity.py ---
FIXTURES = (
    "parity",
    "remember",
    "rhythm",
    "count-four",
    "fourth",
    "inbox",
    "echo",
    "long-reset",
)
SHIELDS = ("observe", "detect", "repair1", "repair2", "repair3")
PROFILE = "genesis-immunity-v1"
PORTFOLIO_PROFILE = "mantle-organ-immunity-v1"


def width_bound(size, distance):
    if size == 1:
        return 0
    pairs = size * (size - 1) // 2
    capacity = size * size // 4
    return (distance * pairs + capacity - 1) // capacity


@cache
def protection(size, shield):
    if size not in (1, 2, 3, 4) or shield not in SHIELDS[1:]:
        raise ValueError("Expected 1..4 states and a checkpoint policy")
    radius = SHIELDS.index(shield) - 1
    distance = 3 + radius + 1
    if size == 1:
        return ("",), radius
    width = width_bound(size, distance)
    cuts = [
        (0, *col)
        for col in combinations_bits(size - 1)
        if (1 + len(col)) // 2 <= sum(col) <= (size + 1) // 2
    ]
    for columns in combinations_with_replacement(cuts, width):
        words = tuple("".join(str(v) for v in row) for row in zip(*columns))
        if all(
            sum(a != b for a, b in zip(left, right)) >= distance
            for left, right in combinations(words, 2)
        ):
            return words, radius
    raise RuntimeError("No code at the lower bound")


def combinations_bits(width):
    for i in range(1 << width):
        yield tuple(int(bit) for bit in format(i, f"0{width}b"))


def inject(word, positions):
    return "".join(str(1 - int(c)) if i in positions else c for i, c in enumerate(word))


@cache
def fault_survey(size, shield):
    if shield == "legacy":
        book, radius = codebook(size), 1
    else:
        book, radius = protection(size, shield)
    width = len(book[0])
    counts = Counter()
    failures = set()
    witness = None
    for source, word in enumerate(book):
        for weight in range(4):
            for flips in combinations(range(width), weight):
                damaged = inject(word, flips)
                received, _ = decode(book, damaged, radius)
                if received is None:
                    counts["held"] += 1
                elif received == source:
                    counts["right"] += 1
                else:
                    counts["wrong"] += 1
                    mask = tuple(i + 1 for i in flips)
                    failures.add(mask)
                    if witness is None:
                        witness = dict(
                            source=source,
                            original=word,
                            mask=mask,
                            observed=damaged,
                            accepted=received,
                        )
    flowers = []
    for a, b, c in combinations(map(frozenset, sorted(failures)), 3):
        core = a & b
        if core and core == a & c == b & c:
            flowers.append(
                dict(core=sorted(core), masks=[sorted(t) for t in (a, b, c)])
            )
    return dict(
        shield=shield,
        words=book,
        width=width,
        radius=radius,
        right=counts["right"],
        held=counts["held"],
        wrong=counts["wrong"],
        failures=sorted(failures),
        witness=witness,
        sunflowers=len(flowers),
        example=flowers[0] if flowers else None,
    )


def transitions(rows):
    start = tuple(range(len(rows)))
    queue = deque([start])
    graph = {}
    while queue:
        s = queue.popleft()
        if s in graph or len(s) == 1:
            continue
        images = [tuple(sorted({rows[i][x][1] for i in s})) for x in (0, 1)]
        graph[s] = images
        queue.extend(images)
    return graph


def expected_steps(graph):
    states = list(graph)
    equations = [
        [Q(int(i == j)) - Q(graph[s].count(t), 2) for j, t in enumerate(states)]
        + [Q(1)]
        for i, s in enumerate(states)
    ]
    for i in range(len(states)):
        row = equations[i]
        pivot = row[i]
        if not pivot:
            raise RuntimeError("Nonabsorbing state in finite-mean system")
        row = [v / pivot for v in row]
        for j, other in enumerate(equations):
            if i != j:
                equations[j] = [v - other[i] * a for v, a in zip(other, row)]
        equations[i] = row
    return {s: r[-1] for s, r in zip(states, equations)}


def probability(rows, deadline):
    graph = transitions(rows)
    start = tuple(range(len(rows)))
    best = rank_search(tuple(t for row in rows for _, t in row))
    times = expected_steps(graph) if best["rank"] == 1 else None
    frontier = Counter({start: 1})
    success = []
    for tick in range(deadline + 1):
        success.append((1 << tick) - sum(n for s, n in frontier.items() if len(s) > 1))
        following = Counter()
        for s, count in frontier.items():
            for t in graph.get(s, (s, s)):
                following[t] += count
        frontier = following
    return dict(
        best=best,
        mean=None if times is None else str(times.get(start, 0)),
        expectations=None
        if times is None
        else {"".join(map(str, s)): str(t) for s, t in times.items()},
        recovered_words=success,
    )


def allocate(items, budget, deadline):
    """Maximize sum of state-certainty probabilities. Tie-break on cost, then manifest order."""
    if not items:
        return dict(budget=budget, used=0, deadline=deadline, score=0, maximum=0, selection=[])
    denominator = 1 << deadline
    plans = {0: (0, ())}
    for item in items:
        updated = {}
        natural = item["natural"]["recovered_words"][deadline]
        for cost, (value, choices) in plans.items():
            for index, option in enumerate(item["candidates"]):
                spent = cost + option["width"]
                if spent > budget:
                    continue
                score = value + index * denominator + (4 - index) * natural
                trail = choices + (index,)
                previous = updated.get(spent)
                if (
                    previous is None
                    or score > previous[0]
                    or (score == previous[0] and trail < previous[1])
                ):
                    updated[spent] = (score, trail)
        plans = updated
    used = min(plans, key=lambda c: (-plans[c][0], c))
    best, choices = plans[used]
    return dict(
        budget=budget,
        used=used,
        deadline=deadline,
        score=best,
        maximum=4 * denominator * len(items),
        selection=[SHIELDS[i] for i in choices],
    )


def _assess_parsed(rule, source_name: str, source_bytes: bytes, horizon: int = 64) -> dict:
    rows = rule.binary()
    if len(rows) > 4:
        raise ValueError("Immunity requires at most four distinct states")
    circuit, info = synthesize(rows, rule.bits, rule.gates)
    if circuit is None:
        raise ValueError(info["status"])
    options = [dict(shield="observe", width=0)]
    for shield in SHIELDS[1:]:
        survey = fault_survey(len(rows), shield)
        if survey["wrong"]:
            raise RuntimeError("Unsafe candidate")
        options.append(dict(shield=shield, width=survey["width"]))
    return dict(
        anchor=rule.name,
        source=source_name,
        sha256=sha256(source_bytes).hexdigest(),
        rows=rows,
        wiring=dict(gates=circuit.gates, registers=circuit.wires, output=circuit.out),
        natural=probability(rows, horizon),
        candidates=options,
    )


def assess_source(anchor_source: str, source_name: str = "inline.anchor", horizon: int = 64) -> dict:
    """Assess an inline Anchor Code 2.0 binary machine under fault & deadline Immunity."""
    raw = anchor_source.encode("utf-8")
    return _assess_parsed(parse_anchor(anchor_source), source_name, raw, horizon=horizon)


def assess(path, horizon=64):
    rule, raw, name = _load_anchor_with_bytes(path)
    return _assess_parsed(rule, name, raw, horizon=horizon)


def certificate(budget=24, deadline=16):
    if not 0 <= budget <= 128 or not 0 <= deadline <= 64:
        raise ValueError("Budget must be 0..128 bits, deadline 0..64 observations")
    items = [assess(name) for name in FIXTURES]
    codes = {
        str(n): {shield: fault_survey(n, shield) for shield in ("legacy", *SHIELDS[1:])}
        for n in range(1, 5)
    }
    return dict(
        profile=PROFILE,
        codebooks=codes,
        items=items,
        allocation=allocate(items, budget, deadline),
    )


def portfolio_certificate(named_sources: list[tuple[str, str]], budget: int = 24, deadline: int = 16) -> dict:
    """Generate an independently auditable Immunity Certificate for a dynamic set of BioSoftware Anchors."""
    if not 0 <= budget <= 128 or not 0 <= deadline <= 64:
        raise ValueError("Budget must be 0..128 bits, deadline 0..64 observations")
    if not named_sources:
        return certificate(budget=budget, deadline=deadline)
    items = [assess_source(src, source_name=name) for name, src in named_sources]
    codes = {
        str(n): {shield: fault_survey(n, shield) for shield in ("legacy", *SHIELDS[1:])}
        for n in range(1, 5)
    }
    return dict(
        profile=PORTFOLIO_PROFILE,
        codebooks=codes,
        items=items,
        allocation=allocate(items, budget, deadline),
    )


def sunflower_saturation(
    named_sets: dict[str, set[str] | list[str] | tuple[str, ...]],
    petals: int = 3,
) -> dict:
    """Quantify portfolio shared-core saturation against the classical Erdos-Rado bound
    and a descriptive r^k scale. The classical bound permits an empty core.
    """
    if petals < 3:
        raise ValueError("Sunflower analysis requires petals >= 3")
    unique_sets = {frozenset(v) for v in named_sets.values() if v}
    n_unique = len(unique_sets)
    max_k = max((len(s) for s in unique_sets), default=0)
    fact_k = 1
    for i in range(2, max_k + 1):
        fact_k *= i
    erdos_rado_bound = ((petals - 1) ** max_k) * fact_k if max_k > 0 else 0
    exp_regime_scale = (petals ** max_k) if max_k > 0 else 0
    return {
        "named_members": len([k for k, v in named_sets.items() if v]),
        "distinct_sets": n_unique,
        "max_set_size": max_k,
        "petals": petals,
        "classical_bound_allows_empty_core": True,
        "scale_is_certified_bound": False,
        "exponential_regime_scale": exp_regime_scale,
        "unconditional_erdos_rado_bound": erdos_rado_bound,
        "exponential_saturation_ratio": round(n_unique / max(1, exp_regime_scale), 4) if max_k > 0 else 0.0,
        "sunflower_unconditionally_forced": bool(max_k > 0 and n_unique > erdos_rado_bound),
    }


def _find_disjoint_petals(
    candidates: list[tuple[str, frozenset[str]]],
    target: int,
) -> list[str] | None:
    """Backtracking search for `target` members with pairwise-disjoint residual petals."""
    chosen_names: list[str] = []
    used_elements: set[str] = set()

    def backtrack(start_idx: int) -> bool:
        if len(chosen_names) == target:
            return True
        remaining_needed = target - len(chosen_names)
        if len(candidates) - start_idx < remaining_needed:
            return False
        for idx in range(start_idx, len(candidates)):
            name, residual = candidates[idx]
            if not (residual & used_elements):
                chosen_names.append(name)
                used_elements.update(residual)
                if backtrack(idx + 1):
                    return True
                used_elements.difference_update(residual)
                chosen_names.pop()
        return False

    return list(chosen_names) if backtrack(0) else None


def find_sunflower_cores(
    named_sets: dict[str, set[str] | list[str] | tuple[str, ...]],
    petals: int = 3,
) -> list[dict]:
    """Kernelized r-petal sunflower fragility-core detector across named dependency or fault sets.
    Prunes elements with frequency < petals before extracting shared cores with pairwise-disjoint residuals.
    """
    if petals < 3:
        raise ValueError("Sunflower core detection requires petals >= 3")
    normalized = {k: frozenset(v) for k, v in sorted(named_sets.items()) if v}
    if len(normalized) < petals:
        return []

    # Frequency kernelization: only elements appearing in >= petals sets can inhabit a non-empty r-sunflower core
    freq = Counter(el for s in normalized.values() for el in s)
    high_freq = {el for el, cnt in freq.items() if cnt >= petals}
    if not high_freq:
        return []
    active_keys = [k for k, s in normalized.items() if s & high_freq]
    if len(active_keys) < petals:
        return []

    candidate_cores: set[tuple[str, ...]] = set()
    for ka, kb in combinations(active_keys, 2):
        inter = (normalized[ka] & normalized[kb]) & high_freq
        if inter:
            # Exact pairwise intersection sa & sb (must match full intersection, not just high_freq projection)
            full_inter = normalized[ka] & normalized[kb]
            if full_inter <= high_freq:
                candidate_cores.add(tuple(sorted(full_inter)))

    results: list[dict] = []
    for core_key in sorted(candidate_cores):
        core_set = frozenset(core_key)
        containing = [
            (k, normalized[k] - core_set)
            for k in active_keys
            if core_set <= normalized[k]
        ]
        if len(containing) < petals:
            continue
        witness = _find_disjoint_petals(containing, petals)
        if witness is None:
            continue
        # Retain an independently checkable nonempty-core certificate.
        if any(normalized[a] & normalized[b] != core_set for a, b in combinations(witness, 2)):
            raise RuntimeError("Invalid sunflower certificate")
        entry = dict(core=list(core_key), petals=petals, example_petals=witness,
                     residuals={name: sorted(normalized[name] - core_set) for name in witness},
                     distinct_sets=len({normalized[name] for name in witness}),
                     verified_pairs=petals * (petals - 1) // 2)
        if petals == 3:
            # Count triangles in the disjointness graph with forward bitsets.
            forward = [0] * len(containing)
            total = 0
            for i in reversed(range(len(containing))):
                for j in range(len(containing) - 1, i, -1):
                    if containing[i][1].isdisjoint(containing[j][1]):
                        total += (forward[i] & forward[j]).bit_count()
                        forward[i] |= 1 << j
            entry["triples"] = total
        results.append(entry)
    return results


def _second_eigenvalue_modulus(matrix: list[list[float]]) -> float:
    """Compute |lambda_2| of a small row-stochastic transition matrix (n <= 16, stdlib-only)."""
    n = len(matrix)
    if n <= 1:
        return 0.0
    if n == 2:
        # Trace = 1 + lambda_2 for any 2x2 row-stochastic matrix
        return abs((matrix[0][0] + matrix[1][1]) - 1.0)
    # Find stationary left-eigenvector via Cesaro power iteration, then deflate rank-1 Perron mode
    pi = [1.0 / n] * n
    acc = [0.0] * n
    steps = 120
    for _ in range(steps):
        nxt = [sum(pi[i] * matrix[i][j] for i in range(n)) for j in range(n)]
        pi = nxt
        for j in range(n):
            acc[j] += pi[j]
    total = sum(acc) or 1.0
    pi = [v / total for v in acc]
    # Deflated matrix B = P - 1 * pi^T has eigenvalues {0, lambda_2, ..., lambda_n}
    deflated = [[matrix[i][j] - pi[j] for j in range(n)] for i in range(n)]
    # Estimate spectral radius of B via normalized power iteration on basis vectors + A^k norm
    best = 0.0
    for start in range(n):
        vec = [1.0 if i == start else 0.0 for i in range(n)]
        for _ in range(60):
            nxt = [sum(deflated[i][j] * vec[j] for j in range(n)) for i in range(n)]
            norm = sum(v * v for v in nxt) ** 0.5
            if norm < 1e-12:
                vec = [0.0] * n
                break
            vec = [v / norm for v in nxt]
        nxt = [sum(deflated[i][j] * vec[j] for j in range(n)) for i in range(n)]
        ratio = sum(v * v for v in nxt) ** 0.5
        if ratio > best:
            best = ratio
    return min(1.0, round(best, 6))


def spectral_envelope(rows, horizon: int = 32, confidence_sigma: float = 3.0) -> dict:
    """Compute exact finite-horizon output bounds and Markov spectral gap for a binary Mealy machine.

    Uses exact DP for deterministic reachable [min, max] output counts and exact finite-horizon
    first/second moments under fair independent inputs, paired with the transfer-matrix spectral
    gap (1 - |lambda_2|). Analogous to an explicit-formula baseline + error envelope.
    """
    from math import exp, isfinite, sqrt

    if not rows or not isinstance(rows, (list, tuple)) or len(rows) > 16:
        raise ValueError("Expected a binary Mealy machine with 1..16 states")
    if type(horizon) is not int or not 1 <= horizon <= 10000:
        raise ValueError("Expected integer horizon in 1..10000")
    if type(confidence_sigma) not in (int, float) or not isfinite(confidence_sigma) or confidence_sigma <= 0:
        raise ValueError("Expected positive finite confidence_sigma")
    n = len(rows)
    P = [[0.0] * n for _ in range(n)]
    for s, row in enumerate(rows):
        if len(row) != 2:
            raise ValueError("Expected binary input transitions (0 and 1)")
        for y, nxt in row:
            if y not in (0, 1) or not (0 <= nxt < n):
                raise ValueError("Expected binary outputs and valid state indices")
            P[s][nxt] += 0.5

    # Exact deterministic min/max output count over `horizon` ticks starting from state 0
    dp_min = [None] * n
    dp_max = [None] * n
    dp_min[0] = 0
    dp_max[0] = 0
    # Exact probability mass p[s], first moment m1[s] = E[Y_t * 1_{S=s}], second moment m2[s] = E[Y_t^2 * 1_{S=s}]
    prob = [0.0] * n
    m1 = [0.0] * n
    m2 = [0.0] * n
    prob[0] = 1.0
    for _ in range(horizon):
        nxt_min = [None] * n
        nxt_max = [None] * n
        nxt_p = [0.0] * n
        nxt_m1 = [0.0] * n
        nxt_m2 = [0.0] * n
        for s in range(n):
            if dp_min[s] is not None:
                for y, t in rows[s]:
                    cand_lo = dp_min[s] + y
                    cand_hi = dp_max[s] + y
                    if nxt_min[t] is None or cand_lo < nxt_min[t]:
                        nxt_min[t] = cand_lo
                    if nxt_max[t] is None or cand_hi > nxt_max[t]:
                        nxt_max[t] = cand_hi
            ps = prob[s]
            if ps > 0.0:
                s1 = m1[s]
                s2 = m2[s]
                for y, t in rows[s]:
                    nxt_p[t] += 0.5 * ps
                    nxt_m1[t] += 0.5 * (s1 + y * ps)
                    nxt_m2[t] += 0.5 * (s2 + 2.0 * y * s1 + (y * y) * ps)
        dp_min, dp_max = nxt_min, nxt_max
        prob, m1, m2 = nxt_p, nxt_m1, nxt_m2

    det_min = min(v for v in dp_min if v is not None)
    det_max = max(v for v in dp_max if v is not None)
    mean = sum(m1)
    second = sum(m2)
    variance = max(0.0, second - mean * mean)
    std = sqrt(variance)
    lam2 = _second_eigenvalue_modulus(P)
    gap = round(max(0.0, 1.0 - lam2), 6)
    spec_low = max(float(det_min), mean - confidence_sigma * std)
    spec_high = min(float(det_max), mean + confidence_sigma * std)
    return {
        "profile": "mantle-spectral-v1",
        "states": n,
        "horizon": horizon,
        "confidence_sigma": float(confidence_sigma),
        "second_eigenvalue_modulus": lam2,
        "spectral_gap": gap,
        "expected_ones": round(mean, 6),
        "variance": round(variance, 6),
        "std_dev": round(std, 6),
        "hard_bounds": [det_min, det_max],
        "spectral_bounds": [round(spec_low, 6), round(spec_high, 6)],
        "bernstein_tail_bound": (
            0.0
            if std <= 1e-12
            else round(
                min(
                    1.0,
                    2.0
                    * exp(
                        -(max(gap, 1.0 / horizon) * (confidence_sigma * std) ** 2)
                        / max(1e-12, 2.0 * (variance + (confidence_sigma * std) / 3.0))
                    ),
                ),
                8,
            )
        ),
        "authority": "NONE",
    }


def check_spectral_anomaly(rows, observed_outputs: str, confidence_sigma: float = 3.0) -> dict:
    """Evaluate an observed binary output stream against exact hard bounds and spectral envelope."""
    if not isinstance(observed_outputs, str) or not observed_outputs or set(observed_outputs) - set("01"):
        raise ValueError("Expected a nonempty binary observed_outputs string")
    env = spectral_envelope(rows, horizon=len(observed_outputs), confidence_sigma=confidence_sigma)
    ones = observed_outputs.count("1")
    det_min, det_max = env["hard_bounds"]
    spec_low, spec_high = env["spectral_bounds"]
    impossible = not (det_min <= ones <= det_max)
    breach = impossible or not (spec_low - 1e-9 <= ones <= spec_high + 1e-9)
    std = env["std_dev"]
    mean = env["expected_ones"]
    if std > 1e-12:
        z_score = round(abs(ones - mean) / std, 4)
    else:
        z_score = 0.0 if abs(ones - mean) < 1e-9 else None
    if impossible:
        status = "impossible_under_spec"
        pain_delta = 8
    elif breach:
        status = "envelope_breach"
        pain_delta = 4
    else:
        status = "within_envelope"
        pain_delta = 0
    return {
        "observed_length": len(observed_outputs),
        "observed_ones": ones,
        "status": status,
        "impossible_under_spec": impossible,
        "envelope_breach": breach,
        "z_score": z_score,
        "recommended_pain_delta": pain_delta,
        "envelope": env,
        "authority": "NONE",
    }


def _exact_det_fraction(mat: list[list[Fraction]]) -> Fraction:
    n = len(mat)
    if n == 0:
        return Q(1)
    a = [list(row) for row in mat]
    det = Q(1)
    for col in range(n):
        pivot = None
        for r in range(col, n):
            if a[r][col] != 0:
                pivot = r
                break
        if pivot is None:
            return Q(0)
        if pivot != col:
            a[col], a[pivot] = a[pivot], a[col]
            det = -det
        pv = a[col][col]
        det *= pv
        for r in range(col + 1, n):
            factor = a[r][col] / pv
            if factor != 0:
                for c in range(col, n):
                    a[r][c] -= factor * a[col][c]
    return det


def whittle_path_count(transition_counts: list[list[int]], start: int, end: int) -> int:
    """Exact combinatorial count of directed paths from start to end with transition matrix F (Whittle/BEST, arXiv:2605.09113)."""
    from math import factorial

    n = len(transition_counts)
    if n == 0 or any(len(row) != n for row in transition_counts):
        raise ValueError("Expected a nonempty square transition-count matrix")
    if not (0 <= start < n and 0 <= end < n):
        raise ValueError("start and end must be valid state indices")
    if any(type(v) is not int or v < 0 for row in transition_counts for v in row):
        raise ValueError("Transition counts must be nonnegative integers")

    out_deg = [sum(transition_counts[i]) for i in range(n)]
    in_deg = [sum(transition_counts[i][j] for i in range(n)) for j in range(n)]
    total_edges = sum(out_deg)
    if total_edges == 0:
        return 1 if start == end else 0
    for i in range(n):
        expected_diff = (1 if i == start else 0) - (1 if i == end else 0)
        if out_deg[i] - in_deg[i] != expected_diff:
            return 0

    # Add a single virtual closing edge end -> start so every valid start->end path corresponds
    # bijectively to an Eulerian tour starting at `start` and finishing with the virtual edge.
    aug = [list(row) for row in transition_counts]
    aug[end][start] += 1
    active = [i for i in range(n) if sum(aug[i]) > 0]
    if start not in active or end not in active:
        return 0
    idx = {v: k for k, v in enumerate(active)}
    m = len(active)
    deg = [sum(aug[v]) for v in active]
    lap = [
        [
            Q(deg[i] - aug[active[i]][active[j]]) if i == j else Q(-aug[active[i]][active[j]])
            for j in range(m)
        ]
        for i in range(m)
    ]
    root = idx[start]
    minor = [
        [lap[r][c] for c in range(m) if c != root]
        for r in range(m)
        if r != root
    ]
    arborescences = _exact_det_fraction(minor)
    if arborescences <= 0:
        return 0
    num = arborescences
    for d in deg:
        num *= factorial(d - 1)
    den = 1
    for i in range(n):
        for j in range(n):
            den *= factorial(transition_counts[i][j])
    result = num / den
    if result.denominator != 1:
        raise RuntimeError(f"Non-integer Whittle path count: {result}")
    return int(result)


def expurgated_codebook(size: int, min_distance: int, width: int) -> tuple[str, ...]:
    """Construct a binary error-correcting codebook via bad-pair graph expurgation (arXiv:2605.09113)."""
    if type(size) is not int or size < 1:
        raise ValueError("Expected positive integer codebook size")
    if type(min_distance) is not int or min_distance < 1:
        raise ValueError("Expected positive min_distance")
    if type(width) is not int or not 1 <= width <= 14:
        raise ValueError("Expected width in 1..14")
    if size == 1:
        return ("0" * width,)
    # Greedy independent-set extraction on the complement of the bad-pair graph (anchored at 0)
    chosen = [0]
    for cand in range(1, 1 << width):
        if all((cand ^ prev).bit_count() >= min_distance for prev in chosen):
            chosen.append(cand)
            if len(chosen) == size:
                return tuple(format(v, f"0{width}b") for v in chosen)
    raise ValueError(f"Cannot expurgate {size} codewords of width {width} at distance >= {min_distance}")

# --- genesis/audit.py ---
ORDER = (
    "parity",
    "remember",
    "rhythm",
    "count-four",
    "fourth",
    "inbox",
    "echo",
    "long-reset",
)
POLICIES = ("observe", "detect", "repair1", "repair2", "repair3")


def check(ok, message):
    if not ok:
        raise ValueError("Certificate rejected: " + message)


def fields(record, names):
    check(
        type(record) is dict and set(record) == set(names.split()),
        "unexpected or missing fields",
    )


def exact_values(node):
    if isinstance(node, dict):
        for value in node.values():
            exact_values(value)
    elif isinstance(node, list):
        for value in node:
            exact_values(value)
    else:
        check(node is None or type(node) in (str, int), "nonexact JSON value")


def rational(text):
    check(
        isinstance(text, str)
        and len(text) <= 80
        and all(part.isdigit() for part in text.split("/")),
        "rational",
    )
    return Fraction(text)


def audit_code(n, policy, record):
    fields(
        record,
        "shield words width radius right held wrong failures witness sunflowers example",
    )
    check(record["shield"] == policy, "policy name")
    words = record["words"]
    r = 1 if policy == "legacy" else POLICIES.index(policy) - 1
    d = 4 if policy == "legacy" else r + 4
    width = record["width"]
    check(type(width) is int and 0 <= width <= 11 and len(words) == n, "code shape")
    check(all(len(w) == width and set(w) <= set("01") for w in words), "alphabet")
    check(record["radius"] == r, "decode radius")
    if n > 1:
        demand = n * (n - 1) // 2 * d
        capacity = n * n // 4
        check(capacity * (width - 1) < demand <= capacity * width, "width lower bound")
    else:
        check(width == 0, "stateless storage")
    labels = [int(w or "0", 2) for w in words]
    check(all((a ^ b).bit_count() >= d for a, b in combinations(labels, 2)), "distance")
    right = held = wrong = 0
    failures = set()
    for i, x in enumerate(labels):
        for y in range(1 << width):
            mask = x ^ y
            if mask.bit_count() > 3:
                continue
            matches = [j for j, a in enumerate(labels) if (a ^ y).bit_count() <= r]
            if matches == [i]:
                right += 1
            elif not matches:
                held += 1
            else:
                wrong += 1
                failures.add(
                    tuple(j + 1 for j in range(width) if mask & (1 << (width - 1 - j)))
                )
    check(policy == "legacy" or wrong == 0, "wrong recovery")
    check(
        (right, held, wrong) == tuple(record[k] for k in ("right", "held", "wrong")),
        "fault counts",
    )
    check(sorted(failures) == [tuple(x) for x in record["failures"]], "failure sets")
    witness = record["witness"]
    if failures:
        fields(witness, "source original mask observed accepted")
        i = witness["source"]
        check(0 <= i < n, "witness index")
        mask = tuple(witness["mask"])
        check(mask in failures and words[i] == witness["original"], "source witness")
        y = labels[i] ^ sum(1 << (width - j) for j in mask)
        target = witness["accepted"]
        check(
            witness["observed"] == format(y, f"0{width}b")
            and 0 <= target < n
            and target != i
            and (y ^ labels[target]).bit_count() <= r,
            "witness destination",
        )
    else:
        check(witness is None, "spurious witness")
    flowers = []
    for triple in combinations(sorted(failures), 3):
        counts = [sum(bit in mask for mask in triple) for bit in range(1, width + 1)]
        if 3 in counts and 2 not in counts:
            flowers.append(
                dict(
                    core=[i + 1 for i, v in enumerate(counts) if v == 3],
                    masks=[list(m) for m in triple],
                )
            )
    check(
        len(flowers) == record["sunflowers"]
        and (flowers[0] if flowers else None) == record["example"],
        "common cores",
    )
    return right + held + wrong


def _audit_anchor_obj(item, a, raw_bytes: bytes, source_name: str):
    fields(item, "anchor source sha256 rows wiring natural candidates")
    fields(item["wiring"], "gates registers output")
    fields(item["natural"], "best mean expectations recovered_words")
    check(
        item["source"] == source_name
        and item["sha256"] == sha256(raw_bytes).hexdigest()
        and item["anchor"] == a.name,
        "fixture identity",
    )
    rows = item["rows"]
    check(rows == json.loads(json.dumps(a.binary())), "canonical machine")
    wiring = item["wiring"]
    wires = wiring["registers"]
    gates = wiring["gates"]
    check(
        len(wires) <= a.bits and (a.gates is None or len(gates) <= a.gates),
        "wiring budget",
    )
    queue = [(a.states[0], (0,) * len(wires))]
    reached = set()
    for state, memory in queue:
        if (state, memory) in reached:
            continue
        reached.add((state, memory))
        for bit in (0, 1):
            values = [bit, *memory, 1]
            for i, j in gates:
                check(
                    0 <= i < len(values) and 0 <= j < len(values), "forward reference"
                )
                values.append(values[i] & (1 - values[j]))
            check(
                all(0 <= i < len(values) for i in [*wires, wiring["output"]]),
                "output reference",
            )
            y, next_state = a.table[state, str(bit)]
            check(str(values[wiring["output"]]) == y, "Anchor output")
            queue.append((next_state, tuple(values[i] for i in wires)))
    return len(reached)


def audit_machine(item, stem):
    a, raw, name = _load_anchor_with_bytes(stem)
    return _audit_anchor_obj(item, a, raw, name)


def audit_times(item):
    rows = item["rows"]
    evidence = item["natural"]
    start = "".join(str(i) for i in range(len(rows)))
    graph = {}
    queue = [(start, "")]
    best = (start, "")
    for states, word in queue:
        if states in graph:
            continue
        if len(states) < len(best[0]):
            best = states, word
        graph[states] = [
            "".join(sorted({str(rows[int(s)][x][1]) for s in states})) for x in range(2)
        ]
        queue.extend((t, word + str(x)) for x, t in enumerate(graph[states]))
    check(
        evidence["best"]
        == dict(rank=len(best[0]), word=best[1], destinations=list(map(int, best[0]))),
        "reset evidence",
    )
    counts = {s: int(len(s) == 1) for s in graph}
    check(len(evidence["recovered_words"]) == 65, "horizon")
    for count in evidence["recovered_words"]:
        check(type(count) is int and count == counts[start], "deadline evidence")
        counts = {s: counts[a] + counts[b] for s, (a, b) in graph.items()}
    if len(best[0]) != 1:
        check(
            evidence["mean"] is None and evidence["expectations"] is None,
            "impossible reset",
        )
        return
    E = {s: rational(t) for s, t in evidence["expectations"].items()}
    check(set(E) == {s for s in graph if len(s) > 1}, "expectation domain")
    for s, v in E.items():
        check(
            v >= 1 and 2 * v == 2 + sum(E.get(t, 0) for t in graph[s]),
            "mean-time equation",
        )
    check(rational(evidence["mean"]) == E.get(start, 0), "mean time")


def _audit_portfolio_core(doc, source_pairs: list[tuple] | None = None):
    fields(doc, "profile codebooks items allocation")
    exact_values(doc)
    fields(doc["codebooks"], "1 2 3 4")
    for book in doc["codebooks"].values():
        fields(book, "legacy detect repair1 repair2 repair3")
    profile = doc["profile"]
    check(profile in ("genesis-immunity-v1", "mantle-organ-immunity-v1"), "profile")
    codes = doc["codebooks"]
    cases = sum(
        audit_code(n, p, codes[str(n)][p])
        for n in range(1, 5)
        for p in ("legacy", *POLICIES[1:])
    )
    allocation = doc["allocation"]
    deadline = allocation["deadline"]
    budget = allocation["budget"]
    check(
        type(deadline) is int
        and 0 <= deadline <= 64
        and type(budget) is int
        and 0 <= budget <= 128,
        "resource limits",
    )
    scale = 1 << deadline
    items = doc["items"]
    if source_pairs is None:
        check(profile == "genesis-immunity-v1" and len(items) == len(ORDER), "suite")
        pairs = sum(audit_machine(item, stem) for item, stem in zip(items, ORDER))
    else:
        check(len(items) == len(source_pairs) and len(items) >= 1, "portfolio suite")
        pairs = 0
        for item, (src_name, src_text) in zip(items, source_pairs):
            pairs += _audit_anchor_obj(item, parse_anchor(src_text), src_text.encode("utf-8"), src_name)

    choices = []
    for item in items:
        audit_times(item)
        natural = item["natural"]["recovered_words"][deadline]
        c_profile = codes[str(len(item["rows"]))]
        costs = [0] + [c_profile[p]["width"] for p in POLICIES[1:]]
        check(
            item["candidates"]
            == [dict(shield=p, width=c) for p, c in zip(POLICIES, costs)],
            "costs",
        )
        choices.append(
            [
                (cost, sum(scale if weight < index else natural for weight in range(4)))
                for index, cost in enumerate(costs)
            ]
        )
    best = (-1, 0)
    winner = None
    for variants in product(*choices):
        used = sum(c for c, _ in variants)
        if used > budget:
            continue
        score = sum(v for _, v in variants)
        if (score, -used) > best:
            best = (score, -used)
            winner = variants
    check(winner is not None, "no feasible portfolio allocation")
    policy = [POLICIES[options.index(pick)] for options, pick in zip(choices, winner)]
    check(
        allocation
        == dict(
            budget=budget,
            deadline=deadline,
            score=best[0],
            used=-best[1],
            maximum=4 * scale * len(items),
            selection=policy,
        ),
        "allocation",
    )
    return dict(
        verdict="verified",
        profile=profile,
        anchor_pairs=pairs,
        code_trials=cases,
        allocations=5 ** len(items),
        scope="binary G+H, 0..3 flips, fair independent inputs",
        authority="NONE",
    )


def verify_document(doc):
    return _audit_portfolio_core(doc, source_pairs=None)


def verify_portfolio(doc, source_pairs: list[tuple[str, str]] | None = None):
    """Independently audit either the baseline 8-Anchor certificate or a dynamic AppAI organ certificate."""
    try:
        clean = json.loads(json.dumps(doc, allow_nan=False))
        return _audit_portfolio_core(clean, source_pairs=source_pairs)
    except (KeyError, TypeError, IndexError, AttributeError, ArithmeticError, ValueError) as exc:
        if str(exc).startswith("Certificate rejected"):
            raise
        raise ValueError("Malformed certificate") from exc


def verify_certificate(doc):
    try:
        res = _audit_portfolio_core(json.loads(json.dumps(doc, allow_nan=False)), source_pairs=None)
        res.pop("profile", None)
        return res
    except (KeyError, TypeError, IndexError, AttributeError, ArithmeticError) as exc:
        raise ValueError("Malformed certificate") from exc

# === END GENESIS FOUNDATION CORE ===


def _render_policy_spec(rule: Anchor) -> dict[str, Any]:
    """Export an Anchor 2.0 single-state policy table into structured rows/domains for codegen."""
    fields = list(rule.inputs.keys())
    domains = [list(dom) for dom in rule.inputs.values()]
    outputs = list(rule.outputs)
    if len(rule.states) == 1:
        st = rule.states[0]
        rows = [[*pt, rule.table[(st, *pt)][0]] for pt in product(*domains)]
    else:
        rows = []
        for st in rule.states:
            for pt in product(*domains):
                rows.append([st, *pt, rule.table[(st, *pt)][0]])
        fields = ["state", *fields]
        domains = [list(rule.states), *domains]
    return {"name": rule.name, "fields": fields, "domains": domains, "outputs": outputs, "rows": rows}


class TheCompiler:
    """Constructive Genesis-powered BioSoftware & Organ compiler (Laws L1-L6)."""

    @staticmethod
    def load_engram(path: Path, expected_digest: str | None = None) -> tuple[dict[str, Any], str]:
        raw = path.read_bytes()
        digest = sha256(raw).hexdigest()
        if expected_digest is not None and digest.lower() != expected_digest.lower():
            raise CompilerError(f"Engram digest mismatch: {digest} != {expected_digest}")
        payload = decode_engram_png(raw) if raw.startswith(b"\x89PNG\r\n\x1a\n") else json.loads(raw.decode("utf-8"))
        if payload.get("body_key_included") or payload.get("nest_dependencies_included"):
            raise CompilerError("Refused Engram carrying private Body Key or NEST dependencies")
        if payload.get("authority", "NONE") != "NONE":
            raise CompilerError("Refused Engram claiming non-NONE authority")
        return payload, digest

    @staticmethod
    def _extract_specs(engram: dict[str, Any]) -> tuple[dict[str, Any], str, str, dict[str, Any] | None]:
        fmt = engram.get("format", "")
        lineage = engram.get("lineage") if isinstance(engram.get("lineage"), dict) else {}
        tissue = engram.get("tissue") if isinstance(engram.get("tissue"), dict) else {}
        lease = engram.get("lease") if isinstance(engram.get("lease"), dict) else None

        exp = engram.get("expires_at")
        if exp is None and lease is not None:
            exp = lease.get("expires_at")
        if exp is not None and time.time() > float(exp):
            raise CompilerError("Engram lease expired before compilation")

        raw_anchor_source = tissue.get("anchor_source") or engram.get("anchor_source")
        raw_bin_source = tissue.get("binary_anchor_source") or engram.get("binary_anchor_source")
        legacy_spec = tissue.get("anchor_spec") or engram.get("anchor_spec")

        if isinstance(raw_anchor_source, str) and raw_anchor_source.strip():
            policy_source = raw_anchor_source
            policy_rule = parse_anchor(policy_source)
        elif isinstance(legacy_spec, dict):
            policy_source = anchor_from_legacy_dict(legacy_spec)
            policy_rule = parse_anchor(policy_source)
        else:
            policy_source = EMBEDDED_ANCHORS["inbox"]
            policy_rule = parse_anchor(policy_source)

        is_binary_anchor = (
            list(policy_rule.inputs.values()) == [("0", "1")]
            and all(y in ("0", "1") for st in policy_rule.states for x in ("0", "1") for y, _ in [policy_rule.table[st, x]])
        )
        if isinstance(raw_bin_source, str) and raw_bin_source.strip():
            binary_source = raw_bin_source
        elif is_binary_anchor:
            binary_source = policy_source
        else:
            binary_source = EMBEDDED_ANCHORS["inbox"]

        capability = str(
            tissue.get("capability")
            or engram.get("capability")
            or policy_rule.name
            or "compiled_organ"
        )

        if fmt in ("mantle-engram-v1", "mantle-diplomat-engram-v1"):
            if fmt == "mantle-diplomat-engram-v1" and exp is None:
                raise CompilerError("Diplomatic Engram missing expiration")
            dip_id = lineage.get("engram_id") or lineage.get("diplomat_id") or engram.get("diplomat_id") or engram.get("projection_id")
            p_hash = lineage.get("primer_sha256") or engram.get("primer_sha256")
            if not p_hash and lineage.get("primer"):
                p_hash = sha256(str(lineage["primer"]).encode("utf-8")).hexdigest()
            provenance = {
                "kind": "diplomat" if (lease or dip_id) else fmt,
                "engram_id": dip_id or lineage.get("source_id", "engram"),
                "diplomat_id": dip_id,
                "parent_birth_id": lineage.get("parent_birth_id") or engram.get("parent_birth_id") or "passive",
                "parent_owner": lineage.get("owner") or engram.get("parent_owner") or "unknown",
                "aligned_with_parent_primer": bool(lineage.get("aligned_with_parent_primer") or lineage.get("primer") or p_hash),
                "primer_sha256": p_hash,
                "mission": (lease or {}).get("mission") or engram.get("mission") or f"Compile BioSoftware {capability}",
                "capability": capability,
            }
            if fmt == "mantle-diplomat-engram-v1" and lease is None:
                lease = {"mission": provenance["mission"], "expires_at": float(exp)}
            return provenance, policy_source, binary_source, lease

        if fmt in ("mantle-compiler-spec-v1", "mantle-passive-engram-v1"):
            provenance = {
                "kind": fmt,
                "engram_id": engram.get("source_id", "passive"),
                "source_id": engram.get("source_id", "passive"),
                "aligned_with_parent_primer": False,
                "primer_sha256": None,
                "mission": engram.get("mission", "Compile BioSoftware from Engram"),
                "capability": capability,
            }
            return provenance, policy_source, binary_source, None

        raise CompilerError(f"Unsupported Engram format for TheCompiler: {fmt!r}")

    @staticmethod
    def _synthesize_binary(binary_source: str, supply_override: str | None = None) -> tuple[Anchor, Any, Any, str]:
        """Constructively synthesize and BFS-verify a binary Anchor using Genesis G / G+H."""
        rule = parse_anchor(binary_source)
        comp = genesis_compile_anchor(rule, G, supply_override)
        if comp.get("status") != "verified" and supply_override is None and not rule.heart:
            # Retry under persistent Heart high supply H=1 (unlocks all 1,163,368 4-state machines)
            comp = genesis_compile_anchor(rule, G, "high")
        if comp.get("status") != "verified":
            raise CompilerError(f"Constructive synthesis failed for Anchor {rule.name}: {comp}")
        circuit = comp["circuit"]
        proof = verify_anchor(rule, circuit)
        if not proof["equivalent"]:
            raise CompilerError(f"Anchor BFS equivalence verification failed: {proof}")
        return rule, circuit, comp, comp["signature"]

    @staticmethod
    def generate_biosoftware(
        *,
        capability: str,
        provenance: dict[str, Any],
        policy_source: str,
        binary_source: str,
        circuit: Circuit,
        circuit_sig: str,
        shield: str,
        immunity_item: dict[str, Any],
    ) -> str:
        """Emit standalone dependency-free Python 3.11+ Continuity-protected BioSoftware Micro Code."""
        policy_rule = parse_anchor(policy_source)
        policy_spec = _render_policy_spec(policy_rule)
        bin_rule = parse_anchor(binary_source)
        rows = bin_rule.binary()
        if shield == "observe":
            book, radius = codebook(len(rows)), 1
        elif shield == "legacy":
            book, radius = codebook(len(rows)), 1
        else:
            book, radius = protection(len(rows), shield)

        wiring = {
            "gates": [list(g) for g in circuit.gates],
            "wires": list(circuit.wires),
            "out": int(circuit.out),
            "heart": bool(circuit.heart),
            "m": len(circuit.wires),
        }
        rows_json = canonical_json([[list(edge) for edge in st] for st in rows])
        policy_json = canonical_json(policy_spec)
        wiring_json = canonical_json(wiring)
        prov_json = canonical_json(provenance)
        book_json = canonical_json(list(book))
        paths = paths_from_reset(rows)
        paths_json = canonical_json({str(k): v for k, v in paths.items()})
        is_sync = immunity_item["natural"]["best"]["rank"] == 1
        sample_word = "1010111011101" if len(rows) == 4 and is_sync else "1000001000"
        sample_signal = "1110" + "1" * (len(sample_word) - 4)
        sample_fault = shield if shield in ("observe",) else ("single" if radius == 1 else "double" if radius == 2 else "triple" if radius >= 3 else "none")
        if shield in ("observe", "detect"):
            sample_fault = "none" if shield == "detect" else ("erase" if is_sync and immunity_item["natural"]["best"]["word"] and len(sample_word) - 4 >= len(immunity_item["natural"]["best"]["word"]) else "none")

        return f'''"""Compiled MantleOS BioSoftware Module (generated by TheCompiler {COMPILER_VERSION}).

Constructively synthesized from Anchor Code 2.0 via Layer 0 Genesis (G / G+H)
and wrapped in a Continuity Controller with Hamming checkpoint protection.
Zero host or NEST dependencies required.
"""
from __future__ import annotations

from collections import deque
from itertools import product
import json
import sys

CAPABILITY = {capability!r}
PROVENANCE = json.loads({prov_json!r})
POLICY_SPEC = json.loads({policy_json!r})
ANCHOR_SOURCE = {policy_source!r}
BINARY_ANCHOR_SOURCE = {binary_source!r}
TRANSITION_TENSOR = {anchor_tensor(policy_rule)!r}
ROWS = [[tuple(edge) for edge in st] for st in json.loads({rows_json!r})]
GATE_SPEC = json.loads({wiring_json!r})
SHIELD = {shield!r}
CODEBOOK = tuple(json.loads({book_json!r}))
RADIUS = {radius!r}
RESET_PATHS = {{int(k): v for k, v in json.loads({paths_json!r}).items()}}
EXPECTED_SIGNATURE = {circuit_sig!r}


def gate_g(a: int, b: int) -> int:
    if a not in (0, 1) or b not in (0, 1):
        raise ValueError(f"Invalid bit inputs: ({{a}}, {{b}})")
    return a * (1 - b)


def evaluate_anchor(*args: str) -> str:
    domains = POLICY_SPEC["domains"]
    outputs = set(POLICY_SPEC["outputs"])
    if len(args) != len(domains):
        raise ValueError("BH->WH argument arity mismatch")
    for val, dom in zip(args, domains):
        if val not in dom:
            raise ValueError(f"BH->WH rejected value {{val!r}} outside domain {{dom}}")
    hits = [
        r[-1]
        for r in POLICY_SPEC["rows"]
        if all(pat in ("*", arg) for pat, arg in zip(r[:-1], args))
    ]
    if len(hits) != 1 or hits[0] not in outputs:
        raise ValueError(f"WH->BH invariant failure: {{hits}}")
    return hits[0]


class CompiledCircuit:
    def __init__(self) -> None:
        self.state = [0] * int(GATE_SPEC["m"])

    def step(self, bit: int, high: int = 1) -> int:
        y, next_state = self.step_with_state(tuple(self.state), bit, high)
        self.state = list(next_state)
        return y

    @staticmethod
    def step_with_state(state: tuple[int, ...], bit: int, high: int = 1) -> tuple[int, tuple[int, ...]]:
        if bit not in (0, 1) or high not in (0, 1):
            raise ValueError(f"Invalid circuit inputs: bit={{bit}}, high={{high}}")
        values = [bit, *state]
        if GATE_SPEC.get("heart"):
            values.append(high)
        for i, j in GATE_SPEC["gates"]:
            values.append(gate_g(values[i], values[j]))
        out_val = values[int(GATE_SPEC["out"])]
        return out_val, tuple(values[idx] for idx in GATE_SPEC["wires"])


def _decode_checkpoint(evidence: str | None) -> tuple[int | None, str]:
    if not CODEBOOK[0]:
        return 0, "stateless"
    if evidence is None:
        return None, "missing"
    for i, word in enumerate(CODEBOOK):
        dist = sum(a != b for a, b in zip(word, evidence))
        if dist <= RADIUS:
            return i, "corrected" if dist else "intact"
    return None, "damaged"


class ProtectedController:
    """Continuity Controller holding on H=0 and recovering via Hamming shield or observations."""

    def __init__(self) -> None:
        self.possible = {{0}}
        self.memory = self._rebuild(0)
        self.saved = None if SHIELD == "observe" else CODEBOOK[0]
        self.pending: list[tuple[int, int]] = []
        self.down = False
        self.settlements: dict[int, tuple[int, int]] = {{}}

    @staticmethod
    def _rebuild(logical: int) -> tuple[int, ...]:
        mem = (0,) * int(GATE_SPEC["m"])
        for tok in RESET_PATHS[logical]:
            _, mem = CompiledCircuit.step_with_state(mem, int(tok), 1)
        return mem

    def _advance(self, tick: int, x: int, now: int) -> None:
        cands = [ROWS[s][x] for s in sorted(self.possible)]
        after = {{t for _, t in cands}}
        vals = {{y for y, _ in cands}}
        if self.memory is not None:
            y, phys = CompiledCircuit.step_with_state(self.memory, x, 1)
            if vals != {{y}} or len(after) != 1:
                raise ValueError("Output disagreement before settlement")
            self.memory = phys
        elif len(after) == 1:
            for prior in self.possible:
                y, _ = CompiledCircuit.step_with_state(self._rebuild(prior), x, 1)
                if y != ROWS[prior][x][0]:
                    raise ValueError("Recovery output conflict")
            self.memory = self._rebuild(next(iter(after)))
        self.possible = after
        self.saved = CODEBOOK[next(iter(after))] if len(after) == 1 and SHIELD != "observe" else None
        if len(vals) == 1 and self.memory is not None:
            self.settlements[tick] = (next(iter(vals)), now)

    def accept(self, tick: int, x: int, high: int, flips: int = 0) -> None:
        if not high:
            if not self.down:
                if self.saved is not None and SHIELD != "observe":
                    self.saved = "".join(str(1 - int(c)) if i < flips else c for i, c in enumerate(self.saved))
                self.possible = set()
                self.memory = None
                self.down = True
            self.pending.append((tick, x))
            return
        if self.down:
            st, _ = _decode_checkpoint(self.saved)
            self.possible = set(range(len(ROWS))) if st is None else {{st}}
            if st is not None:
                self.memory = self._rebuild(st)
            self.down = False
            for earlier, bit in self.pending:
                self._advance(earlier, bit, tick)
            self.pending.clear()
        self._advance(tick, x, tick)


def self_test() -> dict:
    # 1. Policy Anchor exhaustive product + BH->WH invalid input rejection
    checked = 0
    for pt in product(*POLICY_SPEC["domains"]):
        res = evaluate_anchor(*pt)
        assert res in POLICY_SPEC["outputs"]
        checked += 1
    try:
        evaluate_anchor(*(["__invalid__"] * len(POLICY_SPEC["domains"])))
        raise AssertionError("BH->WH failed to reject invalid input")
    except ValueError:
        pass

    # 2. Exhaustive BFS equivalence between ROWS and CompiledCircuit
    q = deque([(0, (0,) * int(GATE_SPEC["m"]))])
    seen = {{(0, (0,) * int(GATE_SPEC["m"]))}}
    while q:
        st, mem = q.popleft()
        for b in (0, 1):
            exp_y, next_st = ROWS[st][b]
            act_y, next_mem = CompiledCircuit.step_with_state(mem, b, 1)
            assert act_y == exp_y, f"Circuit mismatch at st={{st}}, b={{b}}: {{act_y}} != {{exp_y}}"
            if (next_st, next_mem) not in seen:
                seen.add((next_st, next_mem))
                q.append((next_st, next_mem))

    # 3. Continuity ProtectedController outage & Hamming recovery check
    ctrl = ProtectedController()
    word, signal = {sample_word!r}, {sample_signal!r}
    flips = RADIUS if SHIELD != "observe" else 0
    logical = 0
    expected_seq = []
    for tick, (ch, hh) in enumerate(zip(word, signal), 1):
        exp_y, logical = ROWS[logical][int(ch)]
        expected_seq.append(exp_y)
        ctrl.accept(tick, int(ch), int(hh), flips=flips)
    for tick, (val, _at) in ctrl.settlements.items():
        assert val == expected_seq[tick - 1], f"Continuity wrong settlement at tick={{tick}}"

    return {{
        "verified": True,
        "biosoftware": True,
        "transition_tensor": TRANSITION_TENSOR,
        "organ": CAPABILITY,
        "shield": SHIELD,
        "anchor_points_checked": checked,
        "bfs_pairs_checked": len(seen),
        "circuit_signature": EXPECTED_SIGNATURE,
        "settled_ticks": len(ctrl.settlements),
        "primer_sha256": PROVENANCE.get("primer_sha256"),
    }}


if __name__ == "__main__":
    report = self_test()
    print(json.dumps(report, separators=(",", ":"), ensure_ascii=False))
'''

    def compile_engram(
        self,
        *,
        engram_path: Path | None = None,
        anchor_path: Path | None = None,
        capability_override: str | None = None,
        expected_digest: str | None = None,
        shield: str | None = None,
        budget: int = 24,
        deadline: int = 16,
        supply_override: str | None = None,
        auto_minimize: bool = False,
        out_code: Path | None = None,
        out_engram: Path | None = None,
    ) -> dict[str, Any]:
        """Consume an Engram or .anchor, synthesize & verify BioSoftware via Genesis, emit Return Engram."""
        if engram_path is not None:
            engram, in_digest = self.load_engram(engram_path, expected_digest=expected_digest)
            provenance, policy_source, binary_source, in_lease = self._extract_specs(engram)
        elif anchor_path is not None:
            raw_txt = anchor_path.read_text(encoding="utf-8-sig")
            in_digest = sha256(raw_txt.encode("utf-8")).hexdigest()
            if expected_digest is not None and in_digest.lower() != expected_digest.lower():
                raise CompilerError(f"Anchor digest mismatch: {in_digest} != {expected_digest}")
            rule = parse_anchor(raw_txt)
            policy_source = raw_txt
            is_bin = (
                list(rule.inputs.values()) == [("0", "1")]
                and all(y in ("0", "1") for st in rule.states for x in ("0", "1") for y, _ in [rule.table[st, x]])
            )
            binary_source = raw_txt if is_bin else EMBEDDED_ANCHORS["inbox"]
            in_lease = None
            provenance = {
                "kind": "anchor_2_0",
                "engram_id": anchor_path.stem,
                "parent_birth_id": "standalone",
                "aligned_with_parent_primer": False,
                "primer_sha256": None,
                "mission": f"Compile {anchor_path.name}",
                "capability": capability_override or anchor_path.stem,
            }
        else:
            raise CompilerError("Provide either --engram or --anchor")

        capability = capability_override or provenance.get("capability") or "compiled_organ"
        if auto_minimize:
            same_contract = policy_source == binary_source
            binary_source = minimize_anchor(parse_anchor(binary_source))["minimized_source"]
            policy_source = binary_source if same_contract else minimize_anchor(parse_anchor(policy_source))["minimized_source"]
        bin_rule, circuit, comp_info, circuit_sig = self._synthesize_binary(binary_source, supply_override=supply_override)
        policy_rule = parse_anchor(policy_source)

        # Assess Immunity and select guaranteed wrong=0 shield under declared budget/deadline
        imm_item = assess_source(binary_source, source_name=f"{capability}.anchor", horizon=64)
        if shield is not None:
            if shield not in SHIELDS:
                raise CompilerError(f"Unsupported shield {shield!r}; expected one of {SHIELDS}")
            selected_shield = shield
        else:
            alloc = allocate([imm_item], min(budget, 128), min(deadline, 64))
            selected_shield = alloc["selection"][0] if alloc["selection"] else "repair3"

        imm_cert = portfolio_certificate([(f"{capability}.anchor", binary_source)], budget=budget, deadline=deadline)
        imm_audit = verify_portfolio(imm_cert, [(f"{capability}.anchor", binary_source)])

        code = self.generate_biosoftware(
            capability=capability,
            provenance=provenance,
            policy_source=policy_source,
            binary_source=binary_source,
            circuit=circuit,
            circuit_sig=circuit_sig,
            shield=selected_shield,
            immunity_item=imm_item,
        )

        with tempfile.TemporaryDirectory() as td:
            target_code = out_code or (Path(td) / "compiled_biosoftware.py")
            target_code.parent.mkdir(parents=True, exist_ok=True)
            target_code.write_text(code, encoding="utf-8", newline="\n")

            proc = subprocess.run(
                [sys.executable, "-I", str(target_code), "--self-test"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            if proc.returncode != 0:
                raise CompilerError(f"Compiled BioSoftware self-test failed: {proc.stderr}")
            test_report = json.loads(proc.stdout.strip())
            if not test_report.get("verified"):
                raise CompilerError("Compiled BioSoftware self-test did not report verified=True")

        code_sha256 = sha256(code.encode("utf-8")).hexdigest()
        dip_id = provenance.get("diplomat_id") or provenance.get("engram_id")
        parent_bid = provenance.get("parent_birth_id", "passive")
        primer_hash = provenance.get("primer_sha256")
        wiring_dict = {
            "gates": [list(g) for g in circuit.gates],
            "registers": list(circuit.wires),
            "output": int(circuit.out),
            "heart": bool(circuit.heart),
        }
        resp_note = (
            f"Compiled BioSoftware {capability} ({code_sha256[:12]}) sig={circuit_sig} "
            f"shield={selected_shield} cases={len(policy_rule.table)}"
        )
        out_lease = dict(in_lease) if in_lease is not None else None
        if out_lease is not None:
            out_lease["budget_used"] = 64

        return_payload: dict[str, Any] = {
            "format": "mantle-engram-v1",
            "authority": "NONE",
            "body_key_included": False,
            "nest_dependencies_included": False,
            "lineage": {
                "engram_id": dip_id,
                "diplomat_id": dip_id,
                "parent_birth_id": parent_bid,
                "owner": provenance.get("parent_owner", "TheCompiler"),
                "aligned_with_parent_primer": bool(provenance.get("aligned_with_parent_primer")),
                "primer_sha256": primer_hash,
                "receiver": "TheCompiler",
            },
            "tissue": {
                "capability": capability,
                "transition_tensor": anchor_tensor(policy_rule),
                "anchor_source": policy_source,
                "binary_anchor_source": binary_source,
                "wiring": wiring_dict,
                "shield": selected_shield,
                "immunity_item": imm_item,
                "immunity_certificate": imm_cert,
                "compiled_code": code,
                "code_sha256": code_sha256,
                "circuit_signature": circuit_sig,
                "records": [
                    {
                        "source_seq": 1,
                        "kind": "note",
                        "subject": capability,
                        "detail": f"code_sha256={code_sha256[:12]} sig={circuit_sig} shield={selected_shield}",
                        "supersedes": 0,
                        "digest": code_sha256,
                    }
                ],
            },
            "lease": out_lease,
            "observations": [
                {
                    "seq": 1,
                    "kind": "compiled_organ",
                    "payload": resp_note,
                    "effect_state": "observation_only",
                    "tokens_used": 64,
                    "receiver": "TheCompiler",
                    "created_at": time.time(),
                }
            ],
            "source_id": "TheCompiler",
            "capability": capability,
            "diplomat_id": dip_id,
            "parent_birth_id": parent_bid,
            "primer_sha256": primer_hash,
            "receiver_nest": "TheCompiler",
            "status": "compiled_verified",
            "response_note": resp_note,
            "compiled_code_sha256": code_sha256,
            "circuit_signature": circuit_sig,
            "shield": selected_shield,
            "immunity_audit": imm_audit,
            "tokens_used": 64,
            "records": [
                {
                    "source_seq": 1,
                    "kind": "note",
                    "subject": capability,
                    "detail": f"code_sha256={code_sha256[:12]} sig={circuit_sig} shield={selected_shield}",
                    "supersedes": 0,
                    "digest": code_sha256,
                }
            ],
        }
        if out_lease is not None and out_lease.get("expires_at") is not None:
            return_payload["expires_at"] = out_lease["expires_at"]

        return_sha = None
        if out_engram is not None:
            out_engram.parent.mkdir(parents=True, exist_ok=True)
            raw_out = encode_engram_png(return_payload) if out_engram.suffix.lower() == ".png" else canonical_bytes(return_payload)
            out_engram.write_bytes(raw_out)
            return_sha = sha256(raw_out).hexdigest()

        return {
            "compiled": True,
            "transition_tensor": anchor_tensor(policy_rule),
            "compiler_version": COMPILER_VERSION,
            "genesis_core_sha256": GENESIS_CORE_SHA256,
            "input_digest_sha256": in_digest,
            "provenance": provenance,
            "anchor_summary": {"name": policy_rule.name, "cases": len(policy_rule.table), "binary_states": len(bin_rule.states)},
            "synthesis": comp_info["implementation"],
            "circuit_signature": circuit_sig,
            "shield": selected_shield,
            "immunity_audit": imm_audit,
            "code_sha256": code_sha256,
            "out_code": str(out_code) if out_code else None,
            "out_engram": str(out_engram) if out_engram else None,
            "return_sha256": return_sha,
            "self_test": test_report,
        }


def build_cli() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="TheCompiler.py", description="MantleOS Genesis-Powered Engram & Anchor Compiler")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("compile", help="Constructively synthesize & test BioSoftware from an Engram or .anchor")
    c.add_argument("--engram", default=None)
    c.add_argument("--anchor", default=None)
    c.add_argument("--auto-minimize", action="store_true")
    c.add_argument("--capability", default=None)
    c.add_argument("--approve", default=None)
    c.add_argument("--shield", choices=("observe", "detect", "repair1", "repair2", "repair3"), default=None)
    c.add_argument("--budget", type=int, default=24)
    c.add_argument("--deadline", type=int, default=16)
    c.add_argument("--supply", choices=("high", "none"), default=None)
    c.add_argument("--out-code", default=None)
    c.add_argument("--out-engram", default=None)
    e = sub.add_parser("compile-element", help="Compile a pure Anchor 2.1 Element binding")
    e.add_argument("--anchor", required=True, nargs="+")
    e.add_argument("--out-code", required=True)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_cli().parse_args(argv)
    compiler = TheCompiler()
    try:
        if args.command == "compile-element":
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from elements.binding import compile_binding, compile_bundle
            sources = [Path(path).read_text(encoding="utf-8") for path in args.anchor]
            code = compile_binding(sources[0]) if len(sources) == 1 else compile_bundle(sources)
            with Path(args.out_code).open("x", encoding="utf-8", newline="\n") as fh:
                fh.write(code)
            return 0
        if args.command == "compile":
            res = compiler.compile_engram(
                engram_path=Path(args.engram) if args.engram else None,
                anchor_path=Path(args.anchor) if args.anchor else None,
                capability_override=args.capability,
                auto_minimize=args.auto_minimize,
                expected_digest=args.approve,
                shield=args.shield,
                budget=args.budget,
                deadline=args.deadline,
                supply_override=args.supply,
                out_code=Path(args.out_code) if args.out_code else None,
                out_engram=Path(args.out_engram) if args.out_engram else None,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
    except (CompilerError, ValueError, OSError) as exc:
        sys.stderr.write(f"REFUSED: {exc}\n")
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
