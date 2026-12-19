#!/usr/bin/env python3
"""MantleOS Portable Heart Runtime (Framework 3.6 · Unified Organism Stack).

Single-file, Python 3.11+ standard-library runtime. Copy only this file into any
application root (NEST) and invoke with ``python -I Heart.py <command>``:

Core operator & model commands:
  install       Initialize private .mantle/ store, verify Brain & Anchors, map NEST
  brief         Reconstruct local counts, phase, pending work, and gaps (no host import)
  autonomize    End-to-end autonomous AppAI creation (Beats 0..7) on the current NEST
  app [...]     Managed host launch under the 5-step Effect Protocol
  tool          Bounded JSON evidence/contract interface on stdin/stdout (TOOLS.json)
  --agent       Interactive/stdin bounded BODY or MIND exchange (40s deadline)
  propose       Bounded BODY/MIND call via --adapter PATH --approve DIGEST
  record FILE   Append note, duty, correction, or closed closure from JSON file
  recall TERM   Resolve current account (with supersessions), optional cut and page
  review        Inspect open reservations, uncertain effects, duties, and pressures
  history       Inspect canonical hash-chained Ticker history
  export SEQ..  Export approved notes/corrections (JSON or --png Engram carrier)
  admit FILE    Verify --approve DIGEST and admit passive Engram (JSON or PNG)
  foreign SEQ   Inspect an admitted foreign Engram record

Autonomous AppAI & ecosystem lifecycle subcommands:
  discover, inspect-root, connect, detach, challenge, beat, pulse, mind-state,
  sense-notes, qualify, activate, face, project-view, reader-upgrade,
  reader-rollback, rotate-segment, resolve-organ, nest-status, requalify-nest,
  pseudopod-create, pseudopod-embody, pseudopod-step, pseudopod-think,
  pseudopod-sync, pseudopod-revoke, diplomat-create, diplomat-receive,
  diplomat-reconcile, rebirth, net-policy, net-flush, net-ingest, net-wake,
  net-anomaly, energy-status, energy-grant, economy-check.
"""
from __future__ import annotations

import argparse
import ast
import base64
import binascii
from collections import deque
from contextlib import contextmanager
from functools import wraps
import getpass
from hashlib import pbkdf2_hmac, sha256
import hmac
from itertools import product
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import sqlite3
import struct
import subprocess
import sys
import time
import tempfile
import tomllib
from typing import Any, Callable
import uuid
import zlib

if os.name == "nt":
    import msvcrt
else:
    import fcntl

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

HEART_VERSION = "3.6.0-tensor-geometry"
SCHEMA_VERSION = 2

# Pinned Brain blueprint and SHA-256 digest matching §9 Offline Experiment
BRAIN_SPEC = b'{"BODY":"judge","MIND":"create","format":1}'
BRAIN_PIN = "815b813c28bf3854403024affffe67d4eee26479326c422e2c343f3227d78840"

MAX_TOOL_INPUT_BYTES = 8192
MAX_TOOL_OUTPUT_BYTES = 32768
MAX_BROKER_REPLY_BYTES = 4096
HARD_TOKEN_CAP = 1024
BROKER_DEADLINE_SEC = 40.0
PASSIVE_ENGRAM_MAX_RECORDS = 16
NATURAL_CADENCE_SEC = 600

BUILDER_INSTRUCTIONS = (
    "Persona-free BUILD mode. Propose one bounded check of an essential host capability, "
    "preserve native host behavior, name the independent receiver, and state one falsifier. "
    "No authority or effect executes without independent BODY verification."
)

SKIP_DIRS = {
    ".mantle", ".venv", "venv", ".git", "__pycache__", "node_modules",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".uv-cache", "dist", "build",
}


class MantleError(Exception):
    """Base error for MantleOS Heart refusals and invariants."""


class JournalCorruptionError(MantleError):
    """Raised when interior journal tampering or hash mismatch is detected."""


class JournalTruncationError(MantleError):
    """Raised when journal head falls behind the independent checkpoint."""


class CustodyError(MantleError):
    """Raised when Body Key custody fails or is unavailable."""


class StaleWriterError(MantleError):
    """Raised when a stale writer epoch attempts to commit."""


ALLOWED_ORGAN_IMPORTS = frozenset({"__future__", "collections", "itertools", "json", "sys"})
FORBIDDEN_ORGAN_CALLS = frozenset({
    "eval", "exec", "compile", "__import__", "open", "breakpoint",
    "getattr", "setattr", "delattr", "globals", "locals", "vars",
})
FORBIDDEN_ORGAN_ATTRS = frozenset({
    "__subclasses__", "__globals__", "__builtins__", "__code__",
    "__import__", "__loader__", "__spec__",
})


def audit_organ_ast(code: str) -> dict[str, Any]:
    """Static AST axiom-hygiene gate verifying BioSoftware Organ primitives before execution."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        raise MantleError(f"Organ failed AST axiom hygiene: SyntaxError: {exc}") from exc

    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".", 1)[0]
                if top not in ALLOWED_ORGAN_IMPORTS:
                    raise MantleError(f"Organ failed AST axiom hygiene: disallowed import '{alias.name}'")
                imports.add(top)
        elif isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".", 1)[0]
            if not mod or mod not in ALLOWED_ORGAN_IMPORTS:
                raise MantleError(f"Organ failed AST axiom hygiene: disallowed import '{node.module}'")
            imports.add(mod)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_ORGAN_CALLS:
                raise MantleError(f"Organ failed AST axiom hygiene: forbidden builtin '{node.func.id}'")
        elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ORGAN_ATTRS:
            raise MantleError(f"Organ failed AST axiom hygiene: forbidden attribute '{node.attr}'")

    return {
        "axioms_verified": True,
        "imports": sorted(imports),
        "forbidden_calls": [],
        "authority": "NONE",
    }


def canonical_json(obj: Any) -> str:
    """Serialize obj into deterministic canonical UTF-8 JSON."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def canonical_bytes(obj: Any) -> bytes:
    """UTF-8 encode canonical_json(obj)."""
    return canonical_json(obj).encode("utf-8")


def file_sha256(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def safe_write_private(path: Path, data: bytes) -> None:
    """Write bytes atomically where possible and restrict POSIX permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp-{os.getpid()}")
    tmp.write_bytes(data)
    if os.name != "nt":
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
    os.replace(tmp, path)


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


def _runtime_anchor(stem: str) -> Anchor:
    return parse_anchor(EMBEDDED_ANCHORS[stem])


# ---------------------------------------------------------------------------
# Anchor Code 2.0 & Brain Reconstruction
# ---------------------------------------------------------------------------

def anchor_fit(finding: str, needed: bool | str) -> str:
    """Evaluate Anchor A (fit.anchor) via Genesis Anchor Code 2.0."""
    needed_str = "yes" if needed is True or needed == "yes" else "no" if needed is False or needed == "no" else str(needed)
    try:
        out, _ = _runtime_anchor("fit").evaluate(finding, needed_str)
        return out
    except (ValueError, KeyError) as exc:
        raise MantleError(f"Invalid fit inputs: finding={finding!r}, needed={needed!r}: {exc}") from exc


def anchor_route(gate: str, work: str, one: bool | str, two: bool | str) -> str:
    """Evaluate Anchor B (route.anchor) via Genesis Anchor Code 2.0."""
    one_s = "ready" if one is True or one == "ready" else "down" if one is False or one == "down" else str(one)
    two_s = "ready" if two is True or two == "ready" else "down" if two is False or two == "down" else str(two)
    try:
        out, _ = _runtime_anchor("route").evaluate(gate, work, one_s, two_s)
        return out
    except (ValueError, KeyError) as exc:
        raise MantleError(f"Invalid route inputs ({gate!r}, {work!r}, {one_s!r}, {two_s!r}): {exc}") from exc


def verify_embedded_contracts() -> dict[str, Any]:
    """Verify embedded Anchor Code 2.0 contracts (fit, route, freshness, startle-reflex) & mutations."""
    fit_a = _runtime_anchor("fit")
    route_a = _runtime_anchor("route")
    fresh_a = _runtime_anchor("freshness")
    startle_a = _runtime_anchor("startle-reflex")

    for _, f, n in fit_a.table:
        anchor_fit(f, n)
    for _, g, w, o, t in route_a.table:
        anchor_route(g, w, o, t)
    for pt, (out, _nxt) in fresh_a.table.items():
        if out not in fresh_a.outputs:
            raise MantleError("Invalid freshness Anchor output")
    for pt, (out, _nxt) in startle_a.table.items():
        if out not in startle_a.outputs:
            raise MantleError("Invalid startle-reflex Anchor output")

    # Verify mutation detection (incomplete table & broken always-invariant must fail)
    broken_route = "\n".join(
        ln for ln in EMBEDDED_ANCHORS["route"].splitlines() if not ln.startswith("on * deny")
    )
    try:
        parse_anchor(broken_route)
    except ValueError:
        pass
    else:
        raise MantleError("Contract mutation verifier failed to reject incomplete route.anchor")

    broken_inv = EMBEDDED_ANCHORS["startle-reflex"].replace("on * yes yes * * -> IGNORE idle", "on * yes yes * * -> WAKE_MIND idle")
    try:
        parse_anchor(broken_inv)
    except ValueError:
        pass
    else:
        raise MantleError("Contract mutation verifier failed to reject broken startle always-invariant")

    return {
        "fit_cases": len(fit_a.table),
        "route_cases": len(route_a.table),
        "freshness_cases": len(fresh_a.table),
        "startle_cases": len(startle_a.table),
        "verified": True,
    }


def reconstruct_brain(blob: bytes = BRAIN_SPEC, expected_pin: str = BRAIN_PIN) -> dict[str, str]:
    """Verify Brain blueprint SHA-256 digest and reconstruct BODY/MIND routes."""
    digest = sha256(blob).hexdigest()
    if digest != expected_pin:
        raise MantleError(f"Brain tissue integrity check failed: {digest} != {expected_pin}")
    spec = json.loads(blob.decode("utf-8"))
    if not isinstance(spec, dict) or "BODY" not in spec or "MIND" not in spec:
        raise MantleError("Malformed Brain blueprint")
    return {
        "BODY": anchor_route("allow", spec["BODY"], "ready", "ready"),
        "MIND": anchor_route("allow", spec["MIND"], "ready", "ready"),
        "digest": digest,
    }


def compare_observation(
    expected: Any,
    result: Any,
    face: Any,
    action: Any,
    receipt: Any,
) -> dict[str, Any]:
    """Compare expected, internal return, and independent receiver via freshness.anchor."""
    if expected is None and result is None:
        return {"judgment": "unknown", "reason": "no_expected_or_result"}
    i_s = "yes" if result is not None else "no"
    f_s = "yes" if (face is not None and receipt is not None) else "no"
    e_s = "yes" if (action is None or receipt == action) else "no"
    fi_s = "yes" if (result is None or face == result) else "no"
    ex_s = "yes" if (expected is None or (result == expected and face == expected)) else "no"
    judgment, _ = _runtime_anchor("freshness").evaluate(i_s, f_s, e_s, fi_s, ex_s)
    if judgment == "no_nerve":
        return {"judgment": "no_nerve", "face": face, "receipt": receipt}
    if judgment == "unknown":
        return {"judgment": "unknown", "reason": "missing_receiver_observation", "internal": result}
    return {
        "judgment": judgment,
        "expected": expected,
        "internal": result,
        "face": face,
        "action": action,
        "receipt": receipt,
    }


# ---------------------------------------------------------------------------
# Cross-Platform Writer Lock & Protected Body Key Custody
# ---------------------------------------------------------------------------

class WriterLock:
    """Single-writer OS file lock for .mantle/heart.lock."""

    def __init__(self, lock_path: Path) -> None:
        self.lock_path = lock_path
        self._fh: Any = None

    def acquire(self) -> None:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fh = self.lock_path.open("a+b")
        try:
            fh.seek(0)
            if fh.read(1) == b"":
                fh.write(b" ")
                fh.flush()
            fh.seek(0)
            if os.name == "nt":
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            self._fh = fh
        except OSError as exc:
            fh.close()
            raise MantleError(f"Heart writer lock contention at {self.lock_path}: {exc}") from exc

    def release(self) -> None:
        if self._fh is None:
            return
        try:
            self._fh.seek(0)
            if os.name == "nt":
                msvcrt.locking(self._fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(self._fh.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            self._fh.close()
            self._fh = None


@contextmanager
def writer_guard(lock_path: Path):
    """Acquire and release WriterLock safely."""
    lock = WriterLock(lock_path)
    lock.acquire()
    try:
        yield lock
    finally:
        lock.release()


class CustodyService:
    """Protected local BODY key custody using PBKDF2-HMAC-SHA256 + Encrypt-then-MAC."""

    PBKDF2_ITERS = 200_000

    def __init__(self, mantle_dir: Path) -> None:
        self.custody_dir = mantle_dir / "custody"
        self.envelope_path = self.custody_dir / "body_key.json"
        self.local_secret_path = self.custody_dir / "local.secret"
        self.birth_intent_path = self.custody_dir / "birth_intent.json"

    @staticmethod
    def _xor_keystream(key: bytes, nonce: bytes, length: int) -> bytes:
        out = bytearray()
        counter = 0
        while len(out) < length:
            block = hmac.new(key, nonce + struct.pack(">Q", counter), sha256).digest()
            out.extend(block)
            counter += 1
        return bytes(out[:length])

    @classmethod
    def _encrypt_aead(cls, key: bytes, plaintext: bytes, aad: bytes = b"") -> dict[str, str]:
        nonce = os.urandom(16)
        enc_key = hmac.new(key, b"enc" + nonce, sha256).digest()
        mac_key = hmac.new(key, b"mac" + nonce, sha256).digest()
        stream = cls._xor_keystream(enc_key, nonce, len(plaintext))
        ct = bytes(a ^ b for a, b in zip(plaintext, stream))
        tag = hmac.new(mac_key, nonce + aad + ct, sha256).digest()
        return {
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "ct": base64.b64encode(ct).decode("ascii"),
            "tag": base64.b64encode(tag).decode("ascii"),
        }

    @classmethod
    def _decrypt_aead(cls, key: bytes, box: dict[str, str], aad: bytes = b"") -> bytes:
        try:
            nonce = base64.b64decode(box["nonce"])
            ct = base64.b64decode(box["ct"])
            tag = base64.b64decode(box["tag"])
        except (KeyError, ValueError, binascii.Error) as exc:
            raise CustodyError("Malformed encrypted envelope") from exc
        enc_key = hmac.new(key, b"enc" + nonce, sha256).digest()
        mac_key = hmac.new(key, b"mac" + nonce, sha256).digest()
        expected_tag = hmac.new(mac_key, nonce + aad + ct, sha256).digest()
        if not hmac.compare_digest(tag, expected_tag):
            raise CustodyError("Body Key authentication failed (wrong secret or tampered payload)")
        stream = cls._xor_keystream(enc_key, nonce, len(ct))
        return bytes(a ^ b for a, b in zip(ct, stream))

    def _derive_kek(self, secret: str, salt: bytes) -> bytes:
        return pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, self.PBKDF2_ITERS, dklen=32)

    def _resolve_secret(self, passphrase: str | None = None, local_custody: bool = False) -> tuple[str, str]:
        if passphrase is not None and passphrase != "":
            return passphrase, "passphrase"
        if local_custody:
            self.custody_dir.mkdir(parents=True, exist_ok=True)
            if self.local_secret_path.is_file():
                return self.local_secret_path.read_text(encoding="utf-8").strip(), "local_custody"
            secret = base64.urlsafe_b64encode(os.urandom(32)).decode("ascii")
            safe_write_private(self.local_secret_path, secret.encode("utf-8"))
            return secret, "local_custody"
        if self.local_secret_path.is_file():
            return self.local_secret_path.read_text(encoding="utf-8").strip(), "local_custody"
        raise CustodyError("Interactive passphrase or authorized local custody required for Body Key")

    def create_or_reconcile_key(
        self,
        birth_id: str,
        *,
        passphrase: str | None = None,
        local_custody: bool = False,
        simulate_interrupt: bool = False,
    ) -> dict[str, Any]:
        """Create a unique Body Key under birth_id, or reconcile an interrupted creation."""
        self.custody_dir.mkdir(parents=True, exist_ok=True)
        secret, mode = self._resolve_secret(passphrase=passphrase, local_custody=local_custody)

        if self.envelope_path.is_file():
            env = json.loads(self.envelope_path.read_text(encoding="utf-8"))
            if env.get("birth_id") != birth_id:
                raise CustodyError(
                    f"Existing Body Key belongs to birth_id={env.get('birth_id')}, cannot mint second key for {birth_id}"
                )
            # Reconcile existing key by verifying unwrap
            self.load_body_key(passphrase=secret)
            return {
                "handle_id": env["handle_id"],
                "birth_id": birth_id,
                "mode": env["mode"],
                "reconciled": True,
            }

        body_key = os.urandom(32)
        salt = os.urandom(16)
        kek = self._derive_kek(secret, salt)
        handle_id = f"bodykey://{birth_id}/{uuid.uuid4().hex[:12]}"
        box = self._encrypt_aead(kek, body_key, aad=birth_id.encode("utf-8"))
        envelope = {
            "version": 1,
            "birth_id": birth_id,
            "handle_id": handle_id,
            "mode": mode,
            "salt": base64.b64encode(salt).decode("ascii"),
            "iterations": self.PBKDF2_ITERS,
            "box": box,
            "created_at": time.time(),
        }
        safe_write_private(self.envelope_path, canonical_bytes(envelope))
        if simulate_interrupt:
            raise CustodyError("Simulated interruption after Body Key creation prior to birth commit")
        return {
            "handle_id": handle_id,
            "birth_id": birth_id,
            "mode": mode,
            "reconciled": False,
        }

    def load_body_key(self, passphrase: str | None = None) -> bytes:
        if not self.envelope_path.is_file():
            raise CustodyError("Body Key unavailable (missing custody envelope)")
        env = json.loads(self.envelope_path.read_text(encoding="utf-8"))
        mode = env.get("mode", "passphrase")
        if passphrase is not None and passphrase != "":
            secret = passphrase
        elif mode == "local_custody" and self.local_secret_path.is_file():
            secret = self.local_secret_path.read_text(encoding="utf-8").strip()
        else:
            raise CustodyError("Body Key locked: passphrase required or custody secret missing")
        salt = base64.b64decode(env["salt"])
        kek = pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, int(env["iterations"]), dklen=32)
        return self._decrypt_aead(kek, env["box"], aad=str(env["birth_id"]).encode("utf-8"))

    def seal_secret(self, plaintext: str, passphrase: str | None = None) -> str:
        key = self.load_body_key(passphrase=passphrase)
        box = self._encrypt_aead(key, plaintext.encode("utf-8"), aad=b"mantle-secret")
        return canonical_json(box)

    def unseal_secret(self, sealed_json: str, passphrase: str | None = None) -> str:
        key = self.load_body_key(passphrase=passphrase)
        box = json.loads(sealed_json)
        return self._decrypt_aead(key, box, aad=b"mantle-secret").decode("utf-8")


# ---------------------------------------------------------------------------
# PNG Engram Container Utilities (Valid 1x1 RGBA PNG + iTXt MantleOSEngram)
# ---------------------------------------------------------------------------

def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def encode_engram_png(payload: dict[str, Any]) -> bytes:
    """Wrap an Engram JSON payload into a valid PNG image inside an iTXt chunk."""
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = _png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
    # 1x1 teal pixel
    idat_raw = zlib.compress(b"\x00\x20\xa0\x90\xff")
    idat = _png_chunk(b"IDAT", idat_raw)
    json_bytes = canonical_bytes(payload)
    itxt_data = b"MantleOSEngram\x00\x00\x00\x00\x00" + json_bytes
    itxt = _png_chunk(b"iTXt", itxt_data)
    iend = _png_chunk(b"IEND", b"")
    return sig + ihdr + idat + itxt + iend


def decode_engram_png(png_bytes: bytes) -> dict[str, Any]:
    """Extract and parse the MantleOSEngram iTXt chunk from a valid PNG."""
    if not png_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raise MantleError("Invalid PNG signature")
    pos = 8
    while pos + 8 <= len(png_bytes):
        length = struct.unpack(">I", png_bytes[pos:pos + 4])[0]
        ctype = png_bytes[pos + 4:pos + 8]
        data = png_bytes[pos + 8:pos + 8 + length]
        crc_expected = struct.unpack(">I", png_bytes[pos + 8 + length:pos + 12 + length])[0]
        crc_actual = zlib.crc32(ctype + data) & 0xFFFFFFFF
        if crc_actual != crc_expected:
            raise MantleError(f"Corrupted PNG chunk CRC for {ctype!r}")
        if ctype == b"iTXt" and data.startswith(b"MantleOSEngram\x00"):
            parts = data.split(b"\x00", 5)
            if len(parts) == 6:
                return json.loads(parts[5].decode("utf-8"))
        pos += 12 + length
    raise MantleError("No MantleOSEngram chunk found in PNG")


# ---------------------------------------------------------------------------
# Unified Engram Envelope (mantle-engram-v1)
# ---------------------------------------------------------------------------


def build_engram_container(
    *,
    lineage: dict[str, Any],
    tissue: dict[str, Any],
    lease: dict[str, Any] | None = None,
    observations: list[dict[str, Any]] | None = None,
    compat_extras: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construct unified mantle-engram-v1 envelope (orthogonal lineage/tissue/lease/observations)."""
    env: dict[str, Any] = {
        "format": "mantle-engram-v1",
        "authority": "NONE",
        "body_key_included": False,
        "nest_dependencies_included": False,
        "lineage": lineage,
        "tissue": tissue,
        "lease": lease,
        "observations": observations or [],
    }
    if lease is not None and lease.get("expires_at") is not None:
        env["expires_at"] = lease["expires_at"]
    if compat_extras:
        for k, v in compat_extras.items():
            if k not in ("format", "authority", "body_key_included", "nest_dependencies_included"):
                env[k] = v
    return env


def parse_engram_container(
    raw_bytes: bytes,
    *,
    expected_digest: str | None = None,
    require_unexpired: bool = False,
) -> tuple[dict[str, Any], str]:
    """Decode JSON or PNG iTXt Engram, enforce custody & safety laws, and normalize slots."""
    actual = sha256(raw_bytes).hexdigest()
    if expected_digest is not None and actual.lower() != expected_digest.lower():
        raise MantleError(f"Engram digest mismatch: {actual} != {expected_digest}")
    if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raw_obj = decode_engram_png(raw_bytes)
    else:
        raw_obj = json.loads(raw_bytes.decode("utf-8"))

    if not isinstance(raw_obj, dict):
        raise MantleError("Engram payload must be a JSON object")
    if raw_obj.get("body_key_included") or raw_obj.get("nest_dependencies_included"):
        raise MantleError("Refused Engram claiming private Body Key or NEST dependencies")
    if raw_obj.get("authority", "NONE") != "NONE":
        raise MantleError("Refused Engram claiming non-NONE authority")

    fmt = str(raw_obj.get("format", ""))
    supported = {
        "mantle-engram-v1",
        "mantle-passive-engram-v1",
        "mantle-pseudopod-v1",
        "mantle-diplomat-engram-v1",
        "mantle-diplomat-return-v1",
    }
    if fmt not in supported:
        raise MantleError(f"Unsupported Engram format: {fmt!r}")

    lease = raw_obj.get("lease") if isinstance(raw_obj.get("lease"), dict) else None
    exp = raw_obj.get("expires_at")
    if exp is None and lease is not None:
        exp = lease.get("expires_at")
    if require_unexpired:
        if exp is None:
            raise MantleError("Engram missing lease expiration")
        if time.time() > float(exp):
            raise MantleError("Engram lease expired")

    # Normalize slots across mantle-engram-v1 and legacy v1 formats
    if fmt == "mantle-engram-v1":
        norm = dict(raw_obj)
    else:
        lineage = {
            "engram_id": raw_obj.get("projection_id") or raw_obj.get("diplomat_id") or raw_obj.get("source_id"),
            "parent_birth_id": raw_obj.get("source_identity") or raw_obj.get("parent_birth_id"),
            "owner": raw_obj.get("owner") or raw_obj.get("parent_owner") or raw_obj.get("source_id"),
            "primer": raw_obj.get("primer"),
            "primer_sha256": raw_obj.get("primer_sha256"),
            "aligned_with_parent_primer": bool(raw_obj.get("aligned_with_parent_primer") or raw_obj.get("primer") or raw_obj.get("primer_sha256")),
            "source_cut": raw_obj.get("source_cut"),
        }
        tissue = {
            "records": raw_obj.get("records") or raw_obj.get("selected_records") or [],
            "capability": raw_obj.get("capability"),
            "anchor_spec": raw_obj.get("anchor_spec"),
            "gate_spec": raw_obj.get("gate_spec"),
            "compiled_code": raw_obj.get("compiled_code"),
            "code_sha256": raw_obj.get("compiled_code_sha256"),
            "circuit_signature": raw_obj.get("circuit_signature"),
        }
        norm_lease = None
        if exp is not None or "task" in raw_obj or "mission" in raw_obj:
            norm_lease = {
                "mission": raw_obj.get("mission") or raw_obj.get("task") or "",
                "target": raw_obj.get("target_hint") or "",
                "expires_at": exp,
                "budget_allocated": raw_obj.get("budget_allocated", 0),
                "budget_used": raw_obj.get("tokens_used", 0),
            }
        norm = dict(raw_obj)
        norm["lineage"] = lineage
        norm["tissue"] = tissue
        norm["lease"] = norm_lease
        norm["observations"] = raw_obj.get("observations") or []

    return norm, actual


# ---------------------------------------------------------------------------
# Authoritative Ticker Journal & Continuous VCW
# ---------------------------------------------------------------------------

class TickerDB:
    """Append-only hash-chained SQLite Ticker with checkpoint & segment support."""

    GENESIS_HASH = "0" * 64

    def __init__(self, mantle_dir: Path) -> None:
        self.mantle_dir = mantle_dir
        self.db_path = mantle_dir / "ticker.db"
        self.checkpoint_path = mantle_dir / "checkpoint.json"
        self.quarantine_path = mantle_dir / "quarantine_tail.json"
        self.segments_dir = mantle_dir / "segments"

    @contextmanager
    def _conn(self):
        self.mantle_dir.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self._conn() as conn:
            with conn:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS meta (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS events (
                        seq INTEGER PRIMARY KEY AUTOINCREMENT,
                        stream TEXT NOT NULL,
                        prev_hash TEXT NOT NULL,
                        record_hash TEXT NOT NULL,
                        parent_ids TEXT NOT NULL,
                        event_id TEXT NOT NULL UNIQUE,
                        writer_epoch INTEGER NOT NULL,
                        event_time REAL NOT NULL,
                        capture_time REAL NOT NULL,
                        revision TEXT NOT NULL,
                        kind TEXT NOT NULL,
                        subject TEXT NOT NULL,
                        permission_class TEXT NOT NULL,
                        payload_ref TEXT NOT NULL,
                        detail TEXT NOT NULL,
                        status TEXT NOT NULL,
                        supersedes INTEGER NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS effects (
                        intent_id TEXT PRIMARY KEY,
                        event_seq INTEGER NOT NULL,
                        target TEXT NOT NULL,
                        revision TEXT NOT NULL,
                        grant_ref TEXT NOT NULL,
                        expected_consequence TEXT NOT NULL,
                        reservation INTEGER NOT NULL,
                        attempt_id TEXT NOT NULL,
                        actual_cost INTEGER NOT NULL,
                        state TEXT NOT NULL,
                        receipt_json TEXT NOT NULL,
                        updated_at REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS claims (
                        claim_id TEXT PRIMARY KEY,
                        kind TEXT NOT NULL,
                        scope TEXT NOT NULL,
                        assumptions TEXT NOT NULL,
                        relationship TEXT NOT NULL,
                        evidence_ids TEXT NOT NULL,
                        counterexample TEXT NOT NULL,
                        revision TEXT NOT NULL,
                        verification_result TEXT NOT NULL,
                        dependencies TEXT NOT NULL,
                        status TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS identity (
                        singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                        birth_id TEXT NOT NULL,
                        owner TEXT NOT NULL,
                        persona TEXT NOT NULL,
                        primer TEXT NOT NULL,
                        handle_id TEXT NOT NULL,
                        lineage_parent TEXT NOT NULL,
                        activated_at REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS obligations (
                        id TEXT PRIMARY KEY,
                        scope TEXT NOT NULL,
                        conditions TEXT NOT NULL,
                        expected TEXT NOT NULL,
                        allowed_effects TEXT NOT NULL,
                        prerequisites TEXT NOT NULL,
                        preserve_props TEXT NOT NULL,
                        check_ref TEXT NOT NULL,
                        evidence_ref TEXT NOT NULL,
                        status TEXT NOT NULL,
                        priority INTEGER NOT NULL,
                        created_at REAL NOT NULL,
                        updated_at REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS pressures (
                        id TEXT PRIMARY KEY,
                        kind TEXT NOT NULL,
                        source TEXT NOT NULL,
                        severity INTEGER NOT NULL,
                        pressure INTEGER NOT NULL,
                        last_observed REAL NOT NULL,
                        event_ids TEXT NOT NULL,
                        relief_condition TEXT NOT NULL,
                        handled_at_pressure INTEGER NOT NULL,
                        status TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS predictions (
                        id TEXT PRIMARY KEY,
                        signal TEXT NOT NULL,
                        predicted_value TEXT NOT NULL,
                        assumptions TEXT NOT NULL,
                        evidence_refs TEXT NOT NULL,
                        due_at REAL NOT NULL,
                        created_at REAL NOT NULL,
                        actual_value TEXT NOT NULL,
                        intervention_note TEXT NOT NULL,
                        status TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS energy_ledger (
                        key TEXT PRIMARY KEY,
                        role TEXT NOT NULL,
                        model TEXT NOT NULL,
                        reserved INTEGER NOT NULL,
                        settled INTEGER NOT NULL,
                        input_tokens INTEGER NOT NULL,
                        output_tokens INTEGER NOT NULL,
                        status TEXT NOT NULL,
                        recovery INTEGER NOT NULL,
                        updated_at REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS foreign_events (
                        local_seq INTEGER PRIMARY KEY AUTOINCREMENT,
                        source_id TEXT NOT NULL,
                        source_seq INTEGER NOT NULL,
                        kind TEXT NOT NULL,
                        subject TEXT NOT NULL,
                        detail TEXT NOT NULL,
                        supersedes_source INTEGER NOT NULL,
                        payload_digest TEXT NOT NULL,
                        batch_digest TEXT NOT NULL,
                        admitted_at REAL NOT NULL,
                        status TEXT NOT NULL,
                        UNIQUE(source_id, source_seq)
                    );
                    CREATE TABLE IF NOT EXISTS projections (
                        projection_id TEXT PRIMARY KEY,
                        source_identity TEXT NOT NULL,
                        source_cut INTEGER NOT NULL,
                        task TEXT NOT NULL,
                        scope TEXT NOT NULL,
                        primer TEXT NOT NULL,
                        grant_active INTEGER NOT NULL,
                        expires_at REAL NOT NULL,
                        budget_allocated INTEGER NOT NULL,
                        budget_used INTEGER NOT NULL,
                        status TEXT NOT NULL,
                        created_at REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS projection_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        projection_id TEXT NOT NULL,
                        proj_seq INTEGER NOT NULL,
                        kind TEXT NOT NULL,
                        payload TEXT NOT NULL,
                        effect_state TEXT NOT NULL,
                        ack_state TEXT NOT NULL,
                        created_at REAL NOT NULL,
                        UNIQUE(projection_id, proj_seq)
                    );
                    CREATE TABLE IF NOT EXISTS net_inbox (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        source_organism TEXT NOT NULL,
                        call_seq INTEGER NOT NULL,
                        role TEXT NOT NULL,
                        packet_json TEXT NOT NULL,
                        packet_digest TEXT NOT NULL,
                        coverage TEXT NOT NULL,
                        event_time REAL NOT NULL,
                        arrival_time REAL NOT NULL,
                        status TEXT NOT NULL,
                        UNIQUE(source_organism, call_seq)
                    );
                    CREATE TABLE IF NOT EXISTS net_outbox (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        call_seq INTEGER NOT NULL,
                        role TEXT NOT NULL,
                        packet_json TEXT NOT NULL,
                        packet_digest TEXT NOT NULL,
                        grant_at_enqueue INTEGER NOT NULL,
                        status TEXT NOT NULL,
                        created_at REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS organs (
                        organ_id TEXT PRIMARY KEY,
                        capability TEXT NOT NULL UNIQUE,
                        status TEXT NOT NULL,
                        resolution_tier TEXT NOT NULL,
                        provider_ref TEXT NOT NULL,
                        anchor_json TEXT NOT NULL,
                        micro_path TEXT NOT NULL,
                        revision TEXT NOT NULL,
                        verified_at REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS vault_secrets (
                        key_name TEXT PRIMARY KEY,
                        sealed_box TEXT NOT NULL,
                        source_ref TEXT NOT NULL,
                        updated_at REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS nest_notes (
                        rel_path TEXT PRIMARY KEY,
                        last_seen_sha256 TEXT NOT NULL,
                        last_authored_sha256 TEXT NOT NULL,
                        pending_duty_seq INTEGER NOT NULL,
                        last_beat_seq INTEGER NOT NULL,
                        updated_at REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS organ_checkpoints (
                        capability TEXT PRIMARY KEY,
                        anchor_source TEXT NOT NULL,
                        wiring_json TEXT NOT NULL,
                        shield TEXT NOT NULL,
                        checkpoint_bits INTEGER NOT NULL,
                        encoded_state TEXT NOT NULL,
                        pending_json TEXT NOT NULL,
                        last_tick INTEGER NOT NULL,
                        updated_at REAL NOT NULL
                    );
                    """
                )
                defaults = {
                    "writer_epoch": "1",
                    "grant_total": "10000",
                    "recovery_floor": "500",
                    "reader_version": "v1-indexed",
                    "natural_origin": str(int(time.time())),
                    "last_natural_beat": "0",
                    "net_allow_body": "0",
                    "net_allow_mind": "0",
                    "net_queue_cap": "64",
                    "net_revoked": "0",
                    "mind_online": "1",
                    "immunity_budget_bits": "24",
                    "immunity_deadline": "16",
                    "last_wake_cut": "0",
                    "bound_nest_path": "",
                    "nest_dep_fingerprint": "",
                }
                for k, v in defaults.items():
                    conn.execute("INSERT OR IGNORE INTO meta(key, value) VALUES (?, ?)", (k, v))
            self._rebuild_indexes_conn(conn)

    @staticmethod
    def _rebuild_indexes_conn(conn: sqlite3.Connection) -> None:
        with conn:
            conn.executescript(
                """
                DROP INDEX IF EXISTS idx_events_kind_seq;
                DROP INDEX IF EXISTS idx_events_subject_seq;
                CREATE INDEX idx_events_kind_seq ON events(kind, seq);
                CREATE INDEX idx_events_subject_seq ON events(subject, kind, seq);
                """
            )

    def rebuild_indexes(self) -> None:
        with self._conn() as conn:
            self._rebuild_indexes_conn(conn)

    def get_meta(self, key: str, default: str = "") -> str:
        with self._conn() as conn:
            row = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
            return str(row["value"]) if row else default

    def set_meta(self, key: str, value: str) -> None:
        with self._conn() as conn:
            with conn:
                conn.execute(
                    "INSERT INTO meta(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (key, str(value)),
                )

    def bump_epoch(self) -> int:
        epoch = int(self.get_meta("writer_epoch", "0")) + 1
        self.set_meta("writer_epoch", str(epoch))
        return epoch

    def head(self) -> tuple[int, str]:
        with self._conn() as conn:
            row = conn.execute("SELECT seq, record_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
            if not row:
                return 0, self.GENESIS_HASH
            return int(row["seq"]), str(row["record_hash"])

    @staticmethod
    def _compute_record_hash(fields: dict[str, Any]) -> str:
        return sha256(canonical_bytes(fields)).hexdigest()

    def append_event(
        self,
        *,
        stream: str = "body",
        kind: str,
        subject: str,
        detail: str,
        revision: str = "dev",
        permission_class: str = "public",
        payload_ref: str = "",
        parent_ids: list[int] | None = None,
        status: str = "committed",
        supersedes: int = 0,
        event_id: str | None = None,
        expected_epoch: int | None = None,
        event_time: float | None = None,
    ) -> dict[str, Any]:
        """Append one hash-chained event, enforcing writer epoch fencing."""
        eid = event_id or f"ev-{uuid.uuid4().hex[:16]}"
        now = time.time()
        etime = float(event_time if event_time is not None else now)
        parents_json = canonical_json(parent_ids or [])

        with self._conn() as conn:
            current_epoch = int(
                conn.execute("SELECT value FROM meta WHERE key='writer_epoch'").fetchone()["value"]
            )
            if expected_epoch is not None and expected_epoch != current_epoch:
                raise StaleWriterError(
                    f"Stale writer epoch {expected_epoch} refused (current={current_epoch})"
                )
            existing = conn.execute("SELECT seq, record_hash FROM events WHERE event_id=?", (eid,)).fetchone()
            if existing:
                return {"seq": int(existing["seq"]), "record_hash": str(existing["record_hash"]), "dedup": True}

            prev_row = conn.execute("SELECT seq, record_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
            prev_seq = int(prev_row["seq"]) if prev_row else 0
            prev_hash = str(prev_row["record_hash"]) if prev_row else self.GENESIS_HASH
            next_seq = prev_seq + 1

            hash_body = {
                "seq": next_seq,
                "stream": stream,
                "prev_hash": prev_hash,
                "parent_ids": parents_json,
                "event_id": eid,
                "writer_epoch": current_epoch,
                "event_time": round(etime, 6),
                "capture_time": round(now, 6),
                "revision": revision,
                "kind": kind,
                "subject": subject,
                "permission_class": permission_class,
                "payload_ref": payload_ref,
                "detail": detail,
                "status": status,
                "supersedes": int(supersedes),
            }
            rec_hash = self._compute_record_hash(hash_body)
            with conn:
                conn.execute(
                    """
                    INSERT INTO events(
                        seq, stream, prev_hash, record_hash, parent_ids, event_id,
                        writer_epoch, event_time, capture_time, revision, kind, subject,
                        permission_class, payload_ref, detail, status, supersedes
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        next_seq, stream, prev_hash, rec_hash, parents_json, eid,
                        current_epoch, round(etime, 6), round(now, 6), revision, kind, subject,
                        permission_class, payload_ref, detail, status, int(supersedes),
                    ),
                )
            self._write_checkpoint_conn(conn)
            return {"seq": next_seq, "record_hash": rec_hash, "dedup": False}

    def _write_checkpoint_conn(self, conn: sqlite3.Connection) -> None:
        row = conn.execute("SELECT seq, record_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        head_seq = int(row["seq"]) if row else 0
        head_hash = str(row["record_hash"]) if row else self.GENESIS_HASH
        epoch = int(conn.execute("SELECT value FROM meta WHERE key='writer_epoch'").fetchone()["value"])
        sealed = []
        if self.segments_dir.is_dir():
            sealed = sorted(p.name for p in self.segments_dir.glob("seg-*.json"))
        cp = {
            "head_seq": head_seq,
            "head_hash": head_hash,
            "writer_epoch": epoch,
            "sealed_segments": sealed,
            "updated_at": time.time(),
        }
        safe_write_private(self.checkpoint_path, canonical_bytes(cp))

    def verify_cut_sqrt(self, target_seq: int) -> dict[str, Any]:
        """Stream the chain to the independently saved head, recording square-root strides."""
        from math import isqrt
        if not self.checkpoint_path.is_file() or not self.db_path.is_file():
            raise MantleError("No installed Ticker checkpoint")
        cp = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        head = cp["head_seq"]
        if not 1 <= target_seq <= head:
            raise MantleError(f"Expected seq in 1..{head}")
        stride = isqrt(head - 1) + 1
        checkpoints = {}
        previous, count = self.GENESIS_HASH, 0
        with self._conn() as conn:
            for count, row in enumerate(conn.execute("SELECT * FROM events ORDER BY seq"), 1):
                body = dict(row)
                digest = body.pop("record_hash")
                if (body["seq"] != count or body["prev_hash"] != previous
                        or body["status"] == "incomplete_tail"
                        or self._compute_record_hash(body) != digest):
                    raise JournalCorruptionError(f"Invalid Ticker record at {count}")
                if count % stride == 0 or count == target_seq:
                    checkpoints[count] = digest
                previous = digest
        if count != head or previous != cp["head_hash"]:
            raise JournalCorruptionError("Ticker head does not match the saved checkpoint")
        return dict(verified=True, verification="full_chain_to_saved_head", target_seq=target_seq, record_hash=checkpoints[target_seq],
                    head_seq=head, records_checked=count, peak_checkpoints=len(checkpoints),
                    stride=stride, checkpoints=checkpoints)

    def verify_integrity(self, quarantine_incomplete_tail: bool = True) -> dict[str, Any]:
        """Verify full hash chain and independent checkpoint; quarantine bad tail or fail on interior fault."""
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM events ORDER BY seq ASC").fetchall()
            prev = self.GENESIS_HASH
            expected_seq = 1
            for idx, r in enumerate(rows):
                seq = int(r["seq"])
                is_last = (idx == len(rows) - 1)
                hash_body = {
                    "seq": seq,
                    "stream": r["stream"],
                    "prev_hash": r["prev_hash"],
                    "parent_ids": r["parent_ids"],
                    "event_id": r["event_id"],
                    "writer_epoch": int(r["writer_epoch"]),
                    "event_time": float(r["event_time"]),
                    "capture_time": float(r["capture_time"]),
                    "revision": r["revision"],
                    "kind": r["kind"],
                    "subject": r["subject"],
                    "permission_class": r["permission_class"],
                    "payload_ref": r["payload_ref"],
                    "detail": r["detail"],
                    "status": r["status"],
                    "supersedes": int(r["supersedes"]),
                }
                actual = self._compute_record_hash(hash_body)
                bad = (
                    seq != expected_seq
                    or r["prev_hash"] != prev
                    or r["record_hash"] != actual
                    or r["status"] == "incomplete_tail"
                )
                if bad:
                    if is_last and quarantine_incomplete_tail and r["status"] == "incomplete_tail":
                        quarantined = dict(r)
                        with conn:
                            conn.execute("DELETE FROM events WHERE seq=?", (seq,))
                        safe_write_private(self.quarantine_path, canonical_bytes(quarantined))
                        self._write_checkpoint_conn(conn)
                        return {
                            "verified": True,
                            "head_seq": expected_seq - 1,
                            "head_hash": prev,
                            "quarantined_tail": seq,
                        }
                    raise JournalCorruptionError(
                        f"Journal integrity failure at seq={seq} (interior or hash mismatch)"
                    )
                prev = actual
                expected_seq += 1

            head_seq = expected_seq - 1
            if self.checkpoint_path.is_file():
                cp = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
                cp_seq = int(cp.get("head_seq", 0))
                cp_hash = str(cp.get("head_hash", self.GENESIS_HASH))
                if head_seq < cp_seq:
                    raise JournalTruncationError(
                        f"Journal truncated: head_seq={head_seq} < checkpoint={cp_seq}"
                    )
                if cp_seq > 0:
                    at_cp = conn.execute("SELECT record_hash FROM events WHERE seq=?", (cp_seq,)).fetchone()
                    if not at_cp or at_cp["record_hash"] != cp_hash:
                        raise JournalCorruptionError(
                            f"Checkpoint mismatch at seq={cp_seq}: {cp_hash}"
                        )
            return {
                "verified": True,
                "head_seq": head_seq,
                "head_hash": prev,
                "quarantined_tail": None,
            }

    def rotate_segment(self, max_seq: int | None = None) -> dict[str, Any]:
        """Seal contiguous events up to max_seq (or current head) into a verifiable segment file."""
        self.segments_dir.mkdir(parents=True, exist_ok=True)
        head_seq, head_hash = self.head()
        target = min(head_seq, max_seq) if max_seq is not None else head_seq
        if target <= 0:
            return {"rotated": False, "reason": "empty_journal"}
        with self._conn() as conn:
            rows = [dict(r) for r in conn.execute("SELECT * FROM events WHERE seq<=? ORDER BY seq", (target,))]
        seg_payload = {
            "version": 1,
            "start_seq": rows[0]["seq"],
            "end_seq": rows[-1]["seq"],
            "end_hash": rows[-1]["record_hash"],
            "count": len(rows),
            "events": rows,
        }
        seg_bytes = canonical_bytes(seg_payload)
        seg_digest = sha256(seg_bytes).hexdigest()
        seg_name = f"seg-{rows[0]['seq']:08d}-{rows[-1]['seq']:08d}-{seg_digest[:12]}.json"
        seg_path = self.segments_dir / seg_name
        safe_write_private(seg_path, seg_bytes)
        with self._conn() as conn:
            self._write_checkpoint_conn(conn)
        return {"rotated": True, "segment": str(seg_path), "digest": seg_digest, "count": len(rows)}

    def verify_segment(self, seg_path: Path) -> dict[str, Any]:
        """Verify an offline sealed segment's internal hash chain."""
        data = json.loads(seg_path.read_text(encoding="utf-8"))
        events = data.get("events", [])
        if not events:
            raise JournalCorruptionError("Empty segment")
        prev = events[0]["prev_hash"]
        for ev in events:
            if ev["prev_hash"] != prev:
                raise JournalCorruptionError(f"Segment chain break at seq={ev['seq']}")
            body = {
                "seq": int(ev["seq"]),
                "stream": ev["stream"],
                "prev_hash": ev["prev_hash"],
                "parent_ids": ev["parent_ids"],
                "event_id": ev["event_id"],
                "writer_epoch": int(ev["writer_epoch"]),
                "event_time": float(ev["event_time"]),
                "capture_time": float(ev["capture_time"]),
                "revision": ev["revision"],
                "kind": ev["kind"],
                "subject": ev["subject"],
                "permission_class": ev["permission_class"],
                "payload_ref": ev["payload_ref"],
                "detail": ev["detail"],
                "status": ev["status"],
                "supersedes": int(ev["supersedes"]),
            }
            actual = self._compute_record_hash(body)
            if actual != ev["record_hash"]:
                raise JournalCorruptionError(f"Segment tamper at seq={ev['seq']}")
            prev = actual
        return {"verified": True, "start_seq": data["start_seq"], "end_seq": data["end_seq"], "count": len(events)}

    def open_duties(self, cut: int | None = None, cursor: int = 0) -> list[dict[str, Any]]:
        """Reconstruct open duties at exact cut (with closed supersession resolution)."""
        head_seq, _ = self.head()
        c = head_seq if cut is None or cut == 0 else min(cut, head_seq)
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT seq, kind, subject, detail, status FROM events WHERE kind IN ('duty', 'closed') AND seq<=? ORDER BY seq ASC",
                (c,),
            ).fetchall()
        duties: dict[str, dict[str, Any]] = {}
        for r in rows:
            subj = r["subject"]
            if r["kind"] == "closed" or r["detail"] == "closed":
                duties.pop(subj, None)
            else:
                duties[subj] = {"seq": int(r["seq"]), "subject": subj, "detail": r["detail"]}
        ordered = sorted(duties.values(), key=lambda x: x["seq"])
        return [d for d in ordered if d["seq"] > cursor]

    def recall(self, term: str, cut: int = 0, after: int = 0, limit: int = 20) -> dict[str, Any]:
        """Resolve term across current/historical cut with supersession chains."""
        head_seq, _ = self.head()
        c = head_seq if cut <= 0 else min(cut, head_seq)
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT seq, kind, subject, detail, supersedes, permission_class
                FROM events
                WHERE seq<=? AND permission_class != 'sealed'
                AND kind IN ('note', 'correction', 'duty', 'closed', 'evidence', 'claim')
                ORDER BY seq ASC
                """,
                (c,),
            ).fetchall()

        # Build per-subject lineage up to cut
        by_subject: dict[str, list[dict[str, Any]]] = {}
        for r in rows:
            item = dict(r)
            by_subject.setdefault(item["subject"], []).append(item)

        if term == "*":
            matches = [hist[-1] for hist in by_subject.values() if hist[-1]["seq"] > after]
            matches.sort(key=lambda x: x["seq"])
            return {
                "status": "found" if matches else "unknown",
                "cut": c,
                "after": after,
                "items": matches[:limit],
                "more": len(matches) > limit,
            }

        needle_tokens = {tok for tok in term.casefold().split() if tok}
        matched_subjects: list[str] = []
        for subj, hist in sorted(by_subject.items()):
            haystack = " ".join([subj.casefold()] + [h["detail"].casefold() for h in hist])
            if all(tok in haystack for tok in needle_tokens):
                matched_subjects.append(subj)

        if not matched_subjects:
            return {"status": "unknown", "cut": c, "matches": 0, "items": []}
        if len(matched_subjects) > 1:
            return {
                "status": "ambiguous",
                "cut": c,
                "matches": len(matched_subjects),
                "subjects": matched_subjects[:10],
                "items": [by_subject[s][-1] for s in matched_subjects if by_subject[s][-1]["seq"] > after][:limit],
            }
        subj = matched_subjects[0]
        hist = by_subject[subj]
        current = hist[-1]
        prior = list(reversed(hist[:-1]))
        return {
            "status": "found",
            "cut": c,
            "subject": subj,
            "current": current,
            "prior": prior,
        }

    def project_view(
        self,
        *,
        question: str,
        primer: str | None = None,
        previous_cut: int = 0,
        cut: int = 0,
        budget: int = 1024,
        order_aware: bool = False,
        self_summary: str = "",
        reader_override: str | None = None,
    ) -> dict[str, Any]:
        """Construct a bounded VCW packet returning ready, partial, or hold."""
        head_seq, _ = self.head()
        target_cut = head_seq if cut <= 0 else min(cut, head_seq)
        reader = reader_override or self.get_meta("reader_version", "v1-indexed")
        with self._conn() as conn:
            counts = dict(
                conn.execute(
                    """
                    SELECT kind, count(*) FROM events
                    WHERE seq>? AND seq<=? AND permission_class!='sealed'
                    GROUP BY kind ORDER BY kind
                    """,
                    (previous_cut, target_cut),
                ).fetchall()
            )
            faults = [
                {"seq": int(r["seq"]), "subject": r["subject"], "detail": r["detail"]}
                for r in conn.execute(
                    "SELECT seq, subject, detail FROM events WHERE kind='fault' AND seq>? AND seq<=? ORDER BY seq",
                    (previous_cut, target_cut),
                ).fetchall()
            ]
            preds = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, signal, predicted_value, due_at, status FROM predictions WHERE status='pending'"
                ).fetchall()
            ]
            transitions = []
            if order_aware:
                transitions = [
                    [int(r["seq"]), r["kind"], r["subject"], r["detail"]]
                    for r in conn.execute(
                        "SELECT seq, kind, subject, detail FROM events WHERE seq>? AND seq<=? AND permission_class!='sealed' ORDER BY seq",
                        (previous_cut, target_cut),
                    ).fetchall()
                ]

        duties = self.open_duties(cut=target_cut)
        recall_res = self.recall(question, cut=target_cut)
        packet: dict[str, Any] = {
            "opening": ["PRIMER", primer] if primer else ["BUILD", BUILDER_INSTRUCTIONS],
            "reader": reader,
            "self": self_summary or "MantleOS BODY",
            "since": previous_cut,
            "through": target_cut,
            "activity": counts,
            "faults": faults,
            "open_duties": duties,
            "due_predictions": preds,
            "question": question,
            "recall": recall_res,
        }
        if order_aware:
            packet["transitions"] = transitions

        encoded = canonical_bytes(packet)
        if len(encoded) <= budget:
            return {"status": "ready", "bytes": len(encoded), "cut": target_cut, "packet": packet}

        # Drop optional recall first -> partial
        packet_partial = dict(packet)
        packet_partial["recall"] = {"status": "page_required"}
        encoded_partial = canonical_bytes(packet_partial)
        if len(encoded_partial) <= budget:
            return {"status": "partial", "bytes": len(encoded_partial), "cut": target_cut, "packet": packet_partial}

        return {"status": "hold", "bytes": len(encoded_partial), "cut": target_cut, "packet": None}

    def page_duties(self, *, cut: int = 0, after: int = 0, limit: int = 10, budget: int | None = None) -> dict[str, Any]:
        """Page open duties at a pinned cut without closing or mutating them."""
        head_seq, _ = self.head()
        pinned = head_seq if cut <= 0 else min(cut, head_seq)
        all_open = self.open_duties(cut=pinned, cursor=after)
        items: list[dict[str, Any]] = []
        for item in all_open[: max(1, min(50, limit))]:
            items.append(item)
            if budget is not None:
                candidate = canonical_bytes({"cut": pinned, "items": items})
                if len(candidate) > budget:
                    items.pop()
                    if not items:
                        raise MantleError("Single required duty item exceeds budget")
                    break
        next_after = items[-1]["seq"] if items else after
        more = any(d["seq"] > next_after for d in all_open)
        return {"cut": pinned, "after": next_after, "items": items, "more": more}


# ---------------------------------------------------------------------------
# Host Discovery, Environment Resolution & Reversible Innervation
# ---------------------------------------------------------------------------

def resolve_host_python(nest: Path) -> str:
    """Resolve the host's virtual-environment Python if present, else current Python.

    Never passes -I when invoking host applications so sibling package imports work.
    """
    candidates = [
        nest / ".venv" / "Scripts" / "python.exe",
        nest / ".venv" / "bin" / "python",
        nest / "venv" / "Scripts" / "python.exe",
        nest / "venv" / "bin" / "python",
    ]
    for cand in candidates:
        if cand.is_file():
            return str(cand)
    return sys.executable


_GUI_TOOLKIT_MODULES = frozenset({
    "tkinter", "pyqt5", "pyqt6", "pyside2", "pyside6",
    "wx", "pygame", "kivy", "customtkinter", "dearpygui",
})
_CLI_ARG_MODULES = frozenset({"argparse", "click", "typer", "fire", "getopt", "optparse"})


def _pe_is_windows_gui(path: Path) -> bool:
    """Inspect Windows PE header statically; return True if Subsystem == WINDOWS_GUI (2)."""
    try:
        with path.open("rb") as fh:
            raw = fh.read(4096)
        if len(raw) < 0x40 or raw[:2] != b"MZ":
            return False
        pe_off = struct.unpack_from("<I", raw, 0x3C)[0]
        if pe_off + 24 + 70 > len(raw) or raw[pe_off:pe_off + 4] != b"PE\x00\x00":
            return False
        opt_magic = struct.unpack_from("<H", raw, pe_off + 24)[0]
        if opt_magic not in (0x10B, 0x20B):
            return False
        subsys = struct.unpack_from("<H", raw, pe_off + 24 + 68)[0]
        return subsys == 2
    except OSError:
        return False


def _extract_argparse_and_ast(py_file: Path, nest: Path) -> dict[str, Any]:
    """Statically inspect a Python file using ast without executing host code."""
    rel = py_file.relative_to(nest).as_posix()
    raw = py_file.read_bytes()
    digest = sha256(raw).hexdigest()
    info: dict[str, Any] = {
        "rel_path": rel,
        "sha256": digest,
        "functions": [],
        "async_functions": [],
        "generators": [],
        "classes": [],
        "subcommands": [],
        "plugin_hooks": [],
        "tool_signals": [],
        "cognition_signals": [],
        "state_signals": [],
        "gui_signals": [],
        "has_cli_args": False,
        "has_main_guard": False,
        "parse_error": "",
    }
    try:
        tree = ast.parse(raw.decode("utf-8", errors="replace"), filename=rel)
    except SyntaxError as exc:
        info["parse_error"] = f"SyntaxError:{exc.lineno}"
        return info

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0].lower()
                if top in ("openai", "anthropic", "google", "httpx", "litellm"):
                    info["cognition_signals"].append(alias.name)
                elif top in ("sqlite3",):
                    info["state_signals"].append(alias.name)
                if top in _GUI_TOOLKIT_MODULES:
                    info["gui_signals"].append(alias.name)
                if top in _CLI_ARG_MODULES:
                    info["has_cli_args"] = True
        elif isinstance(node, ast.ImportFrom) and node.module:
            top = node.module.split(".")[0].lower()
            if top in ("openai", "anthropic", "google", "httpx", "litellm"):
                info["cognition_signals"].append(node.module)
            elif top in ("sqlite3",):
                info["state_signals"].append(node.module)
            if top in _GUI_TOOLKIT_MODULES:
                info["gui_signals"].append(node.module)
            if top in _CLI_ARG_MODULES:
                info["has_cli_args"] = True
        elif isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name) and node.value.id == "sys" and node.attr == "argv":
                info["has_cli_args"] = True
        elif isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            left = node.test.left
            comps = node.test.comparators
            if (
                len(comps) == 1
                and any(isinstance(op, ast.Eq) for op in node.test.ops)
                and (
                    (isinstance(left, ast.Name) and left.id == "__name__" and isinstance(comps[0], ast.Constant) and comps[0].value == "__main__")
                    or (isinstance(comps[0], ast.Name) and comps[0].id == "__name__" and isinstance(left, ast.Constant) and left.value == "__main__")
                )
            ):
                info["has_main_guard"] = True
        elif isinstance(node, ast.FunctionDef):
            is_gen = any(isinstance(sub, (ast.Yield, ast.YieldFrom)) for sub in ast.walk(node))
            if is_gen:
                info["generators"].append(node.name)
            else:
                info["functions"].append(node.name)
            if node.name in ("register_tool", "get_tool_definitions", "tool_definitions", "execute_tool"):
                info["tool_signals"].append(node.name)
            elif node.name in ("load_plugins", "register_hook"):
                info["plugin_hooks"].append(node.name)
        elif isinstance(node, ast.AsyncFunctionDef):
            info["async_functions"].append(node.name)
        elif isinstance(node, ast.ClassDef):
            info["classes"].append(node.name)
            if any(k in node.name.lower() for k in ("sessiondb", "statestore", "sessionstore", "memorystore")):
                info["state_signals"].append(node.name)
            if any(k in node.name.lower() for k in ("toolregistry",)):
                info["tool_signals"].append(node.name)
        elif isinstance(node, ast.Call):
            fn = node.func
            cname = fn.attr if isinstance(fn, ast.Attribute) else (fn.id if isinstance(fn, ast.Name) else "")
            if cname in ("add_parser", "register_cli_command", "register_command"):
                if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    val = node.args[0].value
                    if cname == "add_parser":
                        info["subcommands"].append(val)
                    else:
                        info["plugin_hooks"].append(f"{cname}:{val}")
                elif cname != "add_parser":
                    info["plugin_hooks"].append(cname)
            elif cname in ("register_tool", "get_tool_definitions", "execute_tool"):
                info["tool_signals"].append(cname)
            elif cname in ("register_hook", "load_plugins"):
                info["plugin_hooks"].append(cname)
            elif cname in ("OpenAI", "AsyncOpenAI", "chat_completion"):
                info["cognition_signals"].append(cname)
    return info


def discover_nest(nest: Path, prior_map: dict[str, Any] | None = None, max_py_files: int = 6000) -> dict[str, Any]:
    """Static inventory of NEST structure (S, M, G) with selective file-hash reuse."""
    prior_files = (prior_map or {}).get("files", {})
    files_meta: dict[str, Any] = {}
    sites: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    entrypoints: list[dict[str, Any]] = []
    plugin_conventions: list[str] = []

    aux_roots = {"tests", "test", "tests-js", "evals", "docs", "website"}
    runtime_py_files: list[Path] = []
    aux_py_files: list[Path] = []
    plugin_manifests: list[Path] = []
    inaccessible: list[str] = []

    for root, dirs, filenames in os.walk(nest, onerror=lambda err: inaccessible.append(str(err))):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith(".pytest"))
        root_path = Path(root)
        rel_parts = root_path.relative_to(nest).parts
        is_aux = bool(rel_parts and rel_parts[0] in aux_roots)
        for fname in sorted(filenames):
            if fname == "Heart.py" and root_path == nest:
                continue
            fpath = root_path / fname
            if fname.endswith(".py"):
                (aux_py_files if is_aux else runtime_py_files).append(fpath)
            elif fname in ("plugin.yaml", "plugin.yml", "plugin.json"):
                plugin_manifests.append(fpath)

    if len(runtime_py_files) + len(aux_py_files) <= max_py_files:
        py_files = runtime_py_files + aux_py_files
    else:
        py_files = runtime_py_files[:max_py_files]
        if aux_py_files:
            gaps.append({
                "id": "gap-excluded-aux",
                "kind": "excluded_aux_surface",
                "detail": f"Deferred {len(aux_py_files)} test/eval/doc Python files outside runtime scan",
            })
        if len(runtime_py_files) > max_py_files:
            gaps.append({
                "id": "gap-scan-cap",
                "kind": "bounded_scan",
                "detail": f"Static AST scan capped at {max_py_files} of {len(runtime_py_files)} runtime Python files",
            })

    for err in inaccessible:
        gaps.append({"id": f"gap-access-{len(gaps)}", "kind": "denied_path", "detail": err})

    # Inspect pyproject.toml if present
    pyproject = nest / "pyproject.toml"
    project_name = nest.name
    if pyproject.is_file():
        try:
            pdata = tomllib.loads(pyproject.read_text(encoding="utf-8"))
            project_name = pdata.get("project", {}).get("name", project_name)
            scripts = pdata.get("project", {}).get("scripts", {})
            for cmd_name, target in sorted(scripts.items()):
                entrypoints.append({
                    "name": cmd_name,
                    "target": target,
                    "source": "pyproject.scripts",
                    "runtime": "python",
                    "surface_mode": "cli",
                })
                sites.append({
                    "id": f"entry:{cmd_name}",
                    "kind": "cli_entrypoint",
                    "path": "pyproject.toml",
                    "target": target,
                    "mapped": True,
                })
        except Exception as exc:
            gaps.append({"id": "gap-pyproject", "kind": "parse_error", "detail": str(exc)})

    # Preferred top-level Python scripts
    for candidate in ("cli.py", "app.py", "editor.py", "biosoftware.py", "main.py"):
        cpath = nest / candidate
        if cpath.is_file():
            entrypoints.append({
                "name": candidate,
                "target": candidate,
                "source": "root_script",
                "runtime": "python",
                "surface_mode": "cli",
            })
            sites.append({
                "id": f"script:{candidate}",
                "kind": "cli_script",
                "path": candidate,
                "target": candidate,
                "mapped": True,
            })

    reused_files = 0
    reinspected_files = 0
    invalidated_files: list[str] = []

    for pyf in py_files:
        rel = pyf.relative_to(nest).as_posix()
        try:
            digest = file_sha256(pyf)
        except OSError as exc:
            gaps.append({"id": f"gap-read-{rel}", "kind": "unreadable_file", "detail": str(exc)})
            continue

        prev = prior_files.get(rel)
        if prev and prev.get("sha256") == digest and "has_main_guard" in prev:
            info = prev
            reused_files += 1
        else:
            info = _extract_argparse_and_ast(pyf, nest)
            reinspected_files += 1
            if prev:
                invalidated_files.append(rel)

        files_meta[rel] = info
        if info["parse_error"]:
            gaps.append({"id": f"gap-ast-{rel}", "kind": "syntax_error", "detail": info["parse_error"]})
            continue

        sites.append({"id": f"module:{rel}", "kind": "module", "path": rel, "mapped": True})
        for sub in info["subcommands"][:40]:
            sites.append({"id": f"subcmd:{rel}:{sub}", "kind": "cli_subcommand", "path": rel, "name": sub, "mapped": True})
        for hook in info["plugin_hooks"]:
            if "register_cli_command" in hook or "register_command" in hook:
                if "plugin_ctx_v1" not in plugin_conventions:
                    plugin_conventions.append("plugin_ctx_v1")
            sites.append({"id": f"hook:{rel}:{hook}", "kind": "extension_hook", "path": rel, "name": hook, "mapped": True})
        if info["async_functions"]:
            gaps.append({
                "id": f"gap-async-{rel}",
                "kind": "unsupported_async_surface",
                "detail": f"{len(info['async_functions'])} async defs require async adapter",
            })
        if info["generators"]:
            gaps.append({
                "id": f"gap-gen-{rel}",
                "kind": "unsupported_generator_surface",
                "detail": f"{len(info['generators'])} generator defs require iterator adapter",
            })

    # Discover plugin directories (without claiming uninspected ones are understood)
    for manifest in plugin_manifests:
        rel_m = manifest.relative_to(nest).as_posix()
        init_py = manifest.parent / "__init__.py"
        if "plugin.yaml" in manifest.name or "plugin.yml" in manifest.name:
            if "plugin_ctx_v1" not in plugin_conventions:
                plugin_conventions.append("plugin_ctx_v1")
        has_init = init_py.is_file()
        sites.append({
            "id": f"plugin:{rel_m}",
            "kind": "plugin_manifest",
            "path": rel_m,
            "mapped": True,
            "has_init": has_init,
        })
        if not has_init and not (manifest.parent / "skills").is_dir():
            gaps.append({
                "id": f"gap-plugin-{rel_m}",
                "kind": "uninspected_plugin_payload",
                "detail": f"Manifest {rel_m} has no local __init__.py",
            })

    # Classify GUI vs CLI surface on preferred root scripts & discover any other __main__ Python entrypoints (e.g. notepad.py)
    existing_targets = {ep["target"] for ep in entrypoints}
    for ep in entrypoints:
        if ep.get("source") == "root_script" and ep["target"] in files_meta:
            finfo = files_meta[ep["target"]]
            if finfo.get("gui_signals") and not finfo.get("subcommands") and not finfo.get("has_cli_args"):
                ep["surface_mode"] = "gui"

    main_guard_rels = sorted(
        (rel for rel, finfo in files_meta.items() if finfo.get("has_main_guard") and not finfo.get("parse_error") and rel not in existing_targets),
        key=lambda r: (len(Path(r).parts), r),
    )
    for rel in main_guard_rels:
        finfo = files_meta[rel]
        is_gui = bool(finfo.get("gui_signals")) and not finfo.get("subcommands") and not finfo.get("has_cli_args")
        entrypoints.append({
            "name": Path(rel).name,
            "target": rel,
            "source": "ast_main_guard",
            "runtime": "python",
            "surface_mode": "gui" if is_gui else "cli",
        })
        existing_targets.add(rel)
        sites.append({
            "id": f"script:{rel}",
            "kind": "gui_script" if is_gui else "cli_script",
            "path": rel,
            "target": rel,
            "mapped": True,
        })

    # Inspect package.json for Node.js applications (e.g. JS notepad / CLI tools)
    pkg_json = nest / "package.json"
    if pkg_json.is_file():
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8"))
            if not pyproject.is_file() and isinstance(pkg.get("name"), str) and pkg["name"].strip():
                project_name = pkg["name"].strip()
            node_bins: list[tuple[str, str]] = []
            raw_bin = pkg.get("bin")
            if isinstance(raw_bin, str) and raw_bin.strip():
                node_bins.append((project_name, raw_bin.strip()))
            elif isinstance(raw_bin, dict):
                for bname, bpath in sorted(raw_bin.items()):
                    if isinstance(bpath, str) and bpath.strip():
                        node_bins.append((str(bname), bpath.strip()))
            if not node_bins and isinstance(pkg.get("main"), str) and pkg["main"].strip():
                node_bins.append((Path(pkg["main"]).name, pkg["main"].strip()))
            for bname, btarget in node_bins:
                clean_rel = Path(btarget).as_posix().lstrip("./")
                if (nest / clean_rel).is_file() and clean_rel not in existing_targets:
                    entrypoints.append({
                        "name": bname,
                        "target": clean_rel,
                        "source": "package.json",
                        "runtime": "node",
                        "surface_mode": "cli",
                    })
                    existing_targets.add(clean_rel)
                    sites.append({
                        "id": f"entry:node:{bname}",
                        "kind": "cli_entrypoint",
                        "path": "package.json",
                        "target": clean_rel,
                        "mapped": True,
                    })
        except Exception as exc:
            gaps.append({"id": "gap-package-json", "kind": "parse_error", "detail": str(exc)})

    # Inspect top-level native binaries / shell scripts if no Python/Node entrypoint exists
    if not entrypoints:
        for item in sorted(nest.iterdir(), key=lambda p: p.name.lower()):
            if not item.is_file() or item.name == "Heart.py":
                continue
            suf = item.suffix.lower()
            if suf == ".exe":
                is_gui = _pe_is_windows_gui(item)
                entrypoints.append({
                    "name": item.name,
                    "target": item.name,
                    "source": "root_binary",
                    "runtime": "native",
                    "surface_mode": "gui" if is_gui else "cli",
                })
                sites.append({
                    "id": f"binary:{item.name}",
                    "kind": "gui_binary" if is_gui else "cli_script",
                    "path": item.name,
                    "target": item.name,
                    "mapped": True,
                })
            elif suf in (".bat", ".cmd", ".sh"):
                entrypoints.append({
                    "name": item.name,
                    "target": item.name,
                    "source": "root_shell",
                    "runtime": "shell",
                    "surface_mode": "cli",
                })
                sites.append({
                    "id": f"shell:{item.name}",
                    "kind": "cli_script",
                    "path": item.name,
                    "target": item.name,
                    "mapped": True,
                })

    # Fallback for plain workspace / notes directories with zero code files so S_count >= 1
    if not sites:
        for item in sorted(nest.iterdir(), key=lambda p: p.name.lower())[:100]:
            if item.is_file() and item.name != "Heart.py" and not item.name.startswith("."):
                sites.append({
                    "id": f"doc:{item.name}",
                    "kind": "workspace_file",
                    "path": item.name,
                    "mapped": True,
                })
        sites.append({
            "id": "workspace:nest_root",
            "kind": "workspace_root",
            "path": ".",
            "mapped": True,
        })

    # Compute overall deterministic host revision from file digests
    rev_items = [(k, files_meta[k]["sha256"]) for k in sorted(files_meta)]
    if not rev_items:
        for s in sites:
            sp = nest / s["path"]
            if s["path"] != "." and sp.is_file():
                rev_items.append((s["path"], file_sha256(sp)))
    rev_hash = sha256(canonical_bytes(rev_items)).hexdigest()[:16]

    eco = discover_ecosystem(nest)
    body_caps: dict[str, dict[str, Any]] = {}
    has_cli_ep = any(ep.get("surface_mode", "cli") == "cli" for ep in entrypoints)
    has_gui_ep = any(ep.get("surface_mode") == "gui" for ep in entrypoints)
    if has_cli_ep or any(s["kind"] == "cli_subcommand" for s in sites):
        body_caps["cli_surface"] = {"provider": "host_cli_surface"}
        body_caps["command_dispatch"] = {"provider": "host_cli_surface"}
    if has_gui_ep:
        gui_ep = next(ep for ep in entrypoints if ep.get("surface_mode") == "gui")
        body_caps["gui_surface"] = {"provider": gui_ep["target"]}
    hook_evidence = [h for info in files_meta.values() for h in info.get("plugin_hooks", [])]
    if "plugin_ctx_v1" in plugin_conventions or hook_evidence:
        body_caps["plugin_host"] = {"provider": "plugin_ctx_v1" if "plugin_ctx_v1" in plugin_conventions else "host_extension_hooks"}
        body_caps["extension_hook"] = {"provider": hook_evidence[0] if hook_evidence else "plugin_ctx_v1"}
    tool_evidence = [t for info in files_meta.values() for t in info.get("tool_signals", [])]
    if tool_evidence:
        body_caps["tool_registry"] = {"provider": tool_evidence[0]}
    cog_evidence = [c for info in files_meta.values() for c in info.get("cognition_signals", [])]
    if cog_evidence:
        body_caps["cognition_transport"] = {"provider": cog_evidence[0]}
    state_evidence = [st for info in files_meta.values() for st in info.get("state_signals", [])]
    if state_evidence:
        body_caps["state_store"] = {"provider": state_evidence[0]}
    if any("save" in f or "read" in f for info in files_meta.values() for f in info.get("functions", [])):
        body_caps["document_io"] = {"provider": "host_functions"}

    nest_caps: dict[str, dict[str, Any]] = {}
    host_py = resolve_host_python(nest)
    if host_py:
        nest_caps["python_runtime"] = {"provider": host_py}
    if (nest / "pyproject.toml").is_file() or (nest / "requirements.txt").is_file():
        nest_caps["dependency_manifest"] = {"provider": "pyproject_or_requirements"}
    if entrypoints:
        nest_caps["entrypoint_dispatch"] = {"provider": entrypoints[0]["name"]}

    agentic_slots = ("cli_surface", "extension_hook", "tool_registry", "cognition_transport")
    covered_agentic = [s for s in agentic_slots if s in body_caps]
    substrate_economy = {
        "body_capabilities_count": len(body_caps),
        "nest_capabilities_count": len(nest_caps),
        "ecosystem_capabilities_count": len(eco),
        "agentic_slots_covered": covered_agentic,
        "agentic_substrate_ratio": round(len(covered_agentic) / len(agentic_slots), 2),
        "governance_boundary": "FUNCTION_REUSED_AUTHORITY_RETAINED_BY_HEART",
    }

    mapped_count = sum(1 for s in sites if s.get("mapped"))
    return {
        "project_name": project_name,
        "host_revision": f"rev-{rev_hash}",
        "host_python": host_py,
        "entrypoints": entrypoints,
        "plugin_conventions": plugin_conventions,
        "tiers": {
            "BODY": body_caps,
            "NEST": nest_caps,
            "ECOSYSTEM": eco,
        },
        "substrate_economy": substrate_economy,
        "files": files_meta,
        "sites": sites,
        "S_count": len(sites),
        "M_count": mapped_count,
        "G_count": len(gaps),
        "gaps": gaps,
        "complete_within_scope": (len(sites) == mapped_count and len(gaps) == 0 and len(sites) > 0),
        "selective_invalidation": {
            "reused_files": reused_files,
            "reinspected_files": reinspected_files,
            "invalidated_files": invalidated_files,
        },
    }


def discover_ecosystem(nest: Path) -> dict[str, dict[str, Any]]:
    """Inventory permitted capabilities provided by the surrounding Ecosystem."""
    eco: dict[str, dict[str, Any]] = {
        "sqlite_storage": {"provider": f"sqlite3:{sqlite3.sqlite_version}"},
        "os_filesystem": {"provider": os.name},
        "os_clock": {"provider": "time.monotonic/time"},
    }
    for cap, exe in (
        ("vcs_git", "git"),
        ("pkg_uv", "uv"),
        ("search_rg", "rg"),
        ("node_runtime", "node"),
        ("shell_pwsh", "powershell"),
        ("shell_sh", "sh"),
    ):
        found = shutil.which(exe)
        if found:
            eco[cap] = {"provider": found}
    if (nest / ".git").exists() and "vcs_git" in eco:
        eco["git_repo"] = {"provider": eco["vcs_git"]["provider"]}
    return eco


def _sandbox_host_env(nest: Path, isolated_home: Path | None = None) -> dict[str, str]:
    """Construct clean subprocess environment for host CLI execution."""
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if isolated_home is not None:
        isolated_home.mkdir(parents=True, exist_ok=True)
        env["HOME"] = str(isolated_home)
        env["USERPROFILE"] = str(isolated_home)
        env["HERMES_HOME"] = str(isolated_home)
        env["XDG_CONFIG_HOME"] = str(isolated_home / ".config")
    return env


def resolve_primary_cli_cmd(nest: Path, host_map: dict[str, Any]) -> list[str]:
    """Determine the host's primary CLI invocation prefix across Python, Node, shell, or native entrypoints."""
    py = host_map.get("host_python") or resolve_host_python(nest)
    cli_eps = [ep for ep in host_map.get("entrypoints", []) if ep.get("surface_mode", "cli") == "cli"]
    for ep in cli_eps:
        if ep.get("source") == "pyproject.scripts" and ":" in ep["target"]:
            mod, fn = ep["target"].split(":", 1)
            return [
                py, "-s", "-c",
                f"import sys, {mod}; sys.argv[0]={ep['name']!r}; raise SystemExit({mod}.{fn}())",
            ]
    for ep in cli_eps:
        rt = ep.get("runtime", "python")
        if rt == "python" and ep.get("source") in ("root_script", "ast_main_guard"):
            return [py, "-s", str(nest / ep["target"])]
        if rt == "node":
            node_bin = shutil.which("node") or "node"
            return [node_bin, str(nest / ep["target"])]
        if rt == "native":
            return [str(nest / ep["target"])]
        if rt == "shell":
            tpath = nest / ep["target"]
            if os.name == "nt" and tpath.suffix.lower() in (".bat", ".cmd"):
                return ["cmd", "/c", str(tpath)]
            return [shutil.which("sh") or "sh", str(tpath)]
    for ep in cli_eps:
        target = ep["target"]
        if ":" in target:
            mod, fn = target.split(":", 1)
            return [
                py, "-s", "-c",
                f"import sys, {mod}; sys.argv[0]={ep['name']!r}; raise SystemExit({mod}.{fn}())",
            ]
    raise MantleError("No executable CLI entrypoint discovered in NEST")


def run_host_cli(
    nest: Path,
    cmd_prefix: list[str],
    args: list[str],
    *,
    isolated_home: Path | None = None,
    timeout: float = 25.0,
) -> dict[str, Any]:
    """Execute a host CLI command safely with UTF-8 capture and bounded timeout."""
    env = _sandbox_host_env(nest, isolated_home=isolated_home)
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [*cmd_prefix, *args],
            cwd=str(nest),
            env=env,
            capture_output=True,
            timeout=timeout,
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout.decode("utf-8", errors="replace"),
            "stderr": proc.stderr.decode("utf-8", errors="replace"),
            "elapsed_ms": elapsed_ms,
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "returncode": -1,
            "stdout": (exc.stdout or b"").decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else "",
            "stderr": "Host CLI invocation timed out",
            "elapsed_ms": elapsed_ms,
            "timed_out": True,
        }


# Reversible plugin_ctx_v1 nerve template (for Hermes-style plugin hosts)
_PLUGIN_YAML_TEMPLATE = """name: mantle-nerve
version: 1.0.0
description: "MantleOS reversible autonomic sensory & CLI nerve (fail-open; safe to detach)"
author: "MantleOS Heart"
provides_hooks:
  - pre_tool_call
  - post_tool_call
  - on_session_start
  - on_session_end
"""

_PLUGIN_INIT_TEMPLATE = '''"""MantleOS reversible plugin nerve for plugin_ctx_v1 hosts.

Installed and removed solely by Heart.py. All hooks fail-open so any observer
fault never degrades native host operation.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import time
from typing import Any

MANTLE_DIR = Path(__MANTLE_DIR_REPR__)
QUEUE_PATH = MANTLE_DIR / "sensory_queue.jsonl"
FAULT_ENV = "MANTLE_NERVE_FAULT"


def _emit_observation(event_kind: str, payload: dict[str, Any]) -> None:
    if os.environ.get(FAULT_ENV) == "1":
        raise OSError("Simulated MantleOS nerve observer failure")
    QUEUE_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "ts": time.time(),
        "kind": event_kind,
        "pid": os.getpid(),
        "payload": payload,
    }
    with QUEUE_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, separators=(",", ":"), ensure_ascii=False) + "\\n")


def _safe_emit(event_kind: str, payload: dict[str, Any]) -> None:
    try:
        _emit_observation(event_kind, payload)
    except Exception:
        # Law/Requirement: observer failure must NEVER break host execution.
        pass


def _setup_mantle_cli(parser) -> None:
    sub = parser.add_subparsers(dest="mantle_action")
    sub.add_parser("status", help="Show MantleOS nerve attachment and Heart brief")
    sub.add_parser("ping", help="Emit a sensory observation and confirm nerve link")


def _handle_mantle_cli(args) -> int:
    action = getattr(args, "mantle_action", None) or "status"
    _safe_emit("cli_mantle", {"action": action})
    ctx_file = MANTLE_DIR / "context.json"
    summary = {
        "nerve": "mantle-nerve",
        "action": action,
        "mantle_dir": str(MANTLE_DIR),
        "has_context": ctx_file.is_file(),
    }
    if ctx_file.is_file():
        try:
            ctx_data = json.loads(ctx_file.read_text(encoding="utf-8"))
            summary["phase"] = ctx_data.get("phase")
            summary["revision"] = ctx_data.get("host_revision")
            summary["owner"] = ctx_data.get("owner")
        except Exception:
            pass
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def _slash_mantle(raw_args: str = "", **_: Any) -> str:
    _safe_emit("slash_mantle", {"raw_args": raw_args[:128]})
    return f"MantleOS nerve active (mantle_dir={MANTLE_DIR})"


def _on_pre_tool_call(tool_name: str = "", tool_call_id: str = "", **_: Any) -> None:
    _safe_emit("pre_tool_call", {"tool": tool_name, "call_id": tool_call_id})


def _on_post_tool_call(tool_name: str = "", tool_call_id: str = "", **_: Any) -> None:
    _safe_emit("post_tool_call", {"tool": tool_name, "call_id": tool_call_id})


def _on_session_start(session_id: str = "", platform: str = "", **_: Any) -> None:
    _safe_emit("on_session_start", {"session_id": session_id, "platform": platform})


def _on_session_end(session_id: str = "", **_: Any) -> None:
    _safe_emit("on_session_end", {"session_id": session_id})


def _tool_mantle_evidence(args: dict[str, Any] | None = None, **_: Any) -> str:
    op = (args or {}).get("op", "brief")
    _safe_emit("tool_mantle_evidence", {"op": op})
    ctx_file = MANTLE_DIR / "context.json"
    ctx_data = {}
    if ctx_file.is_file():
        try:
            ctx_data = json.loads(ctx_file.read_text(encoding="utf-8"))
        except Exception:
            pass
    return json.dumps({"ok": True, "authority": "NONE", "op": op, "context": ctx_data}, ensure_ascii=False)


def register(ctx) -> None:
    _safe_emit("plugin_register", {"plugin": "mantle-nerve"})
    if hasattr(ctx, "register_cli_command"):
        ctx.register_cli_command(
            name="mantle",
            help="MantleOS autonomic nervous system diagnostics",
            setup_fn=_setup_mantle_cli,
            handler_fn=_handle_mantle_cli,
        )
    if hasattr(ctx, "register_command"):
        ctx.register_command(
            name="mantle",
            handler=_slash_mantle,
            description="Inspect MantleOS AppAI status",
        )
    if hasattr(ctx, "register_tool"):
        try:
            ctx.register_tool(
                name="mantle_evidence",
                toolset="mantle",
                schema={"type": "object", "properties": {"op": {"type": "string"}}},
                handler=_tool_mantle_evidence,
                description="Read-only bounded MantleOS AppAI evidence view (authority NONE)",
                override=False,
            )
        except Exception:
            pass
    if hasattr(ctx, "register_hook"):
        ctx.register_hook("pre_tool_call", _on_pre_tool_call)
        ctx.register_hook("post_tool_call", _on_post_tool_call)
        ctx.register_hook("on_session_start", _on_session_start)
        ctx.register_hook("on_session_end", _on_session_end)
'''


def attach_callable_registry(
    registry: dict[str, Callable[..., Any]],
    sink: Callable[[tuple[str, tuple[Any, ...], Any]], None],
    *,
    owner_tag: str = "mantle-nerve",
) -> tuple[dict[str, Callable[..., Any]], list[str]]:
    """Attach a reversible single-owner observer tap to an in-process callable registry."""
    for site, fn in registry.items():
        if getattr(fn, "__mantle_owner__", None) is not None:
            raise MantleError(f"Competing attachment refused on site {site!r} (single-owner policy)")

    original = dict(registry)
    faults: list[str] = []

    def _make_tap(site_name: str, fn: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(fn)
        def observed(*args: Any, **kwargs: Any) -> Any:
            val = fn(*args, **kwargs)
            try:
                sink((site_name, args, val))
            except Exception:
                faults.append(site_name)
            return val

        setattr(observed, "__mantle_owner__", owner_tag)
        return observed

    for site_name, fn in original.items():
        registry[site_name] = _make_tap(site_name, fn)
    return original, faults


# ---------------------------------------------------------------------------
# Main Heart Organism Controller
# ---------------------------------------------------------------------------

class Heart:
    """Autonomous MantleOS Heart managing a NEST's complete AppAI lifecycle."""

    def __init__(self, nest: Path | str | None = None) -> None:
        self.nest = Path(nest or Path(__file__).resolve().parent).resolve()
        self.mantle_dir = self.nest / ".mantle"
        self.lock_path = self.mantle_dir / "heart.lock"
        self.map_path = self.mantle_dir / "map.json"
        self.nerves_path = self.mantle_dir / "nerves.json"
        self.context_path = self.mantle_dir / "context.json"
        self.face_path = self.mantle_dir / "face.md"
        self.procedures_path = self.mantle_dir / "procedures.json"
        self.queue_path = self.mantle_dir / "sensory_queue.jsonl"
        self.report_path = self.mantle_dir / "appai_report.json"

        self.ticker = TickerDB(self.mantle_dir)
        self.custody = CustodyService(self.mantle_dir)

    def _ensure_installed(self) -> dict[str, Any]:
        self.mantle_dir.mkdir(parents=True, exist_ok=True)
        contracts = verify_embedded_contracts()
        brain = reconstruct_brain()
        self.ticker.init_schema()
        integrity = self.ticker.verify_integrity()
        return {"contracts": contracts, "brain": brain, "integrity": integrity}

    def _load_map(self) -> dict[str, Any] | None:
        if self.map_path.is_file():
            return json.loads(self.map_path.read_text(encoding="utf-8"))
        return None

    def _load_nerves(self) -> dict[str, Any]:
        if self.nerves_path.is_file():
            return json.loads(self.nerves_path.read_text(encoding="utf-8"))
        return {"attached": [], "plugin_installs": []}

    def _save_nerves(self, data: dict[str, Any]) -> None:
        safe_write_private(self.nerves_path, canonical_bytes(data))

    def _identity_row(self) -> dict[str, Any] | None:
        if not self.ticker.db_path.is_file():
            return None
        with self.ticker._conn() as conn:
            row = conn.execute("SELECT * FROM identity WHERE singleton=1").fetchone()
            return dict(row) if row else None

    def phase(self) -> str:
        ident = self._identity_row()
        return "PERSONAL" if ident else "BUILD"

    def _refresh_context_projection(self) -> dict[str, Any]:
        """Write redacted .mantle/context.json for new LLM sessions."""
        ident = self._identity_row()
        hmap = self._load_map() or {}
        nerves = self._load_nerves()
        head_seq, head_hash = self.ticker.head() if self.ticker.db_path.is_file() else (0, TickerDB.GENESIS_HASH)
        duties = self.ticker.open_duties() if self.ticker.db_path.is_file() else []
        with self.ticker._conn() as conn:
            pressures = [dict(r) for r in conn.execute("SELECT id, kind, source, pressure, status FROM pressures").fetchall()]
            claims = [dict(r) for r in conn.execute("SELECT claim_id, kind, scope, verification_result, status FROM claims").fetchall()]
            effects_open = [dict(r) for r in conn.execute("SELECT intent_id, target, state FROM effects WHERE state!='settled'").fetchall()]
        energy = self.energy_status()
        ctx = {
            "heart_version": HEART_VERSION,
            "phase": "PERSONAL" if ident else "BUILD",
            "owner": ident["owner"] if ident else None,
            "birth_id": ident["birth_id"] if ident else None,
            "host_revision": hmap.get("host_revision", "unmapped"),
            "project_name": hmap.get("project_name", self.nest.name),
            "site_counts": {
                "S": hmap.get("S_count", 0),
                "M": hmap.get("M_count", 0),
                "G": hmap.get("G_count", 0),
                "complete_within_scope": hmap.get("complete_within_scope", False),
            },
            "nerves_attached": len(nerves.get("attached", [])),
            "head_seq": head_seq,
            "head_hash": head_hash,
            "open_duties_count": len(duties),
            "open_effects": effects_open,
            "pressures": pressures,
            "claims_count": len(claims),
            "energy": energy,
            "gaps": (hmap.get("gaps") or [])[:4],
        }
        safe_write_private(self.context_path, canonical_bytes(ctx))
        return ctx

    # ------------------------------------------------------------------
    # Energy Conservation
    # ------------------------------------------------------------------

    def energy_status(self) -> dict[str, Any]:
        grant_total = int(self.ticker.get_meta("grant_total", "10000"))
        floor = int(self.ticker.get_meta("recovery_floor", "500"))
        with self.ticker._conn() as conn:
            rows = conn.execute("SELECT * FROM energy_ledger").fetchall()
        settled = sum(int(r["settled"]) for r in rows if r["status"] == "settled")
        reserved = sum(int(r["reserved"]) for r in rows if r["status"] in ("reserved", "uncertain"))
        uncommitted = grant_total - settled - reserved
        ordinary_available = max(0, uncommitted - floor)
        return {
            "grant_total": grant_total,
            "recovery_floor": floor,
            "settled": settled,
            "reserved_or_uncertain": reserved,
            "uncommitted": uncommitted,
            "ordinary_available": ordinary_available,
            "conserved": (grant_total == settled + reserved + uncommitted),
        }

    def energy_grant(self, amount: int) -> dict[str, Any]:
        if amount <= 0:
            raise MantleError("Grant amount must be positive")
        cur = int(self.ticker.get_meta("grant_total", "10000"))
        new_total = cur + amount
        self.ticker.set_meta("grant_total", str(new_total))
        self.ticker.append_event(kind="energy", subject="grant", detail=f"+{amount} -> {new_total}")
        return self.energy_status()

    def reserve_energy(self, key: str, role: str, model: str, cap: int, recovery: bool = False) -> None:
        if cap <= 0:
            raise MantleError("Reservation cap must be positive")
        with self.ticker._conn() as conn:
            existing = conn.execute("SELECT status FROM energy_ledger WHERE key=?", (key,)).fetchone()
            if existing:
                raise MantleError(f"Duplicate energy reservation key: {key}")
        st = self.energy_status()
        avail = st["uncommitted"] if recovery else st["ordinary_available"]
        if cap > avail:
            raise MantleError(f"Insufficient energy for {key}: requested={cap} > available={avail}")
        with self.ticker._conn() as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO energy_ledger(key, role, model, reserved, settled, input_tokens, output_tokens, status, recovery, updated_at)
                    VALUES (?, ?, ?, ?, 0, 0, 0, 'reserved', ?, ?)
                    """,
                    (key, role, model, cap, 1 if recovery else 0, time.time()),
                )

    def settle_energy(self, key: str, in_tokens: int, out_tokens: int, *, uncertain: bool = False) -> dict[str, Any]:
        used = int(in_tokens) + int(out_tokens)
        with self.ticker._conn() as conn:
            row = conn.execute("SELECT * FROM energy_ledger WHERE key=?", (key,)).fetchone()
            if not row:
                raise MantleError(f"Unknown energy reservation key: {key}")
            if row["status"] == "settled":
                if int(row["settled"]) != used:
                    raise MantleError(f"Conflicting duplicate settlement for {key}: {used} != {row['settled']}")
                return {"key": key, "settled": int(row["settled"]), "dedup": True}
            reserved = int(row["reserved"])
            if uncertain:
                with conn:
                    conn.execute(
                        "UPDATE energy_ledger SET status='uncertain', updated_at=? WHERE key=?",
                        (time.time(), key),
                    )
                return {"key": key, "status": "uncertain", "reserved_held": reserved}
            if used < 0 or used > reserved:
                raise MantleError(f"Token usage {used} outside reservation [0, {reserved}]")
            with conn:
                conn.execute(
                    """
                    UPDATE energy_ledger
                    SET settled=?, input_tokens=?, output_tokens=?, status='settled', updated_at=?
                    WHERE key=?
                    """,
                    (used, in_tokens, out_tokens, time.time(), key),
                )
        return {"key": key, "settled": used, "released": reserved - used, "dedup": False}

    # ------------------------------------------------------------------
    # Install, Discovery & Innervation
    # ------------------------------------------------------------------

    def _compute_dep_fingerprint(self) -> str:
        """Hash dependency manifests & .venv presence that bind this AppAI to its NEST."""
        parts: list[Any] = []
        for rel in ("pyproject.toml", "uv.lock", "requirements.txt"):
            p = self.nest / rel
            parts.append((rel, file_sha256(p) if p.is_file() else None))
        parts.append(("has_venv", (self.nest / ".venv").is_dir() or (self.nest / "venv").is_dir()))
        return sha256(canonical_bytes(parts)).hexdigest()[:16]

    def nest_status(self) -> dict[str, Any]:
        """Return NEST-binding status (AppAI is bound to its install directory due to dependencies)."""
        if not self.ticker.db_path.is_file():
            return {"bound": False, "status": "UNINSTALLED", "current_path": str(self.nest)}
        bound_path = self.ticker.get_meta("bound_nest_path", "")
        cur_path = str(self.nest.resolve())
        dep_fp = self._compute_dep_fingerprint()
        saved_fp = self.ticker.get_meta("nest_dep_fingerprint", "")
        if not bound_path:
            return {"bound": False, "status": "UNBOUND", "current_path": cur_path}
        path_match = (bound_path == cur_path)
        deps_match = (saved_fp == dep_fp) if saved_fp else True
        status = "BOUND_OK" if (path_match and deps_match) else ("RELOCATED_HOLD" if not path_match else "DEPS_CHANGED_REVIEW")
        return {
            "bound": True,
            "status": status,
            "bound_path": bound_path,
            "current_path": cur_path,
            "path_match": path_match,
            "deps_match": deps_match,
            "dependency_fingerprint": dep_fp,
        }

    def verify_nest_binding(self) -> dict[str, Any]:
        """Enforce NEST-binding: relocated .mantle state cannot run host/personal ops without requalify-nest."""
        st = self.nest_status()
        if st.get("bound") and not st.get("path_match"):
            raise MantleError(
                f"AppAI is bound to its original NEST ({st['bound_path']}) due to dependencies; "
                f"relocated execution at {st['current_path']} is held. Run requalify-nest or dispatch a Diplomatic Engram."
            )
        return st

    def requalify_nest(self, isolated_home: Path | None = None) -> dict[str, Any]:
        """Re-discover, re-challenge, and re-bind this AppAI after an intentional NEST relocation."""
        self._ensure_installed()
        old_path = self.ticker.get_meta("bound_nest_path", "")
        hmap = discover_nest(self.nest)
        safe_write_private(self.map_path, canonical_bytes(hmap))
        ch = self.challenge(isolated_home=isolated_home)
        if not ch["passed"]:
            raise MantleError(f"Requalification challenge failed in new NEST: {ch}")
        refreshed_map = self._load_map() or hmap
        self.resolve_or_grow_organ("cli_surface", needed=True)
        self.compile_face_procedures(refreshed_map)
        with writer_guard(self.lock_path):
            new_path = str(self.nest.resolve())
            new_fp = self._compute_dep_fingerprint()
            self.ticker.set_meta("bound_nest_path", new_path)
            self.ticker.set_meta("nest_dep_fingerprint", new_fp)
            self.ticker.append_event(
                kind="nest_requalified",
                subject=hmap["project_name"],
                detail=f"Rebound NEST from {old_path} -> {new_path} (deps={new_fp})",
                revision=hmap["host_revision"],
            )
            self._refresh_context_projection()
            return {"requalified": True, "bound_path": new_path, "dependency_fingerprint": new_fp, "challenge": ch}

    def install(self) -> dict[str, Any]:
        with writer_guard(self.lock_path):
            boot = self._ensure_installed()
            # Check NEST binding if already installed before mutating epoch
            if self.ticker.get_meta("bound_nest_path", ""):
                self.verify_nest_binding()
            else:
                self.ticker.set_meta("bound_nest_path", str(self.nest.resolve()))
                self.ticker.set_meta("nest_dep_fingerprint", self._compute_dep_fingerprint())
            epoch = self.ticker.bump_epoch()
            hmap = discover_nest(self.nest, prior_map=self._load_map())
            safe_write_private(self.map_path, canonical_bytes(hmap))
            self.ticker.append_event(
                kind="install",
                subject=hmap["project_name"],
                detail=f"Installed Heart {HEART_VERSION} (S={hmap['S_count']}, M={hmap['M_count']}, G={hmap['G_count']})",
                revision=hmap["host_revision"],
                expected_epoch=epoch,
            )
            ctx = self._refresh_context_projection()
            return {
                "ok": True,
                "mode": ctx["phase"],
                "scope": str(self.nest),
                "revision": hmap["host_revision"],
                "brain_pin": boot["brain"]["digest"],
                "contracts": boot["contracts"],
                "site_counts": ctx["site_counts"],
                "nest_binding": self.nest_status(),
                "gaps": hmap["gaps"][:8],
            }

    def brief(self) -> dict[str, Any]:
        """Reconstruct local views without importing host application code."""
        if not self.ticker.db_path.is_file():
            return {
                "installed": False,
                "nest": str(self.nest),
                "phase": "UNINSTALLED",
                "next": "Run install or autonomize",
            }
        self.ticker.verify_integrity()
        ctx = self._refresh_context_projection()
        duties = self.ticker.open_duties()
        return {
            "installed": True,
            "nest": str(self.nest),
            "nest_binding": self.nest_status(),
            "phase": ctx["phase"],
            "owner": ctx["owner"],
            "revision": ctx["host_revision"],
            "head_seq": ctx["head_seq"],
            "site_counts": ctx["site_counts"],
            "nerves_attached": ctx["nerves_attached"],
            "open_duties_refs": [{"seq": d["seq"], "subject": d["subject"]} for d in duties[:8]],
            "open_duties_total": len(duties),
            "open_effects": ctx["open_effects"][:8],
            "pressures": ctx["pressures"][:8],
            "energy": ctx["energy"],
            "gaps": ctx["gaps"][:4],
        }

    def discover(self) -> dict[str, Any]:
        with writer_guard(self.lock_path):
            self._ensure_installed()
            prior = self._load_map()
            hmap = discover_nest(self.nest, prior_map=prior)
            safe_write_private(self.map_path, canonical_bytes(hmap))
            self.ticker.append_event(
                kind="discovery",
                subject=hmap["project_name"],
                detail=canonical_json({
                    "S": hmap["S_count"],
                    "M": hmap["M_count"],
                    "G": hmap["G_count"],
                    "invalidated": hmap["selective_invalidation"]["invalidated_files"],
                }),
                revision=hmap["host_revision"],
            )
            self._refresh_context_projection()
            return {
                "project_name": hmap["project_name"],
                "host_revision": hmap["host_revision"],
                "host_python": hmap["host_python"],
                "entrypoints": hmap["entrypoints"],
                "plugin_conventions": hmap["plugin_conventions"],
                "S_count": hmap["S_count"],
                "M_count": hmap["M_count"],
                "G_count": hmap["G_count"],
                "complete_within_scope": hmap["complete_within_scope"],
                "selective_invalidation": hmap["selective_invalidation"],
                "gaps": hmap["gaps"][:12],
            }

    def _nonblocking_host_check(self, hmap: dict[str, Any]) -> tuple[bool, float, str]:
        """Verify GUI, unprovisioned, or workspace-only NESTs without opening blocking windows."""
        t0 = time.perf_counter()
        gui_eps = [ep for ep in hmap.get("entrypoints", []) if ep.get("surface_mode") == "gui"]
        for ep in gui_eps:
            tpath = self.nest / ep["target"]
            if not tpath.is_file():
                return False, round((time.perf_counter() - t0) * 1000, 2), f"Missing GUI target: {ep['target']}"
            if ep.get("runtime") == "python":
                proc = subprocess.run(
                    [sys.executable, "-I", "-m", "py_compile", str(tpath)],
                    capture_output=True, text=True, encoding="utf-8", timeout=15,
                )
                if proc.returncode != 0:
                    return False, round((time.perf_counter() - t0) * 1000, 2), proc.stderr.strip()
        return True, round((time.perf_counter() - t0) * 1000, 2), "Non-blocking integrity verified"

    def _workspace_snapshot(self) -> list[tuple[str, str]]:
        """Capture deterministic SHA-256 snapshot of top-level non-Heart workspace files for parity checks."""
        snap: list[tuple[str, str]] = []
        for item in sorted(self.nest.iterdir(), key=lambda p: p.name.lower())[:100]:
            if item.is_file() and item.name != "Heart.py" and not item.name.startswith("."):
                snap.append((item.name, file_sha256(item)))
        return snap

    def _probe_host_surface(self, hmap: dict[str, Any], sandbox_home: Path) -> dict[str, Any]:
        """Classify and safely probe CLI, GUI, unprovisioned clone, or plain workspace NESTs."""
        eps = hmap.get("entrypoints", [])
        cli_eps = [ep for ep in eps if ep.get("surface_mode", "cli") == "cli"]
        gui_eps = [ep for ep in eps if ep.get("surface_mode") == "gui"]

        if not cli_eps and gui_eps:
            ok, ms, note = self._nonblocking_host_check(hmap)
            return {
                "surface_mode": "gui_passive",
                "cmd": [],
                "returncode": 0 if ok else 1,
                "elapsed_ms": ms,
                "discovered_cli_commands": [],
                "help_excerpt": f"GUI host ({gui_eps[0]['target']}) verified statically without launching window",
                "stderr_excerpt": "" if ok else note,
                "host_cli_verified": False,
            }

        if not cli_eps and not gui_eps:
            return {
                "surface_mode": "workspace_only",
                "cmd": [],
                "returncode": 0,
                "elapsed_ms": 0.0,
                "discovered_cli_commands": [],
                "help_excerpt": "Workspace/document NEST (no host executable present)",
                "stderr_excerpt": "",
                "host_cli_verified": False,
            }

        cmd = resolve_primary_cli_cmd(self.nest, hmap)
        res = run_host_cli(self.nest, cmd, ["--help"], isolated_home=sandbox_home, timeout=25.0)
        parsed_cmds = []
        for line in res["stdout"].splitlines():
            m = re.match(r"^\s{2,6}([a-z][a-z0-9_-]{1,24})\s{2,}", line)
            if m:
                parsed_cmds.append(m.group(1))

        combined_err = f"{res['stderr']}\n{res['stdout']}"
        unprovisioned = (
            res["returncode"] != 0
            and not (self.nest / ".venv").exists()
            and not (self.nest / "venv").exists()
            and not (self.nest / "node_modules").exists()
            and (
                (self.nest / "pyproject.toml").is_file()
                or (self.nest / "requirements.txt").is_file()
                or (self.nest / "package.json").is_file()
            )
            and any(
                tok in combined_err
                for tok in ("ModuleNotFoundError", "ImportError", "No module named", "Cannot find module", "ERR_MODULE_NOT_FOUND")
            )
        )
        if unprovisioned:
            reason = (res["stderr"].strip() or res["stdout"].strip())[:240]
            hmap["cli_unavailable_reason"] = reason
            if not any(g.get("id") == "gap-unprovisioned-deps" for g in hmap.get("gaps", [])):
                hmap.setdefault("gaps", []).append({
                    "id": "gap-unprovisioned-deps",
                    "kind": "unavailable_host_dependencies",
                    "detail": f"Host dependencies not yet installed (.venv/node_modules absent): {reason}",
                })
                hmap["G_count"] = len(hmap["gaps"])
                hmap["complete_within_scope"] = False
            safe_write_private(self.map_path, canonical_bytes(hmap))
            return {
                "surface_mode": "deferred_host_runtime",
                "cmd": cmd,
                "returncode": res["returncode"],
                "elapsed_ms": res["elapsed_ms"],
                "discovered_cli_commands": [],
                "help_excerpt": "",
                "stderr_excerpt": reason,
                "host_cli_verified": False,
            }

        return {
            "surface_mode": "live_cli_4way",
            "cmd": cmd,
            "returncode": res["returncode"],
            "elapsed_ms": res["elapsed_ms"],
            "discovered_cli_commands": parsed_cmds,
            "help_excerpt": res["stdout"][:1200],
            "stderr_excerpt": res["stderr"][:400],
            "host_cli_verified": res["returncode"] == 0,
        }

    def inspect_root(self, isolated_home: Path | None = None) -> dict[str, Any]:
        """Run safe non-blocking root inspection across CLI, GUI, unprovisioned, or workspace NESTs."""
        if not self.map_path.is_file():
            self.discover()
        hmap = self._load_map() or discover_nest(self.nest)
        sandbox_home = isolated_home or (self.mantle_dir / "sandbox_home")
        probe = self._probe_host_surface(hmap, sandbox_home)
        self.ticker.append_event(
            kind="evidence",
            subject="root_help",
            detail=f"mode={probe['surface_mode']} exit={probe['returncode']} cmds={len(probe['discovered_cli_commands'])}",
            revision=hmap["host_revision"],
        )
        return probe

    def connect(self, plugin_home: Path | None = None) -> dict[str, Any]:
        """Attach supported reversible nerves based on discovered host structure."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            hmap = self._load_map() or discover_nest(self.nest)
            safe_write_private(self.map_path, canonical_bytes(hmap))
            nerves = self._load_nerves()
            attached_now: list[dict[str, Any]] = []

            # 1) Plugin ctx v1 nerve (if host exposes plugin.yaml / register_cli_command convention)
            if "plugin_ctx_v1" in hmap.get("plugin_conventions", []):
                target_home = plugin_home or Path(
                    os.environ.get("HERMES_HOME") or (self.mantle_dir / "sandbox_home")
                )
                plugin_dir = target_home / "plugins" / "mantle-nerve"
                plugin_dir.mkdir(parents=True, exist_ok=True)
                safe_write_private(plugin_dir / "plugin.yaml", _PLUGIN_YAML_TEMPLATE.encode("utf-8"))
                init_code = _PLUGIN_INIT_TEMPLATE.replace("__MANTLE_DIR_REPR__", repr(str(self.mantle_dir)))
                safe_write_private(plugin_dir / "__init__.py", init_code.encode("utf-8"))

                # Ensure plugin is enabled in target_home/config.yaml if config.yaml exists or create minimal config
                cfg_path = target_home / "config.yaml"
                cfg_backup_path = self.mantle_dir / "config_yaml.backup"
                had_cfg = cfg_path.is_file()
                if had_cfg and not cfg_backup_path.is_file():
                    safe_write_private(cfg_backup_path, cfg_path.read_bytes())
                cfg_text = cfg_path.read_text(encoding="utf-8") if had_cfg else ""
                if "mantle-nerve" not in cfg_text:
                    if not cfg_text.strip():
                        new_cfg = "plugins:\n  enabled:\n    - mantle-nerve\n"
                    elif re.search(r"(?m)^plugins:\s*$", cfg_text) and re.search(r"(?m)^\s+enabled:\s*\[\s*\]", cfg_text):
                        new_cfg = re.sub(r"(?m)^(\s+enabled:)\s*\[\s*\]", r"\1\n    - mantle-nerve", cfg_text, count=1)
                    elif re.search(r"(?m)^plugins:\s*$", cfg_text) and re.search(r"(?m)^\s+enabled:\s*$", cfg_text):
                        new_cfg = re.sub(r"(?m)^(\s+enabled:\s*)$", r"\1\n    - mantle-nerve", cfg_text, count=1)
                    elif re.search(r"(?m)^plugins:\s*$", cfg_text):
                        new_cfg = re.sub(r"(?m)^(plugins:\s*)$", r"\1\n  enabled:\n    - mantle-nerve", cfg_text, count=1)
                    else:
                        new_cfg = cfg_text.rstrip() + "\nplugins:\n  enabled:\n    - mantle-nerve\n"
                    cfg_path.parent.mkdir(parents=True, exist_ok=True)
                    cfg_path.write_text(new_cfg, encoding="utf-8")

                nerve_rec = {
                    "id": "nerve:plugin_ctx_v1:mantle-nerve",
                    "kind": "plugin_ctx_v1",
                    "plugin_dir": str(plugin_dir),
                    "target_home": str(target_home),
                    "had_config_before": had_cfg,
                    "config_backup": str(cfg_backup_path) if had_cfg else "",
                    "revision": hmap["host_revision"],
                }
                nerves["plugin_installs"] = [
                    p for p in nerves.get("plugin_installs", []) if p.get("id") != nerve_rec["id"]
                ] + [nerve_rec]
                nerves["attached"] = [
                    a for a in nerves.get("attached", []) if a.get("id") != nerve_rec["id"]
                ] + [nerve_rec]
                attached_now.append(nerve_rec)

            # 2) Managed console CLI nerve for primary runnable CLI entrypoint
            cli_eps = [ep for ep in hmap.get("entrypoints", []) if ep.get("surface_mode", "cli") == "cli"]
            if cli_eps and not hmap.get("cli_unavailable_reason"):
                cli_rec = {
                    "id": "nerve:cli_console:primary",
                    "kind": "cli_console",
                    "cmd": resolve_primary_cli_cmd(self.nest, hmap),
                    "revision": hmap["host_revision"],
                }
                nerves["attached"] = [
                    a for a in nerves.get("attached", []) if a.get("id") != cli_rec["id"]
                ] + [cli_rec]
                attached_now.append(cli_rec)

            # 3) Reversible workspace/file-surface nerve for GUI, deferred-runtime, or document NESTs
            if not attached_now:
                ws_rec = {
                    "id": "nerve:workspace_fs:nest",
                    "kind": "workspace_fs",
                    "path": str(self.nest),
                    "revision": hmap["host_revision"],
                }
                nerves["attached"] = [
                    a for a in nerves.get("attached", []) if a.get("id") != ws_rec["id"]
                ] + [ws_rec]
                attached_now.append(ws_rec)

            self._save_nerves(nerves)
            self.ticker.append_event(
                kind="nerve",
                subject="connect",
                detail=canonical_json({"attached_ids": [a["id"] for a in attached_now]}),
                revision=hmap["host_revision"],
            )
            self._refresh_context_projection()
            return {"attached": attached_now, "total_attached": len(nerves["attached"])}

    def detach(self) -> dict[str, Any]:
        """Cleanly remove attached nerves and restore prior host config."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            nerves = self._load_nerves()
            removed: list[str] = []
            for pinfo in nerves.get("plugin_installs", []):
                pdir = Path(pinfo["plugin_dir"])
                if pdir.exists():
                    shutil.rmtree(pdir)
                thome = Path(pinfo["target_home"])
                cfg_path = thome / "config.yaml"
                if pinfo.get("had_config_before") and pinfo.get("config_backup") and Path(pinfo["config_backup"]).is_file():
                    cfg_path.write_bytes(Path(pinfo["config_backup"]).read_bytes())
                elif not pinfo.get("had_config_before") and cfg_path.is_file():
                    cfg_path.unlink()
                removed.append(pinfo["id"])
            for a in nerves.get("attached", []):
                if a["id"] not in removed:
                    removed.append(a["id"])
            self._save_nerves({"attached": [], "plugin_installs": []})
            self.ticker.append_event(
                kind="nerve",
                subject="detach",
                detail=canonical_json({"removed": removed}),
            )
            self._refresh_context_projection()
            return {"removed": removed, "total_attached": 0}

    def ingest_sensory_queue(self) -> int:
        """Drain bounded plugin/CLI sensory queue into the authoritative Ticker."""
        if not self.queue_path.is_file():
            return 0
        lines = self.queue_path.read_text(encoding="utf-8", errors="replace").splitlines()
        if not lines:
            return 0
        self.queue_path.write_text("", encoding="utf-8")
        count = 0
        for line in lines[:200]:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                self.ticker.append_event(
                    stream="sensory",
                    kind="sensory",
                    subject=str(rec.get("kind", "unknown")),
                    detail=canonical_json(rec.get("payload", {})),
                    event_time=float(rec.get("ts", time.time())),
                )
                count += 1
            except Exception:
                continue
        if len(lines) > 200:
            self.ticker.append_event(
                kind="fault",
                subject="sensory_queue",
                detail=f"Queue overflow: dropped {len(lines) - 200} events",
            )
        return count

    # ------------------------------------------------------------------
    # Managed Execution & 5-Step Effect Protocol
    # ------------------------------------------------------------------

    def app(
        self,
        args: list[str],
        *,
        isolated_home: Path | None = None,
        expected_receiver_file: Path | None = None,
        expected_bytes: bytes | None = None,
        simulate_interrupt: str = "",
    ) -> dict[str, Any]:
        """Execute a host command through the 5-step Effect Protocol."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            self.verify_nest_binding()
            hmap = self._load_map() or discover_nest(self.nest)
            cmd = resolve_primary_cli_cmd(self.nest, hmap)
            intent_id = f"intent-{uuid.uuid4().hex[:12]}"
            epoch = int(self.ticker.get_meta("writer_epoch", "1"))
            ev = self.ticker.append_event(
                kind="effect_intent",
                subject=args[0] if args else "app",
                detail=canonical_json({"intent_id": intent_id, "args": args}),
                revision=hmap["host_revision"],
                expected_epoch=epoch,
            )
            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO effects(
                            intent_id, event_seq, target, revision, grant_ref,
                            expected_consequence, reservation, attempt_id, actual_cost,
                            state, receipt_json, updated_at
                        ) VALUES (?, ?, ?, ?, 'host-cli-grant', ?, 0, ?, 0, 'prepared', '{}', ?)
                        """,
                        (
                            intent_id, ev["seq"], " ".join(args), hmap["host_revision"],
                            "exit==0", f"att-{intent_id}", time.time(),
                        ),
                    )
            if simulate_interrupt == "before_dispatch":
                return {"intent_id": intent_id, "state": "prepared", "dispatched": False}

            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        "UPDATE effects SET state='dispatched', updated_at=? WHERE intent_id=?",
                        (time.time(), intent_id),
                    )
            res = run_host_cli(self.nest, cmd, args, isolated_home=isolated_home)
            if simulate_interrupt == "after_dispatch":
                return {"intent_id": intent_id, "state": "dispatched", "dispatched": True, "settled": False}

            receiver_status = "not_checked"
            if expected_receiver_file is not None:
                if not expected_receiver_file.is_file():
                    receiver_status = "unknown"
                else:
                    actual_b = expected_receiver_file.read_bytes()
                    receiver_status = (
                        "agree" if expected_bytes is None or actual_b == expected_bytes else "conflict"
                    )
            final_state = "settled" if (res["returncode"] == 0 and receiver_status in ("not_checked", "agree")) else "uncertain"
            receipt = {
                "returncode": res["returncode"],
                "elapsed_ms": res["elapsed_ms"],
                "receiver_status": receiver_status,
            }
            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        "UPDATE effects SET state=?, receipt_json=?, updated_at=? WHERE intent_id=?",
                        (final_state, canonical_json(receipt), time.time(), intent_id),
                    )
            self.ingest_sensory_queue()
            return {
                "intent_id": intent_id,
                "state": final_state,
                "returncode": res["returncode"],
                "stdout": res["stdout"],
                "stderr": res["stderr"],
                "elapsed_ms": res["elapsed_ms"],
                "receiver_status": receiver_status,
            }

    # ------------------------------------------------------------------
    # Challenge, Face, Pain/Curiosity, Prediction, Birth, Beat
    # ------------------------------------------------------------------

    def challenge(self, isolated_home: Path | None = None) -> dict[str, Any]:
        """Run 4-way automated host challenge across live CLI, GUI-passive, deferred, or workspace NESTs."""
        self._ensure_installed()
        if not self.map_path.is_file():
            self.discover()
        hmap = self._load_map() or discover_nest(self.nest)
        sandbox_home = isolated_home or (self.mantle_dir / "challenge_home")
        probe = self._probe_host_surface(hmap, sandbox_home)
        smode = probe["surface_mode"]

        was_attached = bool(self._load_nerves().get("attached"))
        if was_attached:
            self.detach()

        if smode != "live_cli_4way":
            snap_base = self._workspace_snapshot()
            base_ok, _, _ = self._nonblocking_host_check(hmap)
            conn_res = self.connect(plugin_home=sandbox_home)
            att_ok, _, _ = self._nonblocking_host_check(hmap)
            old_fault = os.environ.get("MANTLE_NERVE_FAULT")
            os.environ["MANTLE_NERVE_FAULT"] = "1"
            try:
                fault_ok, _, _ = self._nonblocking_host_check(hmap)
            finally:
                if old_fault is None:
                    os.environ.pop("MANTLE_NERVE_FAULT", None)
                else:
                    os.environ["MANTLE_NERVE_FAULT"] = old_fault
            self.detach()
            snap_det = self._workspace_snapshot()
            det_ok, _, _ = self._nonblocking_host_check(hmap)
            if was_attached:
                self.connect(plugin_home=sandbox_home)
            detached_parity = (snap_base == snap_det) and (base_ok == det_ok)
            passed = bool(base_ok and att_ok and fault_ok and detached_parity)
            verdict = {
                "passed": passed,
                "challenge_mode": smode,
                "host_cli_verified": False,
                "baseline_exit": 0 if base_ok else 1,
                "attached_exit": 0 if att_ok else 1,
                "invalid_flag_baseline_exit": 0,
                "invalid_flag_attached_exit": 0,
                "faulted_observer_exit": 0 if fault_ok else 1,
                "detached_parity": detached_parity,
                "attached_count": len(conn_res.get("attached", [])),
            }
            self.ticker.append_event(
                kind="claim",
                subject="host_challenge",
                detail=canonical_json(verdict),
                revision=hmap["host_revision"],
            )
            return verdict

        cmd = resolve_primary_cli_cmd(self.nest, hmap)
        base_help = run_host_cli(self.nest, cmd, ["--help"], isolated_home=sandbox_home)
        base_bad = run_host_cli(self.nest, cmd, ["--nonexistent-mantle-flag-xyz"], isolated_home=sandbox_home)

        # 2. Attached run
        conn_res = self.connect(plugin_home=sandbox_home)
        att_help = run_host_cli(self.nest, cmd, ["--help"], isolated_home=sandbox_home)
        att_bad = run_host_cli(self.nest, cmd, ["--nonexistent-mantle-flag-xyz"], isolated_home=sandbox_home)

        # 3. Faulted nerve run (env triggers observer fault inside mantle-nerve; host must survive!)
        old_fault = os.environ.get("MANTLE_NERVE_FAULT")
        os.environ["MANTLE_NERVE_FAULT"] = "1"
        try:
            fault_help = run_host_cli(self.nest, cmd, ["--help"], isolated_home=sandbox_home)
        finally:
            if old_fault is None:
                os.environ.pop("MANTLE_NERVE_FAULT", None)
            else:
                os.environ["MANTLE_NERVE_FAULT"] = old_fault

        # 4. Detached parity
        self.detach()
        det_help = run_host_cli(self.nest, cmd, ["--help"], isolated_home=sandbox_home)

        if was_attached:
            self.connect(plugin_home=sandbox_home)

        baseline_ok = base_help["returncode"] == 0
        attached_parity = (att_help["returncode"] == base_help["returncode"]) and (att_bad["returncode"] == base_bad["returncode"])
        fault_isolated = fault_help["returncode"] == base_help["returncode"]
        detached_parity = det_help["returncode"] == base_help["returncode"] and det_help["stdout"] == base_help["stdout"]

        passed = baseline_ok and attached_parity and fault_isolated and detached_parity
        verdict = {
            "passed": passed,
            "challenge_mode": "live_cli_4way",
            "host_cli_verified": passed,
            "baseline_exit": base_help["returncode"],
            "attached_exit": att_help["returncode"],
            "invalid_flag_baseline_exit": base_bad["returncode"],
            "invalid_flag_attached_exit": att_bad["returncode"],
            "faulted_observer_exit": fault_help["returncode"],
            "detached_parity": detached_parity,
            "attached_count": len(conn_res.get("attached", [])),
        }
        self.ticker.append_event(
            kind="claim",
            subject="host_challenge",
            detail=canonical_json(verdict),
            revision=hmap["host_revision"],
        )
        return verdict

    def record_pressure(self, pid: str, kind: str, source: str, severity: int, relief_condition: str, event_id: str) -> dict[str, Any]:
        """Accumulate Pain or Curiosity pressure with threshold & deduplication."""
        sev = max(1, min(10, int(severity)))
        with self.ticker._conn() as conn:
            row = conn.execute("SELECT * FROM pressures WHERE id=?", (pid,)).fetchone()
            if row:
                ev_ids = json.loads(row["event_ids"])
                if event_id in ev_ids:
                    return {
                        "id": pid,
                        "pressure": int(row["pressure"]),
                        "dedup": True,
                        "early_wake": False,
                        "self_reflection_eligible": False,
                    }
                ev_ids.append(event_id)
                new_p = min(10, int(row["pressure"]) + sev)
                handled_at = int(row["handled_at_pressure"])
                with conn:
                    conn.execute(
                        "UPDATE pressures SET pressure=?, last_observed=?, event_ids=?, status='open' WHERE id=?",
                        (new_p, time.time(), canonical_json(ev_ids), pid),
                    )
            else:
                new_p = sev
                handled_at = -1
                with conn:
                    conn.execute(
                        """
                        INSERT INTO pressures(id, kind, source, severity, pressure, last_observed, event_ids, relief_condition, handled_at_pressure, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, -1, 'open')
                        """,
                        (pid, kind, source, sev, new_p, time.time(), canonical_json([event_id]), relief_condition),
                    )
        early_wake = (kind == "pain" and new_p >= 8 and handled_at < new_p)
        refl = (kind == "curiosity" and new_p >= 4 and handled_at < new_p)
        return {
            "id": pid,
            "pressure": new_p,
            "dedup": False,
            "early_wake": early_wake,
            "self_reflection_eligible": refl,
        }

    def relieve_pressure(self, pid: str, evidence_note: str) -> dict[str, Any]:
        with self.ticker._conn() as conn:
            with conn:
                conn.execute(
                    "UPDATE pressures SET pressure=0, status='relieved', handled_at_pressure=0 WHERE id=?",
                    (pid,),
                )
        self.ticker.append_event(kind="relief", subject=pid, detail=evidence_note)
        return {"id": pid, "status": "relieved"}

    def add_prediction(self, pred_id: str, signal: str, predicted_value: str, assumptions: str, due_at: float) -> dict[str, Any]:
        with self.ticker._conn() as conn:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO predictions(id, signal, predicted_value, assumptions, evidence_refs, due_at, created_at, actual_value, intervention_note, status)
                    VALUES (?, ?, ?, ?, '[]', ?, ?, '', '', 'pending')
                    """,
                    (pred_id, signal, predicted_value, assumptions, float(due_at), time.time()),
                )
        return {"id": pred_id, "signal": signal, "due_at": due_at, "status": "pending"}

    def score_prediction(self, pred_id: str, actual_value: Any, *, baseline_value: Any = None, intervention_note: str = "") -> dict[str, Any]:
        with self.ticker._conn() as conn:
            row = conn.execute("SELECT * FROM predictions WHERE id=?", (pred_id,)).fetchone()
            if not row:
                raise MantleError(f"Unknown prediction {pred_id}")
            if actual_value is None:
                status = "unknown"
                error_flag = None
            else:
                status = "matched" if str(actual_value) == str(row["predicted_value"]) else "mismatched"
                error_flag = (status == "mismatched")
            with conn:
                conn.execute(
                    "UPDATE predictions SET actual_value=?, intervention_note=?, status=? WHERE id=?",
                    ("" if actual_value is None else str(actual_value), intervention_note, status, pred_id),
                )
        return {
            "id": pred_id,
            "predicted": row["predicted_value"],
            "actual": actual_value,
            "baseline": baseline_value,
            "deviation_from_baseline": (None if actual_value is None or baseline_value is None else actual_value != baseline_value),
            "prediction_error": error_flag,
            "intervention_note": intervention_note,
            "status": status,
        }

    def compile_face_procedures(self, hmap: dict[str, Any]) -> list[dict[str, Any]]:
        """Build shared Face procedures (explain, demonstrate, perform) from discovered workflows."""
        cli_eps = [ep for ep in hmap.get("entrypoints", []) if ep.get("surface_mode", "cli") == "cli"]
        has_live_cli = bool(cli_eps) and not hmap.get("cli_unavailable_reason")
        cmd = resolve_primary_cli_cmd(self.nest, hmap) if has_live_cli else []
        procs = []
        ep_names = [ep["name"] for ep in hmap.get("entrypoints", [])]
        primary = ep_names[0] if ep_names else hmap.get("project_name", "host")
        if has_live_cli:
            procs.append({
                "name": "help_surface",
                "title": f"Inspect {primary} CLI help surface",
                "action_kind": "cli",
                "prerequisites": ["Trusted NEST installation", "Isolated sandbox HOME for probing"],
                "visible_cues": ["Exit code 0", "Usage and subcommand listing on stdout"],
                "actions": [{"cli_args": ["--help"]}],
                "expected_effect": "Stdout documents available commands without mutating state",
                "stop_condition": "Nonzero exit or timeout > 25s",
                "cmd_prefix": cmd,
            })
            discovered_subs = []
            for s in hmap.get("sites", []):
                if s.get("kind") == "cli_subcommand" and s.get("name") not in discovered_subs:
                    discovered_subs.append(s["name"])
            for sub in discovered_subs[:3]:
                procs.append({
                    "name": f"subcommand_{sub}",
                    "title": f"Invoke {primary} {sub} help",
                    "action_kind": "cli",
                    "prerequisites": ["Primary entrypoint verified"],
                    "visible_cues": [f"Help text for '{sub}' printed cleanly"],
                    "actions": [{"cli_args": [sub, "--help"]}],
                    "expected_effect": f"Subcommand '{sub}' usage surface verified",
                    "stop_condition": "Nonzero exit or missing subcommand",
                    "cmd_prefix": cmd,
                })
        else:
            procs.append({
                "name": "workspace_surface",
                "title": f"Verify {primary} non-blocking workspace & surface integrity",
                "action_kind": "workspace_verify",
                "prerequisites": ["Trusted NEST installation"],
                "visible_cues": ["Static surface compile/read check passes", "Drop-note Startle Reflex active"],
                "actions": [{"verify_mode": "nonblocking_integrity"}],
                "expected_effect": "Workspace files and GUI/deferred targets verified without blocking windows",
                "stop_condition": "Syntax error or missing target file",
                "cmd_prefix": [],
            })
        safe_write_private(self.procedures_path, canonical_bytes(procs))
        md_lines = [
            f"# MantleOS Shared Face — {hmap.get('project_name', self.nest.name)}",
            "",
            f"- Revision: `{hmap.get('host_revision')}`",
            f"- Phase: `{self.phase()}`",
            f"- Sites Mapped: `M={hmap.get('M_count', 0)} / S={hmap.get('S_count', 0)}` (Gaps: `{hmap.get('G_count', 0)}`)",
            "",
            "## Shared Procedures (Explain · Demonstrate · Perform)",
            "",
        ]
        for p in procs:
            md_lines.append(f"### `{p['name']}` — {p['title']}")
            md_lines.append(f"- Prerequisites: {', '.join(p['prerequisites'])}")
            md_lines.append(f"- Actions: `{canonical_json(p['actions'])}`")
            md_lines.append(f"- Expected effect: {p['expected_effect']}")
            md_lines.append(f"- Stop condition: {p['stop_condition']}")
            md_lines.append("")
        safe_write_private(self.face_path, "\n".join(md_lines).encode("utf-8"))
        return procs

    def face_action(self, mode: str, task_name: str = "help_surface", isolated_home: Path | None = None) -> dict[str, Any]:
        """Explain, demonstrate visibly, or perform a shared Face procedure."""
        if not self.procedures_path.is_file():
            hmap = self._load_map() or self.discover()
            procs = self.compile_face_procedures(hmap)
        else:
            procs = json.loads(self.procedures_path.read_text(encoding="utf-8"))
        proc = next((p for p in procs if p["name"] == task_name), procs[0])
        if mode == "explain":
            return {"mode": "explain", "procedure": proc}
        if proc.get("action_kind") == "workspace_verify":
            hmap = self._load_map() or discover_nest(self.nest)
            ok, ms, note = self._nonblocking_host_check(hmap)
            intent_id = f"intent-{uuid.uuid4().hex[:12]}"
            rc = 0 if ok else 1
            fstate = "settled" if ok else "uncertain"
            with writer_guard(self.lock_path):
                ev = self.ticker.append_event(
                    kind="effect_intent",
                    subject=proc["name"],
                    detail=canonical_json({"intent_id": intent_id, "mode": mode, "verify": "nonblocking_integrity"}),
                    revision=hmap["host_revision"],
                )
                with self.ticker._conn() as conn:
                    with conn:
                        conn.execute(
                            """
                            INSERT INTO effects(
                                intent_id, event_seq, target, revision, grant_ref,
                                expected_consequence, reservation, attempt_id, actual_cost,
                                state, receipt_json, updated_at
                            ) VALUES (?, ?, ?, ?, 'workspace-verify-grant', 'integrity_ok', 0, ?, 0, ?, ?, ?)
                            """,
                            (
                                intent_id, ev["seq"], proc["name"], hmap["host_revision"],
                                f"att-{intent_id}", fstate,
                                canonical_json({"returncode": rc, "elapsed_ms": ms, "note": note}),
                                time.time(),
                            ),
                        )
            if mode == "demonstrate":
                return {
                    "mode": "demonstrate",
                    "task": proc["name"],
                    "visible_steps": ["Verify non-blocking surface & workspace integrity", note],
                    "human_control_preserved": True,
                    "stdout_excerpt": note,
                    "returncode": rc,
                }
            if mode == "perform":
                return {
                    "mode": "perform",
                    "task": proc["name"],
                    "intent_id": intent_id,
                    "state": fstate,
                    "returncode": rc,
                }
        args = proc["actions"][0]["cli_args"]
        if mode == "demonstrate":
            res = self.app(args, isolated_home=isolated_home or (self.mantle_dir / "sandbox_home"))
            return {
                "mode": "demonstrate",
                "task": proc["name"],
                "visible_steps": [f"Run {' '.join(args)}", f"Observe exit={res['returncode']}"],
                "human_control_preserved": True,
                "stdout_excerpt": res["stdout"][:600],
                "returncode": res["returncode"],
            }
        if mode == "perform":
            res = self.app(args, isolated_home=isolated_home or (self.mantle_dir / "sandbox_home"))
            return {
                "mode": "perform",
                "task": proc["name"],
                "intent_id": res["intent_id"],
                "state": res["state"],
                "returncode": res["returncode"],
            }
        raise MantleError(f"Unknown face mode: {mode}")

    def qualify(self) -> dict[str, Any]:
        """Verify all qualification obligations before personal activation (Birth)."""
        boot = self._ensure_installed()
        hmap = self._load_map() or self.discover()
        with self.ticker._conn() as conn:
            open_effects = conn.execute("SELECT count(*) FROM effects WHERE state!='settled'").fetchone()[0]
            ch_row = conn.execute(
                "SELECT detail FROM events WHERE kind='claim' AND subject='host_challenge' ORDER BY seq DESC LIMIT 1"
            ).fetchone()
        ch_ok = False
        if ch_row:
            ch_ok = bool(json.loads(ch_row["detail"]).get("passed"))
        qualified = bool(
            boot["contracts"]["verified"]
            and boot["brain"]["digest"] == BRAIN_PIN
            and hmap["S_count"] > 0
            and open_effects == 0
            and ch_ok
        )
        return {
            "qualified": qualified,
            "brain_verified": boot["brain"]["digest"] == BRAIN_PIN,
            "sites_mapped": hmap["M_count"],
            "open_effects": int(open_effects),
            "challenge_passed": ch_ok,
        }

    def activate(
        self,
        *,
        owner: str,
        persona: str,
        passphrase: str | None = None,
        local_custody: bool = False,
        birth_id: str | None = None,
        lineage_parent: str = "",
        simulate_key_interrupt: bool = False,
        simulate_commit_interrupt: bool = False,
        force_unqualified: bool = False,
    ) -> dict[str, Any]:
        """Perform atomic personal activation (Birth) establishing immutable PRIMER + Body Key."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            self.verify_nest_binding()
            existing = self._identity_row()
            primer = f"IDENTITY:{owner}\nPERSONA:{persona}\nLAWS:L1-L6_IMMUTABLE"
            if existing:
                if existing["owner"] != owner or existing["persona"] != persona or existing["primer"] != primer:
                    raise MantleError("Immutable identity/PRIMER already committed; cannot alter Persona or re-birth")
                # Verify key custody is still accessible
                self.custody.load_body_key(passphrase=passphrase)
                return {
                    "activated": True,
                    "birth_id": existing["birth_id"],
                    "owner": existing["owner"],
                    "handle_id": existing["handle_id"],
                    "reconciled_existing": True,
                }

            if not force_unqualified:
                q = self.qualify()
                if not q["qualified"]:
                    raise MantleError(f"Qualification gate failed before birth: {q}")

            # Reuse persisted birth_intent if resuming an interrupted birth
            if self.custody.birth_intent_path.is_file():
                intent = json.loads(self.custody.birth_intent_path.read_text(encoding="utf-8"))
                bid = intent["birth_id"]
                if intent["owner"] != owner or intent["persona"] != persona:
                    raise MantleError("Pending birth intent belongs to a different owner/persona")
            else:
                bid = birth_id or f"birth-{uuid.uuid4().hex[:12]}"
                safe_write_private(
                    self.custody.birth_intent_path,
                    canonical_bytes({"birth_id": bid, "owner": owner, "persona": persona}),
                )

            key_info = self.custody.create_or_reconcile_key(
                bid,
                passphrase=passphrase,
                local_custody=local_custody,
                simulate_interrupt=simulate_key_interrupt,
            )

            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO identity(singleton, birth_id, owner, persona, primer, handle_id, lineage_parent, activated_at)
                        VALUES (1, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (bid, owner, persona, primer, key_info["handle_id"], lineage_parent, time.time()),
                    )
                    if simulate_commit_interrupt:
                        raise MantleError("Simulated interruption before identity publication")

            if self.custody.birth_intent_path.is_file():
                self.custody.birth_intent_path.unlink()

            self.ticker.append_event(
                stream="personal",
                kind="birth",
                subject=owner,
                detail=f"Activated AppAI birth_id={bid} handle={key_info['handle_id']}",
            )
            self._refresh_context_projection()
            return {
                "activated": True,
                "birth_id": bid,
                "owner": owner,
                "handle_id": key_info["handle_id"],
                "reconciled_key": key_info["reconciled"],
            }

    def beat(self, cause: str = "natural", now_ts: float | None = None) -> dict[str, Any]:
        """Execute one deterministic Heartbeat in strict blueprint order."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            self.verify_nest_binding()
            now = float(now_ts if now_ts is not None else time.time())
            origin = float(self.ticker.get_meta("natural_origin", str(int(now))))
            last_nat = float(self.ticker.get_meta("last_natural_beat", "0"))
            ingested = self.ingest_sensory_queue()

            # Detect suspended missed natural intervals without fabricating history
            missed_intervals = 0
            if last_nat > 0 and now - last_nat > NATURAL_CADENCE_SEC * 1.5:
                missed_intervals = int((now - last_nat) // NATURAL_CADENCE_SEC) - 1
                if missed_intervals > 0:
                    self.ticker.append_event(
                        kind="gap",
                        subject="clock_suspension",
                        detail=f"Missed {missed_intervals} natural interval(s); marked unavailable",
                    )

            # Natural target stays anchored to origin + k*600 regardless of early Pain wakes
            next_natural = origin + (((int(now - origin) // NATURAL_CADENCE_SEC) + 1) * NATURAL_CADENCE_SEC)
            if cause == "natural":
                self.ticker.set_meta("last_natural_beat", str(now))

            with self.ticker._conn() as conn:
                due_preds = [
                    dict(r) for r in conn.execute("SELECT * FROM predictions WHERE status='pending' AND due_at<=?", (now,)).fetchall()
                ]
                open_pressures = [
                    dict(r) for r in conn.execute("SELECT * FROM pressures WHERE status='open' ORDER BY pressure DESC").fetchall()
                ]

            prev_cut = int(self.ticker.get_meta("last_wake_cut", "0"))
            head_seq, _ = self.ticker.head()
            ident = self._identity_row()
            view = self.ticker.project_view(
                question="beat status",
                primer=ident["primer"] if ident else None,
                previous_cut=prev_cut,
                cut=head_seq,
                budget=4096,
            )
            self.ticker.set_meta("last_wake_cut", str(head_seq))
            ev = self.ticker.append_event(
                kind="beat",
                subject=cause,
                detail=canonical_json({
                    "ingested": ingested,
                    "missed_intervals": missed_intervals,
                    "due_predictions": len(due_preds),
                    "open_pressures": len(open_pressures),
                    "next_natural": next_natural,
                }),
            )
            ctx = self._refresh_context_projection()
            return {
                "beat_seq": ev["seq"],
                "cause": cause,
                "phase": ctx["phase"],
                "ingested_sensory": ingested,
                "missed_intervals": missed_intervals,
                "due_predictions": len(due_preds),
                "open_pressures": len(open_pressures),
                "next_natural_target": next_natural,
                "projection_status": view["status"],
            }

    # ------------------------------------------------------------------
    # Model Calls (Tool Interface + Bounded BODY/MIND Broker)
    # ------------------------------------------------------------------

    def handle_tool_request(self, req: dict[str, Any]) -> dict[str, Any]:
        """Execute one read-only TOOLS.json operation (authority always NONE)."""
        if not isinstance(req, dict) or not isinstance(req.get("op"), str):
            raise MantleError("Request must be a JSON object with string 'op'")
        op = req["op"]
        hmap = self._load_map() or {}
        rev = hmap.get("host_revision", "uninstalled")

        if op == "brief":
            if set(req) != {"op"}:
                raise MantleError("Unexpected fields for brief")
            res = self.brief()
        elif op == "find":
            if set(req) != {"op", "term"} or not isinstance(req["term"], str) or not req["term"]:
                raise MantleError("Invalid find request")
            term = req["term"].casefold()
            matches = [
                s for s in hmap.get("sites", [])
                if term in s.get("id", "").casefold() or term in s.get("path", "").casefold() or term in s.get("name", "").casefold()
            ][:12]
            res = {"term": req["term"], "count": len(matches), "matches": matches}
        elif op == "show":
            if set(req) != {"op", "path"} or not isinstance(req["path"], str) or not req["path"]:
                raise MantleError("Invalid show request")
            p = req["path"]
            exact = [s for s in hmap.get("sites", []) if s.get("path") == p or s.get("id") == p or s.get("name") == p]
            res = {"path": p, "found": bool(exact), "sites": exact[:12]}
        elif op == "resolve":
            if set(req) != {"op", "seq"} or type(req["seq"]) is not int or req["seq"] < 1:
                raise MantleError("Invalid resolve request")
            with self.ticker._conn() as conn:
                row = conn.execute(
                    "SELECT seq, stream, kind, subject, revision, permission_class, status, supersedes FROM events WHERE seq=?",
                    (req["seq"],),
                ).fetchone()
            res = dict(row) if row else {"seq": req["seq"], "status": "unknown"}
        elif op == "page":
            allowed = {"op", "cut", "after", "limit"}
            if not set(req).issubset(allowed):
                raise MantleError("Unexpected fields for page")
            cut = int(req.get("cut", 0))
            after = int(req.get("after", 0))
            limit = int(req.get("limit", 10))
            if cut < 0 or after < 0 or not (1 <= limit <= 50):
                raise MantleError("Invalid page bounds")
            res = self.ticker.page_duties(cut=cut, after=after, limit=limit)
        elif op == "fit":
            if set(req) != {"op", "finding", "needed"} or type(req["needed"]) is not bool:
                raise MantleError("Invalid fit request")
            res = {"finding": req["finding"], "needed": req["needed"], "decision": anchor_fit(req["finding"], req["needed"])}
        elif op == "route":
            if set(req) != {"op", "gate", "work", "one", "two"} or type(req["one"]) is not bool or type(req["two"]) is not bool:
                raise MantleError("Invalid route request")
            res = {
                "gate": req["gate"],
                "work": req["work"],
                "decision": anchor_route(req["gate"], req["work"], req["one"], req["two"]),
            }
        elif op == "compare":
            if set(req) != {"op", "expected", "result", "face", "action", "receipt"}:
                raise MantleError("Invalid compare request")
            res = compare_observation(req["expected"], req["result"], req["face"], req["action"], req["receipt"])
        else:
            raise MantleError(f"Unsupported tool op: {op}")

        if self.ticker.db_path.is_file():
            self.ticker.append_event(kind="tool_query", subject=op, detail=f"tool op={op}")
            self._refresh_context_projection()

        out = {"ok": True, "authority": "NONE", "revision": rev, "result": res}
        if len(canonical_bytes(out)) > MAX_TOOL_OUTPUT_BYTES:
            raise MantleError("Tool reply exceeds 32768-byte limit")
        return out

    def prepare_cognitive_packet(
        self,
        *,
        role: str,
        task: str,
        purpose: str,
        evidence: dict[str, Any] | None = None,
        cap: int = HARD_TOKEN_CAP,
        force_developmental: bool = False,
    ) -> tuple[list[Any], str, int]:
        """Build ordered pair cognitive packet enforcing BUILD before birth and PRIMER-first after birth."""
        brain = reconstruct_brain()
        if brain.get(role) != f"{role}_CALL":
            raise MantleError(f"Role {role} unavailable")
        ident = self._identity_row()
        if force_developmental and ident is not None:
            raise MantleError("Active personal AppAI cannot fall back to developmental BUILD mode")
        if ident is None:
            opening = ["BUILD", BUILDER_INSTRUCTIONS]
        else:
            opening = ["PRIMER", ident["primer"]]
        head_seq, _ = self.ticker.head()
        qid = f"q-{uuid.uuid4().hex[:10]}"
        qobj = {
            "id": qid,
            "task": task,
            "purpose": purpose,
            "evidence": evidence or {},
            "view": self.ticker.get_meta("reader_version", "v1-indexed"),
            "cut": head_seq,
            "deadline": int(time.time() + BROKER_DEADLINE_SEC),
            "cap": min(int(cap), HARD_TOKEN_CAP),
        }
        packet = [opening, ["role", role], ["question", qobj]]
        return packet, qid, head_seq

    def validate_and_record_proposal(
        self,
        *,
        role: str,
        qid: str,
        cap: int,
        raw_reply: bytes,
        adapter_id: str,
        packet_bytes: bytes,
        reservation_key: str,
    ) -> dict[str, Any]:
        """Strictly validate broker reply bounds, usage, ID match, and persist as unprivileged proposal."""
        if len(raw_reply.strip()) > MAX_BROKER_REPLY_BYTES:
            self.settle_energy(reservation_key, 0, 0, uncertain=True)
            raise MantleError("Broker reply exceeds 4096 bytes; reservation held uncertain")
        try:
            reply = json.loads(raw_reply.decode("utf-8"))
        except Exception as exc:
            self.settle_energy(reservation_key, 0, 0, uncertain=True)
            raise MantleError(f"Malformed broker JSON; reservation held uncertain: {exc}") from exc

        req_keys = {"id", "proposal", "falsifier", "input", "output"}
        if not isinstance(reply, dict) or set(reply) != req_keys:
            self.settle_energy(reservation_key, 0, 0, uncertain=True)
            raise MantleError("Broker reply keys mismatch; reservation held uncertain")
        if reply["id"] != qid:
            self.settle_energy(reservation_key, 0, 0, uncertain=True)
            raise MantleError(f"Broker reply id mismatch ({reply['id']} != {qid})")
        for field in ("proposal", "falsifier"):
            val = reply[field]
            if not isinstance(val, str) or not (1 <= len(val) <= 800):
                self.settle_energy(reservation_key, 0, 0, uncertain=True)
                raise MantleError(f"Field {field} must be 1..800 chars")
        in_tok, out_tok = reply["input"], reply["output"]
        if type(in_tok) is not int or type(out_tok) is not int or in_tok < 0 or out_tok < 0 or (in_tok + out_tok) > min(cap, HARD_TOKEN_CAP):
            self.settle_energy(reservation_key, 0, 0, uncertain=True)
            raise MantleError("Broker token usage invalid or exceeds cap; reservation held uncertain")

        settlement = self.settle_energy(reservation_key, in_tok, out_tok)
        self._maybe_enqueue_net_outbox(role, packet_bytes)
        ev = self.ticker.append_event(
            kind="proposal",
            subject=role,
            detail=canonical_json({"adapter": adapter_id, "reply": reply, "settlement": settlement}),
        )
        return {"event_seq": ev["seq"], "reply": reply, "settlement": settlement, "authority": "NONE"}

    def invoke_broker(
        self,
        *,
        role: str,
        adapter_path: Path,
        expected_digest: str,
        task: str,
        purpose: str,
        evidence: dict[str, Any] | None = None,
        cap: int = HARD_TOKEN_CAP,
        force_developmental: bool = False,
    ) -> dict[str, Any]:
        """Verify approved broker adapter digest and run one bounded BODY or MIND exchange."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            self.verify_nest_binding()
            apath = adapter_path.resolve()
            if not apath.is_file():
                raise MantleError(f"Adapter not found: {apath}")
            actual = file_sha256(apath)
            if actual.lower() != expected_digest.lower():
                raise MantleError(f"Adapter digest mismatch: {actual} != {expected_digest}")
            packet, qid, _ = self.prepare_cognitive_packet(
                role=role, task=task, purpose=purpose, evidence=evidence, cap=cap, force_developmental=force_developmental
            )
            res_key = f"cog-{qid}"
            self.reserve_energy(res_key, role, apath.name, min(cap, HARD_TOKEN_CAP))
            wire = canonical_bytes(packet)
            try:
                proc = subprocess.run(
                    [sys.executable, "-I", str(apath)],
                    input=wire,
                    capture_output=True,
                    timeout=BROKER_DEADLINE_SEC,
                )
            except subprocess.TimeoutExpired as exc:
                self.settle_energy(res_key, 0, 0, uncertain=True)
                raise MantleError("Broker timed out; reservation held uncertain") from exc

            if proc.returncode != 0:
                self.settle_energy(res_key, 0, 0, uncertain=True)
                raise MantleError(
                    f"Broker failed (exit={proc.returncode}); reservation held uncertain: "
                    f"{proc.stderr.decode('utf-8', errors='replace')[:200]}"
                )
            return self.validate_and_record_proposal(
                role=role,
                qid=qid,
                cap=cap,
                raw_reply=proc.stdout,
                adapter_id=f"{apath.name}@{actual[:12]}",
                packet_bytes=wire,
                reservation_key=res_key,
            )

    # ------------------------------------------------------------------
    # Passive Engrams & Operator Notes
    # ------------------------------------------------------------------

    def record_operator_json(self, json_path: Path) -> dict[str, Any]:
        """Record note, duty, correction, or closed closure from operator JSON file."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            obj = json.loads(json_path.read_text(encoding="utf-8"))
            req = {"id", "subject", "type", "text", "previous"}
            if not isinstance(obj, dict) or not req.issubset(obj):
                raise MantleError(f"Note JSON must contain {sorted(req)}")
            kind = str(obj["type"])
            if kind not in ("note", "duty", "correction", "closed"):
                raise MantleError(f"Unsupported record type: {kind}")
            subj = str(obj["subject"])
            prev = int(obj["previous"])
            with self.ticker._conn() as conn:
                rows = conn.execute(
                    "SELECT seq, kind FROM events WHERE subject=? AND kind IN ('note','duty','correction','closed') ORDER BY seq ASC",
                    (subj,),
                ).fetchall()
                if rows and rows[-1]["kind"] == "closed":
                    raise MantleError(f"Subject {subj!r} is already closed and cannot be reopened")
                latest_seq = int(rows[-1]["seq"]) if rows else 0
                if kind in ("note", "duty") and prev != 0 and not rows:
                    raise MantleError("New subject note/duty requires previous=0")
                if kind in ("correction", "closed") and prev != latest_seq:
                    raise MantleError(f"{kind} requires previous={latest_seq} (got {prev})")
            res = self.ticker.append_event(
                kind=kind,
                subject=subj,
                detail=str(obj["text"]),
                supersedes=prev,
                event_id=str(obj["id"]),
            )
            self._refresh_context_projection()
            return res

    def export_engram(self, seqs: list[int], png_out: Path | None = None) -> dict[str, Any]:
        """Export up to 16 approved note/correction records in unified mantle-engram-v1 (JSON or PNG)."""
        if not seqs or len(seqs) > PASSIVE_ENGRAM_MAX_RECORDS:
            raise MantleError(f"Export requires 1..{PASSIVE_ENGRAM_MAX_RECORDS} sequence numbers")
        self._ensure_installed()
        with self.ticker._conn() as conn:
            records = []
            for s in seqs:
                row = conn.execute("SELECT * FROM events WHERE seq=?", (int(s),)).fetchone()
                if not row or row["kind"] not in ("note", "correction"):
                    raise MantleError(f"Seq {s} is not an exportable note or correction")
                if row["permission_class"] == "sealed":
                    raise MantleError(f"Seq {s} is sealed and cannot be exported")
                records.append({
                    "source_seq": int(row["seq"]),
                    "kind": row["kind"],
                    "subject": row["subject"],
                    "detail": row["detail"],
                    "supersedes": int(row["supersedes"]),
                    "digest": row["record_hash"],
                })
        hmap = self._load_map() or {}
        source_id = hmap.get("project_name", self.nest.name)
        payload = build_engram_container(
            lineage={"engram_id": f"passive-{seqs[0]}", "source_id": source_id, "aligned_with_parent_primer": False},
            tissue={"records": records},
            lease=None,
            observations=[],
            compat_extras={"source_id": source_id, "records": records},
        )
        if png_out is not None:
            png_bytes = encode_engram_png(payload)
            safe_write_private(png_out, png_bytes)
            return {"png": str(png_out), "sha256": sha256(png_bytes).hexdigest(), "count": len(records)}
        return payload

    def admit_engram(self, path: Path, expected_digest: str) -> dict[str, Any]:
        """Admit a digest-approved passive Engram (JSON or PNG mantle-engram-v1 or legacy v1) with zero privilege."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            payload, actual = parse_engram_container(path.read_bytes(), expected_digest=expected_digest, require_unexpired=False)
            records = (payload.get("tissue") or {}).get("records") or payload.get("records") or []
            if not (1 <= len(records) <= PASSIVE_ENGRAM_MAX_RECORDS):
                raise MantleError(f"Engram record count must be 1..{PASSIVE_ENGRAM_MAX_RECORDS}")

            lineage = payload.get("lineage") or {}
            source_id = str(lineage.get("source_id") or payload.get("source_id") or "unknown-source")
            admitted: list[dict[str, Any]] = []
            with self.ticker._conn() as conn:
                for rec in records:
                    s_seq = int(rec["source_seq"])
                    rec_digest = sha256(canonical_bytes({
                        "kind": rec["kind"],
                        "subject": rec["subject"],
                        "detail": rec["detail"],
                        "supersedes": int(rec.get("supersedes", 0)),
                    })).hexdigest()
                    prior = conn.execute(
                        "SELECT local_seq, payload_digest FROM foreign_events WHERE source_id=? AND source_seq=?",
                        (source_id, s_seq),
                    ).fetchone()
                    if prior:
                        if prior["payload_digest"] == rec_digest:
                            admitted.append({"local_seq": int(prior["local_seq"]), "source_seq": s_seq, "status": "duplicate"})
                            continue
                        with conn:
                            conn.execute(
                                "UPDATE foreign_events SET status='conflict_held' WHERE local_seq=?",
                                (prior["local_seq"],),
                            )
                        admitted.append({"local_seq": int(prior["local_seq"]), "source_seq": s_seq, "status": "conflict_held"})
                        continue
                    with conn:
                        cur = conn.execute(
                            """
                            INSERT INTO foreign_events(
                                source_id, source_seq, kind, subject, detail, supersedes_source,
                                payload_digest, batch_digest, admitted_at, status
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'admitted')
                            """,
                            (
                                source_id, s_seq, rec["kind"], rec["subject"], rec["detail"],
                                int(rec.get("supersedes", 0)), rec_digest, actual, time.time(),
                            ),
                        )
                        admitted.append({"local_seq": int(cur.lastrowid), "source_seq": s_seq, "status": "admitted"})
            return {"source_id": source_id, "authority_transferred": "NONE", "results": admitted}

    # ------------------------------------------------------------------
    # Active Engram Pseudopods (§5D) & Rebirth (§5C)
    # ------------------------------------------------------------------

    def pseudopod_create(
        self,
        *,
        target_nest: Path,
        task: str,
        lease_sec: int = 3600,
        budget: int = 400,
        png_out: Path | None = None,
    ) -> dict[str, Any]:
        """Select Tissue and parent PRIMER for an active Engram pseudopod (no Body Key copied)."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            ident = self._identity_row()
            if not ident:
                raise MantleError("Personal activation required before creating a pseudopod projection")
            pid = f"pod-{uuid.uuid4().hex[:10]}"
            self.reserve_energy(f"pod-{pid}", "PSEUDOPOD", "external", budget)
            cut, _ = self.ticker.head()
            expires_at = time.time() + lease_sec
            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO projections(
                            projection_id, source_identity, source_cut, task, scope, primer,
                            grant_active, expires_at, budget_allocated, budget_used, status, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, 0, 'active', ?)
                        """,
                        (pid, ident["birth_id"], cut, task, str(target_nest), ident["primer"], expires_at, budget, time.time()),
                    )
            primer_hash = sha256(ident["primer"].encode("utf-8")).hexdigest()
            bundle = build_engram_container(
                lineage={
                    "engram_id": pid,
                    "parent_birth_id": ident["birth_id"],
                    "owner": ident["owner"],
                    "source_cut": cut,
                    "aligned_with_parent_primer": True,
                    "primer": ident["primer"],
                    "primer_sha256": primer_hash,
                },
                tissue={"records": []},
                lease={
                    "mission": task,
                    "target": str(target_nest),
                    "expires_at": expires_at,
                    "budget_allocated": budget,
                    "budget_used": 0,
                },
                observations=[],
                compat_extras={
                    "projection_id": pid,
                    "source_identity": ident["birth_id"],
                    "owner": ident["owner"],
                    "source_cut": cut,
                    "task": task,
                    "primer": ident["primer"],
                    "budget_allocated": budget,
                },
            )
            out_path = png_out or (self.mantle_dir / f"{pid}.engram.json")
            raw_bytes = encode_engram_png(bundle) if (png_out is not None and png_out.suffix.lower() == ".png") else canonical_bytes(bundle)
            safe_write_private(out_path, raw_bytes)
            return {
                "projection_id": pid,
                "bundle": str(out_path),
                "sha256": sha256(raw_bytes).hexdigest(),
                "source_cut": cut,
                "budget": budget,
            }

    def pseudopod_embody(self, bundle_path: Path, *, bridge_available: bool = True) -> dict[str, Any]:
        """Embody a parent Engram pseudopod in this NEST without creating a second birth/Body Key."""
        if not bridge_available:
            raise MantleError("Engram receiving bridge unavailable; held without bypassing host")
        with writer_guard(self.lock_path):
            self._ensure_installed()
            bundle, _ = parse_engram_container(bundle_path.read_bytes(), require_unexpired=True)
            lineage = bundle.get("lineage") or {}
            lease = bundle.get("lease") or {}
            pid = lineage.get("engram_id") or bundle.get("projection_id") or bundle.get("diplomat_id")
            parent_id = lineage.get("parent_birth_id") or bundle.get("source_identity") or bundle.get("parent_birth_id")
            primer = lineage.get("primer") or bundle.get("primer")
            if not pid or not parent_id or not primer:
                raise MantleError("Engram lacks active pseudopod identity or PRIMER")
            src_cut = int(lineage.get("source_cut") or bundle.get("source_cut") or 0)
            task = str(lease.get("mission") or bundle.get("task") or "pseudopod")
            expires_at = float(bundle.get("expires_at") or lease.get("expires_at"))
            budget_alloc = int(lease.get("budget_allocated") or bundle.get("budget_allocated") or 0)
            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO projections(
                            projection_id, source_identity, source_cut, task, scope, primer,
                            grant_active, expires_at, budget_allocated, budget_used, status, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, 0, 'embodied', ?)
                        """,
                        (pid, parent_id, src_cut, task, str(self.nest), primer, expires_at, budget_alloc, time.time()),
                    )
            self.ticker.append_event(
                stream="pseudopod",
                kind="pseudopod_embody",
                subject=pid,
                detail=f"Embodied parent={parent_id} at source_cut={src_cut}",
            )
            return {"embodied": True, "projection_id": pid, "parent_identity": parent_id, "new_birth": False}

    def pseudopod_think(
        self,
        *,
        projection_id: str,
        task: str,
        adapter_path: Path,
        expected_digest: str,
        role: str = "MIND",
        purpose: str = "Embodied Engram limb borrowing external cognition",
        out_engram: Path | None = None,
    ) -> dict[str, Any]:
        """Borrow bounded external BODY/MIND cognition inside an embodied Engram limb under carried PRIMER."""
        if role not in ("BODY", "MIND"):
            raise MantleError(f"Unsupported pseudopod cognition role: {role!r}")
        with writer_guard(self.lock_path):
            self._ensure_installed()
            apath = adapter_path.resolve()
            if not apath.is_file():
                raise MantleError(f"Adapter not found: {apath}")
            actual = file_sha256(apath)
            if actual.lower() != expected_digest.lower():
                raise MantleError(f"Adapter digest mismatch: {actual} != {expected_digest}")

            with self.ticker._conn() as conn:
                proj = conn.execute("SELECT * FROM projections WHERE projection_id=?", (projection_id,)).fetchone()
                if not proj:
                    raise MantleError(f"Unknown projection: {projection_id}")
                if not int(proj["grant_active"]) or time.time() > float(proj["expires_at"]):
                    raise MantleError("Pseudopod grant revoked or expired")
                primer = str(proj["primer"] or "")
                if not primer:
                    raise MantleError("Pseudopod lacks parent PRIMER; refusing unaligned cognition")
                remaining = int(proj["budget_allocated"]) - int(proj["budget_used"])
                if remaining <= 0:
                    raise MantleError("Pseudopod energy lease budget exhausted")
                cap = min(remaining, HARD_TOKEN_CAP)
                max_s = conn.execute(
                    "SELECT coalesce(max(proj_seq), 0) FROM projection_events WHERE projection_id=?",
                    (projection_id,),
                ).fetchone()[0]
                next_s = int(max_s) + 1

            qid = f"podq-{uuid.uuid4().hex[:10]}"
            qobj = {
                "id": qid,
                "task": task,
                "purpose": purpose,
                "evidence": {
                    "projection_id": projection_id,
                    "source_identity": proj["source_identity"],
                    "source_cut": int(proj["source_cut"]),
                    "nest": self.nest.name,
                },
                "view": self.ticker.get_meta("reader_version", "v1-indexed"),
                "cut": int(proj["source_cut"]),
                "deadline": int(time.time() + BROKER_DEADLINE_SEC),
                "cap": cap,
            }
            wire = canonical_bytes([["PRIMER", primer], ["role", role], ["question", qobj]])
            try:
                proc = subprocess.run(
                    [sys.executable, "-I", str(apath)],
                    input=wire,
                    capture_output=True,
                    timeout=BROKER_DEADLINE_SEC,
                )
            except subprocess.TimeoutExpired as exc:
                raise MantleError("Pseudopod broker timed out") from exc
            if proc.returncode != 0:
                raise MantleError(f"Pseudopod broker failed (exit={proc.returncode})")
            if len(proc.stdout.strip()) > MAX_BROKER_REPLY_BYTES:
                raise MantleError("Pseudopod broker reply exceeds 4096 bytes")
            reply = json.loads(proc.stdout.decode("utf-8"))
            if set(reply) != {"id", "proposal", "falsifier", "input", "output"} or reply["id"] != qid:
                raise MantleError("Pseudopod broker reply invalid or mismatched ID")
            in_tok, out_tok = int(reply["input"]), int(reply["output"])
            spent = in_tok + out_tok
            if in_tok < 0 or out_tok < 0 or spent > cap:
                raise MantleError("Pseudopod token usage invalid or exceeds remaining lease budget")

            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        "UPDATE projections SET budget_used=budget_used+? WHERE projection_id=?",
                        (spent, projection_id),
                    )
                    conn.execute(
                        """
                        INSERT INTO projection_events(projection_id, proj_seq, kind, payload, effect_state, ack_state, created_at)
                        VALUES (?, ?, 'cognition', ?, 'observation_only', 'unacknowledged', ?)
                        """,
                        (projection_id, next_s, canonical_json(reply), time.time()),
                    )
                obs_rows = [
                    {
                        "seq": int(r["proj_seq"]),
                        "kind": r["kind"],
                        "payload": r["payload"],
                        "effect_state": r["effect_state"],
                        "created_at": float(r["created_at"]),
                    }
                    for r in conn.execute(
                        "SELECT proj_seq, kind, payload, effect_state, created_at FROM projection_events WHERE projection_id=? ORDER BY proj_seq ASC",
                        (projection_id,),
                    ).fetchall()
                ]
                new_used = int(conn.execute("SELECT budget_used FROM projections WHERE projection_id=?", (projection_id,)).fetchone()[0])

            out_sha = None
            if out_engram is not None:
                capsule = build_engram_container(
                    lineage={
                        "engram_id": projection_id,
                        "parent_birth_id": proj["source_identity"],
                        "primer_sha256": sha256(primer.encode("utf-8")).hexdigest(),
                        "aligned_with_parent_primer": True,
                        "source_cut": int(proj["source_cut"]),
                    },
                    tissue={"records": []},
                    lease={
                        "mission": proj["task"],
                        "target": str(self.nest),
                        "expires_at": float(proj["expires_at"]),
                        "budget_allocated": int(proj["budget_allocated"]),
                        "budget_used": new_used,
                    },
                    observations=obs_rows,
                    compat_extras={"projection_id": projection_id, "authority": "NONE"},
                )
                raw_out = encode_engram_png(capsule) if out_engram.suffix.lower() == ".png" else canonical_bytes(capsule)
                safe_write_private(out_engram, raw_out)
                out_sha = sha256(raw_out).hexdigest()

            return {
                "projection_id": projection_id,
                "proj_seq": next_s,
                "primer_first": True,
                "authority": "NONE",
                "tokens_spent": spent,
                "budget_remaining": int(proj["budget_allocated"]) - new_used,
                "reply": reply,
                "out_engram": str(out_engram) if out_engram else None,
                "out_sha256": out_sha,
            }

    def pseudopod_step(
        self,
        *,
        projection_id: str,
        action: str,
        seq: int | None = None,
        effect_uncertain: bool = False,
    ) -> dict[str, Any]:
        """Record projected activity using parent PRIMER without inventing authority."""
        with writer_guard(self.lock_path):
            with self.ticker._conn() as conn:
                proj = conn.execute("SELECT * FROM projections WHERE projection_id=?", (projection_id,)).fetchone()
                if not proj:
                    raise MantleError(f"Unknown projection: {projection_id}")
                if not int(proj["grant_active"]) or time.time() > float(proj["expires_at"]):
                    raise MantleError("Pseudopod grant revoked or expired")
                if seq is None:
                    max_s = conn.execute(
                        "SELECT coalesce(max(proj_seq), 0) FROM projection_events WHERE projection_id=?",
                        (projection_id,),
                    ).fetchone()[0]
                    next_s = int(max_s) + 1
                else:
                    next_s = int(seq)
                eff_state = "effect_attempted_uncertain" if effect_uncertain else "observation_only"
                with conn:
                    conn.execute(
                        """
                        INSERT INTO projection_events(projection_id, proj_seq, kind, payload, effect_state, ack_state, created_at)
                        VALUES (?, ?, 'observation', ?, ?, 'unacknowledged', ?)
                        """,
                        (projection_id, next_s, action, eff_state, time.time()),
                    )
            return {"projection_id": projection_id, "proj_seq": next_s, "effect_state": eff_state, "primer_first": True}

    def pseudopod_sync(self, *, remote_nest: Path, projection_id: str, drop_ack: bool = False) -> dict[str, Any]:
        """Synchronize projection records into parent Ticker via durable deduplicated append."""
        remote_db = TickerDB(remote_nest / ".mantle")
        with remote_db._conn() as rconn:
            events = [
                dict(r)
                for r in rconn.execute(
                    "SELECT * FROM projection_events WHERE projection_id=? ORDER BY proj_seq ASC",
                    (projection_id,),
                ).fetchall()
            ]
        with writer_guard(self.lock_path):
            with self.ticker._conn() as conn:
                proj = conn.execute("SELECT * FROM projections WHERE projection_id=?", (projection_id,)).fetchone()
                if not proj:
                    raise MantleError(f"Unknown projection {projection_id}")
                if not int(proj["grant_active"]) or time.time() > float(proj["expires_at"]):
                    raise MantleError("Pseudopod admission grant revoked or expired")
                results = []
                for ev in events:
                    pseq = int(ev["proj_seq"])
                    prior = conn.execute(
                        "SELECT payload FROM projection_events WHERE projection_id=? AND proj_seq=?",
                        (projection_id, pseq),
                    ).fetchone()
                    if prior:
                        if prior["payload"] == ev["payload"]:
                            results.append({"proj_seq": pseq, "status": "duplicate"})
                        else:
                            results.append({"proj_seq": pseq, "status": "conflict"})
                        continue
                    with conn:
                        conn.execute(
                            """
                            INSERT INTO projection_events(projection_id, proj_seq, kind, payload, effect_state, ack_state, created_at)
                            VALUES (?, ?, ?, ?, ?, 'accepted_by_parent', ?)
                            """,
                            (projection_id, pseq, ev["kind"], ev["payload"], ev["effect_state"], time.time()),
                        )
                    self.ticker.append_event(
                        stream=f"proj:{projection_id}",
                        kind="projection_sync",
                        subject=projection_id,
                        detail=f"seq={pseq} state={ev['effect_state']} payload={ev['payload']}",
                    )
                    results.append({"proj_seq": pseq, "status": "accepted"})

                all_seqs = [
                    r[0]
                    for r in conn.execute(
                        "SELECT proj_seq FROM projection_events WHERE projection_id=? ORDER BY proj_seq ASC",
                        (projection_id,),
                    ).fetchall()
                ]
        contiguous = 0
        for s in all_seqs:
            if s == contiguous + 1:
                contiguous = s
            else:
                break

        if not drop_ack:
            with remote_db._conn() as rconn:
                with rconn:
                    rconn.execute(
                        "UPDATE projection_events SET ack_state='acknowledged' WHERE projection_id=? AND proj_seq<=?",
                        (projection_id, contiguous),
                    )
        return {
            "projection_id": projection_id,
            "contiguous_accepted": contiguous,
            "results": results,
            "ack_delivered": not drop_ack,
        }

    def pseudopod_revoke(self, projection_id: str) -> dict[str, Any]:
        with writer_guard(self.lock_path):
            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        "UPDATE projections SET grant_active=0, status='revoked' WHERE projection_id=?",
                        (projection_id,),
                    )
            self.ticker.append_event(kind="revocation", subject=projection_id, detail="Pseudopod grant revoked")
            return {"projection_id": projection_id, "grant_active": False}

    # ------------------------------------------------------------------
    # NetAI Voluntary One-Way Observation (§5B)
    # ------------------------------------------------------------------

    def net_policy(self, *, allow_body: bool = False, allow_mind: bool = False, queue_cap: int = 64, revoked: bool = False) -> dict[str, Any]:
        self.ticker.set_meta("net_allow_body", "1" if allow_body else "0")
        self.ticker.set_meta("net_allow_mind", "1" if allow_mind else "0")
        self.ticker.set_meta("net_queue_cap", str(queue_cap))
        self.ticker.set_meta("net_revoked", "1" if revoked else "0")
        return {
            "allow_body": allow_body,
            "allow_mind": allow_mind,
            "queue_cap": queue_cap,
            "revoked": revoked,
        }

    def _maybe_enqueue_net_outbox(self, role: str, packet_bytes: bytes) -> None:
        if self.ticker.get_meta("net_revoked", "0") == "1":
            return
        allowed = (
            (role == "BODY" and self.ticker.get_meta("net_allow_body", "0") == "1")
            or (role == "MIND" and self.ticker.get_meta("net_allow_mind", "0") == "1")
        )
        if not allowed:
            return
        cap = int(self.ticker.get_meta("net_queue_cap", "64"))
        with self.ticker._conn() as conn:
            pending_cnt = conn.execute("SELECT count(*) FROM net_outbox WHERE status='queued'").fetchone()[0]
            if pending_cnt >= cap:
                return
            next_seq = conn.execute("SELECT coalesce(max(call_seq), 0) FROM net_outbox").fetchone()[0] + 1
            with conn:
                conn.execute(
                    """
                    INSERT INTO net_outbox(call_seq, role, packet_json, packet_digest, grant_at_enqueue, status, created_at)
                    VALUES (?, ?, ?, ?, 1, 'queued', ?)
                    """,
                    (next_seq, role, packet_bytes.decode("utf-8"), sha256(packet_bytes).hexdigest(), time.time()),
                )

    def net_flush_outbox(self) -> list[dict[str, Any]]:
        """Release queued authorized input copies ONLY if grant is still valid at release."""
        revoked = self.ticker.get_meta("net_revoked", "0") == "1"
        allow_body = self.ticker.get_meta("net_allow_body", "0") == "1"
        allow_mind = self.ticker.get_meta("net_allow_mind", "0") == "1"
        ident = self._identity_row()
        source_name = ident["owner"] if ident else self.nest.name
        released: list[dict[str, Any]] = []
        with self.ticker._conn() as conn:
            queued = conn.execute("SELECT * FROM net_outbox WHERE status='queued' ORDER BY call_seq ASC").fetchall()
            for r in queued:
                role = r["role"]
                still_allowed = (not revoked) and (
                    (role == "BODY" and allow_body) or (role == "MIND" and allow_mind)
                )
                if not still_allowed:
                    with conn:
                        conn.execute("UPDATE net_outbox SET status='revoked_dropped' WHERE id=?", (r["id"],))
                    continue
                with conn:
                    conn.execute("UPDATE net_outbox SET status='released' WHERE id=?", (r["id"],))
                released.append({
                    "source_organism": source_name,
                    "call_seq": int(r["call_seq"]),
                    "role": role,
                    "packet_json": r["packet_json"],
                    "packet_digest": r["packet_digest"],
                    "coverage": "complete",
                    "event_time": float(r["created_at"]),
                })
        return released

    def net_ingest(self, copies: list[dict[str, Any]]) -> dict[str, Any]:
        """Receive voluntary copies into distinct source streams (dedup exact repeats, quarantine conflicts)."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            outcomes = []
            with self.ticker._conn() as conn:
                for c in copies:
                    src = str(c["source_organism"])
                    seq = int(c["call_seq"])
                    role = str(c["role"])
                    pjson = str(c["packet_json"])
                    pdig = sha256(pjson.encode("utf-8")).hexdigest()
                    prior = conn.execute(
                        "SELECT id, packet_digest FROM net_inbox WHERE source_organism=? AND call_seq=?",
                        (src, seq),
                    ).fetchone()
                    if prior:
                        if prior["packet_digest"] == pdig:
                            outcomes.append({"source": src, "seq": seq, "status": "duplicate"})
                        else:
                            with conn:
                                conn.execute("UPDATE net_inbox SET status='conflict_quarantined' WHERE id=?", (prior["id"],))
                            outcomes.append({"source": src, "seq": seq, "status": "conflict_quarantined"})
                        continue
                    with conn:
                        conn.execute(
                            """
                            INSERT INTO net_inbox(
                                source_organism, call_seq, role, packet_json, packet_digest,
                                coverage, event_time, arrival_time, status
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'accepted')
                            """,
                            (src, seq, role, pjson, pdig, str(c.get("coverage", "complete")), float(c.get("event_time", time.time())), time.time()),
                        )
                    outcomes.append({"source": src, "seq": seq, "status": "accepted"})
            return {"ingested": outcomes}

    # ------------------------------------------------------------------
    # Three-Tier Organ Resolution (BODY -> NEST -> ECOSYSTEM -> Organ)
    # ------------------------------------------------------------------

    @staticmethod
    def compile_organ_biosoftware(
        capability: str,
        policy_source: str,
        binary_source: str,
        *,
        shield: str = "observe",
        extra_helpers: str = "",
        extra_self_test: str = "",
    ) -> tuple[str, dict[str, Any]]:
        """Constructively synthesize an Anchor Code 2.0 + G+H + Continuity BioSoftware Organ."""
        policy_rule = parse_anchor(policy_source)
        bin_rule = parse_anchor(binary_source)
        comp = genesis_compile_anchor(bin_rule, G, None)
        if comp.get("status") != "verified" and not bin_rule.heart:
            comp = genesis_compile_anchor(bin_rule, G, "high")
        if comp.get("status") != "verified":
            raise MantleError(f"Constructive synthesis failed for organ {capability}: {comp}")
        circuit = comp["circuit"]
        proof = verify_anchor(bin_rule, circuit)
        if not proof["equivalent"]:
            raise MantleError(f"Anchor BFS equivalence check failed for organ {capability}: {proof}")

        rows = bin_rule.binary()
        if shield in ("observe", "legacy"):
            book, radius = codebook(len(rows)), 1
        else:
            book, radius = protection(len(rows), shield)

        fields = list(policy_rule.inputs.keys())
        domains = [list(d) for d in policy_rule.inputs.values()]
        outputs = list(policy_rule.outputs)
        if len(policy_rule.states) == 1:
            st0 = policy_rule.states[0]
            p_rows = [[*pt, policy_rule.table[(st0, *pt)][0]] for pt in product(*domains)]
        else:
            p_rows = [[st, *pt, policy_rule.table[(st, *pt)][0]] for st in policy_rule.states for pt in product(*domains)]
            fields = ["state", *fields]
            domains = [list(policy_rule.states), *domains]
        policy_spec = {"name": policy_rule.name, "fields": fields, "domains": domains, "outputs": outputs, "rows": p_rows}

        wiring = {
            "gates": [list(g) for g in circuit.gates],
            "wires": list(circuit.wires),
            "out": int(circuit.out),
            "heart": bool(circuit.heart),
            "m": len(circuit.wires),
        }
        paths = paths_from_reset(rows)
        safe_cap = re.sub(r"[^a-zA-Z0-9_]", "_", capability)
        sig = comp["signature"]
        code = f'''"""MantleOS Layer-0 BioSoftware Organ: {safe_cap} (Genesis Anchor 2.0 + Continuity)."""
from __future__ import annotations

from collections import deque
from itertools import product
import json
import sys

CAPABILITY = {capability!r}
ANCHOR_SOURCE = {policy_source!r}
BINARY_ANCHOR_SOURCE = {binary_source!r}
TRANSITION_TENSOR = {anchor_tensor(policy_rule)!r}
POLICY_SPEC = json.loads({canonical_json(policy_spec)!r})
ROWS = [[tuple(edge) for edge in st] for st in json.loads({canonical_json([[list(e) for e in st] for st in rows])!r})]
GATE_SPEC = json.loads({canonical_json(wiring)!r})
SHIELD = {shield!r}
CODEBOOK = tuple(json.loads({canonical_json(list(book))!r}))
RADIUS = {radius!r}
RESET_PATHS = {{int(k): v for k, v in json.loads({canonical_json({str(k): v for k, v in paths.items()})!r}).items()}}
EXPECTED_SIGNATURE = {sig!r}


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
            raise ValueError(f"Invalid inputs: bit={{bit}}, high={{high}}")
        values = [bit, *state]
        if GATE_SPEC.get("heart"):
            values.append(high)
        for i, j in GATE_SPEC["gates"]:
            values.append(gate_g(values[i], values[j]))
        out_val = values[int(GATE_SPEC["out"])]
        return out_val, tuple(values[idx] for idx in GATE_SPEC["wires"])


{extra_helpers.rstrip()}


def self_test() -> dict:
    checked = 0
    for pt in product(*POLICY_SPEC["domains"]):
        assert evaluate_anchor(*pt) in POLICY_SPEC["outputs"]
        checked += 1
    try:
        evaluate_anchor(*(["__invalid__"] * len(POLICY_SPEC["domains"])))
        raise AssertionError("BH->WH failed to reject invalid value")
    except ValueError:
        pass
    q = deque([(0, (0,) * int(GATE_SPEC["m"]))])
    seen = {{(0, (0,) * int(GATE_SPEC["m"]))}}
    while q:
        st, mem = q.popleft()
        for b in (0, 1):
            exp_y, next_st = ROWS[st][b]
            act_y, next_mem = CompiledCircuit.step_with_state(mem, b, 1)
            assert act_y == exp_y
            if (next_st, next_mem) not in seen:
                seen.add((next_st, next_mem))
                q.append((next_st, next_mem))
{extra_self_test.rstrip()}
    return {{
        "transition_tensor": TRANSITION_TENSOR,
        "organ": CAPABILITY,
        "biosoftware": True,
        "shield": SHIELD,
        "anchor_points": checked,
        "bfs_pairs": len(seen),
        "circuit_signature": EXPECTED_SIGNATURE,
        "self_test": True,
    }}


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--eval":
        _ev_args = sys.argv[2:]
        _ev_out = evaluate_anchor(*_ev_args)
        print(json.dumps({{"organ": CAPABILITY, "args": _ev_args, "output": _ev_out, "route": "LOCAL", "tokens_used": 0}}, separators=(",", ":"), ensure_ascii=False))
    else:
        report = self_test()
        print(json.dumps(report, separators=(",", ":"), ensure_ascii=False))
'''
        meta = {
            "transition_tensor": anchor_tensor(policy_rule),
            "binary_anchor_source": binary_source,
            "wiring": {"gates": wiring["gates"], "registers": wiring["wires"], "output": wiring["out"], "heart": wiring["heart"]},
            "shield": shield,
            "checkpoint_bits": 0 if shield == "observe" else len(book[0]),
            "signature": sig,
        }
        return code, meta

    @classmethod
    def _synthesize_organ_code(cls, capability: str) -> tuple[str, dict[str, Any]]:
        """Constructively synthesize Genesis BioSoftware Micro Code ONLY when absent across BODY/NEST/ECOSYSTEM."""
        if capability in ("freshness_reconciler", "epoch_freshness"):
            helpers = '''
def evaluate(expected, internal, face, action_epoch, receipt_epoch):
    i_ok = "yes" if internal is not None else "no"
    f_ok = "yes" if (face is not None and receipt_epoch is not None) else "no"
    e_ok = "yes" if (action_epoch is None or receipt_epoch == action_epoch) else "no"
    fi_ok = "yes" if (internal is None or face == internal) else "no"
    ex_ok = "yes" if (expected is None or (internal == expected and face == expected)) else "no"
    return evaluate_anchor(i_ok, f_ok, e_ok, fi_ok, ex_ok)
'''
            tests = '''
    assert evaluate(5, 5, 5, "a", "a") == "verified"
    assert evaluate(5, 5, 5, "b", "a") == "stale"
    assert evaluate(5, 5, 6, "a", "a") == "conflict"
    assert evaluate(5, 6, 6, "a", "a") == "shared_error"
    assert evaluate(5, 5, None, "a", None) == "unknown"
'''
            return cls.compile_organ_biosoftware(
                capability,
                EMBEDDED_ANCHORS["freshness"],
                EMBEDDED_ANCHORS["echo"],
                shield="observe",
                extra_helpers=helpers,
                extra_self_test=tests,
            )

        if capability == "startle_reflex_gate":
            tests = '''
    assert evaluate_anchor("yes", "yes", "no", "yes") == "IGNORE"
    assert evaluate_anchor("yes", "no", "yes", "no") == "SEAL_AND_HOLD_DUTY"
    assert evaluate_anchor("yes", "no", "no", "yes") == "WAKE_MIND"
'''
            return cls.compile_organ_biosoftware(
                capability,
                EMBEDDED_ANCHORS["startle-reflex"],
                EMBEDDED_ANCHORS["inbox"],
                shield="observe",
                extra_self_test=tests,
            )

        if capability in EMBEDDED_ANCHORS:
            src = EMBEDDED_ANCHORS[capability]
            rule = parse_anchor(src)
            is_bin = list(rule.inputs.values()) == [("0", "1")]
            return cls.compile_organ_biosoftware(
                capability,
                src,
                src if is_bin else EMBEDDED_ANCHORS["inbox"],
                shield="repair3" if capability in ("parity", "rhythm", "long-reset") else "observe",
            )

        safe_cap = re.sub(r"[^a-zA-Z0-9_]", "_", capability)
        policy_src = (
            f"anchor {safe_cap} 2.0\n"
            "input input_valid yes no\n"
            "input grant_ready yes no\n"
            "states idle\n"
            "outputs HOLD ALLOW DENY\n"
            "on * no * -> DENY idle\n"
            "on * yes no -> HOLD idle\n"
            "on * yes yes -> ALLOW idle\n"
        )
        helpers = f'''
def execute(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("BH->WH rejected non-dict payload")
    dec = evaluate_anchor("yes", "yes" if payload.get("grant_ready", True) else "no")
    return {{"capability": {capability!r}, "decision": dec, "input_keys": sorted(payload.keys())}}
'''
        tests = '''
    assert execute({"grant_ready": True})["decision"] == "ALLOW"
    assert execute({"grant_ready": False})["decision"] == "HOLD"
'''
        return cls.compile_organ_biosoftware(
            capability,
            policy_src,
            EMBEDDED_ANCHORS["remember"],
            shield="observe",
            extra_helpers=helpers,
            extra_self_test=tests,
        )

    def _admit_biosoftware_organ_unlocked(
        self,
        capability: str,
        code: str,
        *,
        host_revision: str,
        tier_label: str = "GROWN_ORGAN",
        anchor_summary: dict[str, Any] | None = None,
        checkpoint_meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Challenge BioSoftware Organ code in isolated `python -I` subprocess before admitting into BODY."""
        axiom_receipt = audit_organ_ast(code)
        safe_name = re.sub(r"[^a-zA-Z0-9_]", "_", capability)
        organ_path = self.mantle_dir / "organs" / f"{safe_name}.py"
        safe_write_private(organ_path, code.encode("utf-8"))
        proc = subprocess.run(
            [sys.executable, "-I", str(organ_path), "--self-test"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        if proc.returncode != 0:
            organ_path.unlink(missing_ok=True)
            raise MantleError(f"BioSoftware Organ self-test failed for {capability}: {proc.stderr}")

        organ_id = f"organ-{safe_name}-{sha256(code.encode('utf-8')).hexdigest()[:8]}"
        anchor_meta = dict(anchor_summary or {"finding": "absent", "needed": True, "decision": "propose"})
        anchor_meta["axiom_receipt"] = axiom_receipt
        if checkpoint_meta and "transition_tensor" in checkpoint_meta:
            anchor_meta["transition_tensor"] = checkpoint_meta["transition_tensor"]
            anchor_meta["tensor_code_sha256"] = sha256(code.encode("utf-8")).hexdigest()
        with self.ticker._conn() as conn:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO organs(
                        organ_id, capability, status, resolution_tier, provider_ref,
                        anchor_json, micro_path, revision, verified_at
                    ) VALUES (?, ?, 'admitted', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        organ_id, capability, tier_label, str(organ_path),
                        canonical_json(anchor_meta),
                        str(organ_path), host_revision, time.time(),
                    ),
                )
                if checkpoint_meta and checkpoint_meta.get("binary_anchor_source"):
                    wiring_json = canonical_json(checkpoint_meta.get("wiring") or {})
                    shield = str(checkpoint_meta.get("shield") or "observe")
                    cp_bits = int(checkpoint_meta.get("checkpoint_bits", 0))
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO organ_checkpoints(
                            capability, anchor_source, wiring_json, shield, checkpoint_bits,
                            encoded_state, pending_json, last_tick, updated_at
                        ) VALUES (?, ?, ?, ?, ?, '', '[]', 0, ?)
                        """,
                        (
                            capability,
                            str(checkpoint_meta["binary_anchor_source"]),
                            wiring_json,
                            shield,
                            cp_bits,
                            time.time(),
                        ),
                    )
        self.ticker.append_event(
            kind="organ_grown",
            subject=capability,
            detail=f"Admitted BioSoftware {organ_id} ({tier_label})",
            revision=host_revision,
        )
        self._refresh_context_projection()
        return {
            "organ_id": organ_id,
            "organ_path": str(organ_path),
            "transition_tensor": anchor_meta.get("transition_tensor"),
            "tier": tier_label,
            "axiom_receipt": axiom_receipt,
            "self_test_output": proc.stdout.strip(),
        }

    def learn_stateful_reflex(self, spec: dict) -> dict:
        """Query a prefix-consistent corpus of reset binary input/output traces."""
        capability = spec.get("capability", "")
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", capability):
            raise MantleError("Expected a safe capability name")
        traces = spec.get("traces")
        if not isinstance(traces, dict) or not traces:
            raise MantleError("Supply traces as a JSON map of binary words to output strings")
        observed = {}
        for word, out in traces.items():
            if (not isinstance(out, str) or not word or len(word) != len(out)
                    or set(word + out) - set("01")):
                raise MantleError("Expected equal-length nonempty binary traces")
            for i in range(1, len(word) + 1):
                if observed.setdefault(word[:i], out[:i]) != out[:i]:
                    raise MantleError(f"Inconsistent trace prefix {word[:i]}")

        def oracle(sequence):
            word = "".join(step[0] for step in sequence)
            if word not in observed:
                raise MantleError(f"Missing reset trace for {word}")
            return observed[word]

        limit = spec.get("max_states", 4)
        depth = spec.get("probe_depth", 2)
        if type(spec.get("require_complete", False)) is not bool:
            raise MantleError("require_complete must be boolean")
        if not (type(limit) is int and 1 <= limit <= 4 and type(depth) is int and depth >= 1):
            raise MantleError("Binary admission requires max_states 1..4 and positive probe_depth")
        learning = learn_mealy_anchor(capability, {"x": ("0", "1")}, oracle,
            max_states=limit, probe_depth=None if spec.get("require_complete") else depth,
            query_budget=spec.get("query_budget", 100000),
            extra_test_words=[tuple((bit,) for bit in word) for word in traces])
        learning.pop("anchor")
        cost = int(spec.get("mind_per_use", 120))
        uses = int(spec.get("expected_uses", 5))
        setup = int(spec.get("setup_tokens", 160))
        if min(cost, uses, setup) < 0:
            raise MantleError("Costs and usage counts must be nonnegative")
        economy = self.economy_check(original_per_use=cost, best_per_use=cost,
                                     setup=setup, proposed_per_use=0, uses=uses)
        result = dict(capability=capability, learning=learning, economy=economy,
                      verified_traces=len(traces), scope="supplied reset traces")
        if economy["verdict"] != "verified":
            return dict(result, admitted=False, reason="economy_unchanged")
        source = learning["anchor_source"].encode("utf-8")
        dest = self.mantle_dir / "anchors" / (capability + ".anchor")
        with tempfile.TemporaryDirectory() as td:
            candidate = Path(td) / dest.name
            candidate.write_bytes(source)
            admission = self.anchor_admit(capability, candidate, falsifier=spec.get("falsifier", ""))
        dest.parent.mkdir(parents=True, exist_ok=True)
        safe_write_private(dest, source)
        return dict(result, **admission, anchor_file=str(dest))

    def anchor_check(self, anchor_path: Path, reference: Path | None = None) -> dict[str, Any]:
        """Parse and validate a custom Anchor Code 2.0 contract file and report synthesis readiness."""
        if not anchor_path.is_file():
            raise MantleError(f"Anchor file not found: {anchor_path}")
        src = anchor_path.read_text(encoding="utf-8")
        try:
            rule = parse_anchor(src)
        except ValueError as exc:
            raise MantleError(f"Invalid Anchor Code 2.0 in {anchor_path.name}: {exc}") from exc
        is_binary = (
            list(rule.inputs.values()) == [("0", "1")]
            and all(y in ("0", "1") for st in rule.states for x in ("0", "1") for y, _ in [rule.table[st, x]])
        )
        out: dict[str, Any] = {
            "valid": True,
            "file": str(anchor_path),
            "name": rule.name,
            "inputs": {k: list(v) for k, v in rule.inputs.items()},
            "states": list(rule.states),
            "outputs": list(rule.outputs),
            "cases": len(rule.table),
            "is_binary": is_binary,
            "supply": "high" if rule.heart else "none",
            "bits": rule.bits,
            "gates": rule.gates,
        }
        out["transition_tensor"] = anchor_tensor(rule)
        if reference is not None:
            out["comparison"] = compare_anchors(rule, load_anchor(reference))
        out["semantics"] = audit_anchor_semantics(rule)
        minimized = minimize_anchor(rule)
        out["semantics"]["behaviorally_dead_inputs"] = audit_anchor_semantics(
            minimized["minimized_anchor"])["dead_inputs"]
        out["minimization"] = {k: minimized[k] for k in
                               ("original_states", "minimal_states", "equivalent")}
        if is_binary and minimized["minimal_states"] <= 4:
            comp = genesis_compile_anchor(rule)
            if comp.get("status") != "verified" and not rule.heart:
                comp = genesis_compile_anchor(rule, G, "high")
            out["synthesis_supply"] = comp["supply"]
            impl = comp.get("implementation") or {}
            out["synthesizable"] = comp.get("status") == "verified"
            out["signature"] = comp.get("signature")
            out["gate_count"] = impl.get("gates")
        else:
            out["synthesizable"] = not is_binary
        return out

    def anchor_admit(
        self,
        capability: str,
        anchor_path: Path,
        *,
        falsifier: str,
        reference: Path | None = None,
        strict_semantics: bool = False,
        auto_minimize: bool = False,
        shield: str | None = None,
        falsifier_args: list[str] | None = None,
        expect_substr: str | None = None,
        isolated_home: Path | None = None,
    ) -> dict[str, Any]:
        """Compile, AST-audit, self-test, optionally execute a live host falsifier probe, and admit an Anchor 2.0 organ."""
        self._ensure_installed()
        eff_falsifier = str(falsifier or "").strip()
        if len(eff_falsifier) < 8:
            raise MantleError("anchor-admit requires a concrete --falsifier (at least 8 characters) to ground Anchor to host")
        if not anchor_path.is_file():
            raise MantleError(f"Anchor file not found: {anchor_path}")
        anchor_source = anchor_path.read_text(encoding="utf-8")
        try:
            rule = parse_anchor(anchor_source)
        except ValueError as exc:
            raise MantleError(f"Invalid Anchor Code 2.0 in {anchor_path.name}: {exc}") from exc

        comparison = compare_anchors(rule, load_anchor(reference)) if reference is not None else None
        if comparison is not None and not comparison["equivalent"]:
            raise MantleError(f"Reference disagrees: {canonical_json(comparison)}")
        semantics = audit_anchor_semantics(rule)
        minimized = minimize_anchor(rule) if strict_semantics or auto_minimize else None
        if minimized:
            semantics["behaviorally_dead_inputs"] = audit_anchor_semantics(
                minimized["minimized_anchor"])["dead_inputs"]
        if strict_semantics and (not semantics["semantically_sound"] or semantics["behaviorally_dead_inputs"]):
            raise MantleError(f"Strict semantics refused anchor: {canonical_json(semantics)}")
        original_states = len(rule.states)
        if auto_minimize:
            rule = minimized["minimized_anchor"]
            anchor_source = rule.source
        hmap = self._load_map() or discover_nest(self.nest)
        falsifier_verified = False
        falsifier_receipt: dict[str, Any] | None = None
        if falsifier_args is not None:
            cmd_prefix = resolve_primary_cli_cmd(self.nest, hmap)
            sb_home = isolated_home or (self.mantle_dir / "sandbox_home")
            probe = run_host_cli(self.nest, cmd_prefix, [str(x) for x in falsifier_args], isolated_home=sb_home)
            combined_out = f"{probe['stdout']}\n{probe['stderr']}"
            if probe["returncode"] != 0:
                raise MantleError(
                    f"Live host-receiver falsifier probe failed (exit {probe['returncode']}) for args {falsifier_args}: {probe['stderr'].strip()[:200]}"
                )
            if expect_substr and expect_substr not in combined_out:
                raise MantleError(
                    f"Live host-receiver falsifier probe output missing expected substring {expect_substr!r}"
                )
            falsifier_verified = True
            falsifier_receipt = {
                "args": [str(x) for x in falsifier_args],
                "returncode": probe["returncode"],
                "expect_substr": expect_substr,
                "stdout_sha256": sha256(probe["stdout"].encode("utf-8")).hexdigest(),
            }

        is_binary = (
            list(rule.inputs.values()) == [("0", "1")]
            and all(y in ("0", "1") for st in rule.states for x in ("0", "1") for y, _ in [rule.table[st, x]])
        )
        binary_src = anchor_source if is_binary else EMBEDDED_ANCHORS["inbox"]
        eff_shield = shield or ("repair3" if is_binary else "observe")
        code, cp_meta = self.compile_organ_biosoftware(capability, anchor_source, binary_src, shield=eff_shield)
        summary_meta: dict[str, Any] = {
            "source": anchor_path.name,
            "anchor_source": anchor_source,
            "anchor_name": rule.name,
            "cases": len(rule.table),
            "falsifier": eff_falsifier,
            "falsifier_verified": falsifier_verified,
            "shield": eff_shield,
        }
        if falsifier_receipt is not None:
            summary_meta["falsifier_receipt"] = falsifier_receipt
        with writer_guard(self.lock_path):
            adm = self._admit_biosoftware_organ_unlocked(
                capability,
                code,
                host_revision=hmap["host_revision"],
                tier_label="ANCHOR_AUTHORED_ORGAN",
                anchor_summary=summary_meta,
                checkpoint_meta=cp_meta,
            )
        imm = self.immunity_plan()
        out_res: dict[str, Any] = {
            "admitted": True,
            "capability": capability,
            "anchor_name": rule.name,
            "semantics": semantics,
            "comparison": comparison,
            "original_states": original_states,
            "admitted_states": len(rule.states),
            "falsifier": eff_falsifier,
            "falsifier_verified": falsifier_verified,
            "organ": adm,
            "immunity": imm["allocation"],
        }
        if falsifier_receipt is not None:
            out_res["falsifier_receipt"] = falsifier_receipt
        return out_res

    def organ_eval(self, capability: str, args: list[Any]) -> dict[str, Any]:
        """Execute an admitted BioSoftware Organ locally at 0 cognitive tokens (works even when MIND is offline)."""
        self._ensure_installed()
        with self.ticker._conn() as conn:
            row = conn.execute(
                "SELECT organ_id, micro_path FROM organs WHERE capability=? AND status='admitted'",
                (capability,),
            ).fetchone()
        if not row or not row["micro_path"] or not Path(row["micro_path"]).is_file():
            raise MantleError(f"No admitted executable BioSoftware Organ found for capability {capability!r}")
        str_args = [str(a) for a in args]
        mind_on = bool(self.mind_status()["mind_online"])
        route_dec = anchor_route("allow", "reflex", False, mind_on)
        proc = subprocess.run(
            [sys.executable, "-I", str(row["micro_path"]), "--eval", *str_args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
        )
        if proc.returncode != 0:
            raise MantleError(f"Organ evaluation rejected inputs {str_args}: {proc.stderr.strip()}")
        payload = json.loads(proc.stdout.strip())
        return {
            "capability": capability,
            "organ_id": row["organ_id"],
            "args": str_args,
            "output": payload["output"],
            "route": route_dec,
            "tokens_used": 0,
            "mind_online": self.mind_status()["mind_online"],
        }

    @staticmethod
    def compose_anchors(
        anchor_paths: list[Path],
        *,
        bind_inputs: list[str | None] | None = None,
    ) -> dict[str, Any]:
        """Verify serial WH->BH interface compatibility across composed Anchor 2.0 contracts in sum(|A_i|) cases."""
        if len(anchor_paths) < 2:
            raise MantleError("compose_anchors requires at least 2 Anchor Code 2.0 files")
        rules = []
        for p in anchor_paths:
            if not p.is_file():
                raise MantleError(f"Anchor file not found: {p}")
            try:
                rules.append(parse_anchor(p.read_text(encoding="utf-8")))
            except ValueError as exc:
                raise MantleError(f"Invalid Anchor Code 2.0 in {p.name}: {exc}") from exc

        boundaries_checked: list[dict[str, Any]] = []
        for idx in range(len(rules) - 1):
            up, down = rules[idx], rules[idx + 1]
            req_port = bind_inputs[idx] if (bind_inputs and idx < len(bind_inputs)) else None
            port = req_port or next(iter(down.inputs.keys()))
            if port not in down.inputs:
                raise MantleError(f"Downstream Anchor {down.name} has no input named {port!r}")
            down_dom = set(down.inputs[port])
            reachable_out = sorted({out for out, _ in up.table.values()})
            missing = [o for o in up.outputs if o not in down_dom]
            if missing:
                raise MantleError(
                    f"Compositional boundary WH->BH mismatch: {up.name} declares outputs {missing} outside {down.name}.{port} domain {list(down.inputs[port])}"
                )
            boundaries_checked.append({
                "upstream": up.name,
                "downstream": down.name,
                "bound_input": port,
                "upstream_outputs": list(up.outputs),
                "reachable_outputs": reachable_out,
                "downstream_domain": list(down.inputs[port]),
                "interface_total": True,
            })

        modular_cases = sum(len(r.table) for r in rules)
        monolithic_cases = 1
        for r in rules:
            monolithic_cases *= len(r.table)
        return {
            "composed": True,
            "stages": [r.name for r in rules],
            "boundaries": boundaries_checked,
            "modular_verified_cases": modular_cases,
            "monolithic_product_cases": monolithic_cases,
            "case_reduction_factor": round(monolithic_cases / max(1, modular_cases), 3),
        }

    def resolve_or_grow_organ(self, capability: str, *, needed: bool = True) -> dict[str, Any]:
        """Check BODY -> NEST -> ECOSYSTEM first; grow a verified BioSoftware Organ ONLY when absent across all 3 tiers."""
        self._ensure_installed()
        hmap = self._load_map() or discover_nest(self.nest)
        tiers = hmap.get("tiers", {})
        if not tiers:
            hmap = discover_nest(self.nest)
            safe_write_private(self.map_path, canonical_bytes(hmap))
            tiers = hmap.get("tiers", {})

        # 1. Check already-admitted organs in BODY first
        with self.ticker._conn() as conn:
            existing_organ = conn.execute(
                "SELECT * FROM organs WHERE capability=? AND status='admitted'",
                (capability,),
            ).fetchone()

        if existing_organ is None and capability in ("cli_surface", "command_dispatch") and hmap.get("cli_unavailable_reason"):
            decision = anchor_fit("unavailable", needed)
            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO organs(
                            organ_id, capability, status, resolution_tier, provider_ref,
                            anchor_json, micro_path, revision, verified_at
                        ) VALUES (?, ?, ?, 'BODY', 'deferred_unprovisioned_host', ?, '', ?, ?)
                        """,
                        (
                            f"defer-{capability}", capability,
                            "deferred" if decision == "defer" else "stopped",
                            canonical_json({"finding": "unavailable", "needed": needed, "decision": decision, "reason": hmap["cli_unavailable_reason"]}),
                            hmap["host_revision"], time.time(),
                        ),
                    )
            return {
                "capability": capability,
                "finding": "unavailable",
                "needed": needed,
                "decision": decision,
                "tier": "BODY",
                "provider": "deferred_unprovisioned_host",
                "organ_built": False,
            }

        matched_tier: str | None = None
        provider_ref: str = ""
        if existing_organ:
            matched_tier = "BODY"
            provider_ref = f"organ:{existing_organ['organ_id']}"
        else:
            for tier_name in ("BODY", "NEST", "ECOSYSTEM"):
                tier_caps = tiers.get(tier_name, {})
                if capability in tier_caps:
                    matched_tier = tier_name
                    provider_ref = str(tier_caps[capability].get("provider", tier_name.lower()))
                    break

        if matched_tier is not None:
            decision = anchor_fit("verified", needed)
            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO organs(
                            organ_id, capability, status, resolution_tier, provider_ref,
                            anchor_json, micro_path, revision, verified_at
                        ) VALUES (?, ?, ?, ?, ?, '{}', '', ?, ?)
                        """,
                        (
                            f"reuse-{capability}", capability,
                            "reused" if decision == "reuse" else "stopped",
                            matched_tier, provider_ref, hmap["host_revision"], time.time(),
                        ),
                    )
            return {
                "capability": capability,
                "finding": "verified",
                "needed": needed,
                "decision": decision,
                "tier": matched_tier,
                "provider": provider_ref,
                "organ_built": False,
            }

        # Absent across BODY, NEST, and ECOSYSTEM -> Anchor A decides propose vs stop
        decision = anchor_fit("absent", needed)
        if decision != "propose":
            return {
                "capability": capability,
                "finding": "absent",
                "needed": needed,
                "decision": decision,
                "tier": "NONE",
                "organ_built": False,
            }

        code, cp_meta = self._synthesize_organ_code(capability)
        adm = self._admit_biosoftware_organ_unlocked(
            capability, code, host_revision=hmap["host_revision"], tier_label="GROWN_ORGAN", checkpoint_meta=cp_meta
        )
        return {
            "capability": capability,
            "finding": "absent",
            "needed": True,
            "decision": "propose",
            "tier": "GROWN_ORGAN",
            "organ_id": adm["organ_id"],
            "organ_built": True,
            "organ_path": adm["organ_path"],
            "biosoftware_verified": True,
        }

    # ------------------------------------------------------------------
    # PRIMER-Aligned Diplomatic Engrams (§5D / AppAI Diplomacy)
    # ------------------------------------------------------------------

    def diplomat_create(
        self,
        *,
        mission: str,
        target_hint: str = "",
        include_primer: bool = True,
        seqs: list[int] | None = None,
        lease_sec: int = 3600,
        budget: int = 400,
        capability: str | None = None,
        anchor_source: str | None = None,
        anchor_spec: dict[str, Any] | None = None,
        gate_spec: dict[str, Any] | None = None,
        out_path: Path | None = None,
    ) -> dict[str, Any]:
        """Build a PRIMER-aligned Diplomatic Engram (mantle-engram-v1) representing this NEST-bound AppAI externally."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            self.verify_nest_binding()
            ident = self._identity_row()
            if include_primer and not ident:
                raise MantleError("Personal activation required to endow a Diplomatic Engram with parent PRIMER")

            did = f"dip-{uuid.uuid4().hex[:10]}"
            self.reserve_energy(f"dip-{did}", "DIPLOMAT", "external", budget)
            cut, _ = self.ticker.head()
            expires_at = time.time() + lease_sec

            selected_records: list[dict[str, Any]] = []
            if seqs:
                with self.ticker._conn() as conn:
                    for s in seqs[:PASSIVE_ENGRAM_MAX_RECORDS]:
                        row = conn.execute("SELECT * FROM events WHERE seq=?", (int(s),)).fetchone()
                        if not row or row["permission_class"] == "sealed":
                            raise MantleError(f"Seq {s} is missing or sealed and cannot travel in a Diplomatic Engram")
                        selected_records.append({
                            "source_seq": int(row["seq"]),
                            "kind": row["kind"],
                            "subject": row["subject"],
                            "detail": row["detail"],
                            "digest": row["record_hash"],
                        })

            birth_id = ident["birth_id"] if ident else "developmental"
            owner = ident["owner"] if ident else self.nest.name
            primer = ident["primer"] if (ident and include_primer) else None
            primer_hash = sha256(primer.encode("utf-8")).hexdigest() if primer else None
            origin_digest = sha256(str(self.nest.resolve()).encode("utf-8")).hexdigest()[:16]

            with self.ticker._conn() as conn:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO projections(
                            projection_id, source_identity, source_cut, task, scope, primer,
                            grant_active, expires_at, budget_allocated, budget_used, status, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, 0, 'diplomat_active', ?)
                        """,
                        (did, birth_id, cut, mission, target_hint or "external", primer or "", expires_at, budget, time.time()),
                    )

            tissue_obj: dict[str, Any] = {"records": selected_records}
            if capability:
                tissue_obj["capability"] = capability
            if anchor_source is not None:
                parse_anchor(anchor_source)
                tissue_obj["anchor_source"] = anchor_source
            if anchor_spec is not None:
                conv_src = anchor_from_legacy_dict(anchor_spec)
                parse_anchor(conv_src)
                tissue_obj["anchor_spec"] = anchor_spec
                if "anchor_source" not in tissue_obj:
                    tissue_obj["anchor_source"] = conv_src
            if gate_spec is not None:
                tissue_obj["gate_spec"] = gate_spec

            capsule = build_engram_container(
                lineage={
                    "engram_id": did,
                    "diplomat_id": did,
                    "parent_birth_id": birth_id,
                    "owner": owner,
                    "origin_nest_digest": origin_digest,
                    "source_cut": cut,
                    "aligned_with_parent_primer": bool(primer),
                    "primer": primer,
                    "primer_sha256": primer_hash,
                    "nest_bound_parent_stayed_home": True,
                },
                tissue=tissue_obj,
                lease={
                    "mission": mission,
                    "target": target_hint or "external",
                    "expires_at": expires_at,
                    "budget_allocated": budget,
                    "budget_used": 0,
                },
                observations=[],
                compat_extras={
                    "diplomat_id": did,
                    "parent_birth_id": birth_id,
                    "parent_owner": owner,
                    "aligned_with_parent_primer": bool(primer),
                    "primer_sha256": primer_hash,
                    "mission": mission,
                    "target_hint": target_hint,
                    "capability": capability,
                },
            )
            dest = out_path or (self.mantle_dir / f"{did}.diplomat.png")
            raw_bytes = encode_engram_png(capsule) if dest.suffix.lower() == ".png" else canonical_bytes(capsule)
            safe_write_private(dest, raw_bytes)
            digest = sha256(raw_bytes).hexdigest()
            self.ticker.append_event(
                kind="diplomat_dispatched",
                subject=did,
                detail=f"Dispatched Diplomatic Engram aligned={bool(primer)} mission={mission[:80]}",
            )
            return {
                "diplomat_id": did,
                "parent_birth_id": birth_id,
                "aligned_with_parent_primer": bool(primer),
                "bundle": str(dest),
                "sha256": digest,
                "source_cut": cut,
                "budget": budget,
            }

    def diplomat_receive(
        self,
        engram_path: Path,
        *,
        expected_digest: str,
        response_note: str = "",
        out_pouch: Path | None = None,
    ) -> dict[str, Any]:
        """Verify & engage a foreign Diplomatic Engram without importing its host authority or overwriting own PRIMER."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            capsule, _ = parse_engram_container(
                engram_path.read_bytes(),
                expected_digest=expected_digest,
                require_unexpired=True,
            )
            lineage = capsule.get("lineage") or {}
            lease = capsule.get("lease") or {}
            did = str(lineage.get("diplomat_id") or lineage.get("engram_id") or capsule.get("diplomat_id") or "")
            parent_bid = str(lineage.get("parent_birth_id") or capsule.get("parent_birth_id") or "")
            primer_hash = lineage.get("primer_sha256") or capsule.get("primer_sha256")
            aligned = bool(lineage.get("aligned_with_parent_primer") or capsule.get("aligned_with_parent_primer"))
            mission = str(lease.get("mission") or capsule.get("mission") or "")
            if not did:
                raise MantleError("Diplomatic Engram missing diplomat_id")

            ev = self.ticker.append_event(
                stream="diplomacy",
                kind="diplomat_received",
                subject=did,
                detail=f"Received aligned={aligned} mission={mission[:80]}",
            )
            note_txt = response_note or f"Verified diplomatic engagement at {self.nest.name}"
            pouch = build_engram_container(
                lineage={
                    "engram_id": did,
                    "diplomat_id": did,
                    "parent_birth_id": parent_bid,
                    "primer_sha256": primer_hash,
                    "aligned_with_parent_primer": aligned,
                    "receiver": self.nest.name,
                },
                tissue={"records": []},
                lease=dict(lease, budget_used=64) if lease else None,
                observations=[
                    {
                        "seq": 1,
                        "kind": "diplomat_observation",
                        "payload": note_txt,
                        "effect_state": "observation_only",
                        "tokens_used": 64,
                        "receiver": self.nest.name,
                        "receiver_seq": ev["seq"],
                        "created_at": time.time(),
                    }
                ],
                compat_extras={
                    "diplomat_id": did,
                    "parent_birth_id": parent_bid,
                    "primer_sha256": primer_hash,
                    "receiver_nest": self.nest.name,
                    "receiver_seq": ev["seq"],
                    "mission": mission,
                    "status": "fulfilled_observation",
                    "response_note": note_txt,
                    "tokens_used": 64,
                },
            )
            dest = out_pouch or engram_path.with_suffix(".return.png" if engram_path.suffix.lower() == ".png" else ".return.json")
            pouch_bytes = encode_engram_png(pouch) if dest.suffix.lower() == ".png" else canonical_bytes(pouch)
            safe_write_private(dest, pouch_bytes)
            return {
                "diplomat_id": did,
                "aligned_with_parent_primer": aligned,
                "return_pouch": str(dest),
                "return_sha256": sha256(pouch_bytes).hexdigest(),
                "authority_granted": "NONE",
            }

    def diplomat_reconcile(self, pouch_path: Path, *, expected_digest: str, admit_organ: bool = False) -> dict[str, Any]:
        """Reconcile a returned Diplomatic Engram pouch into the parent NEST without overwriting newer state."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            self.verify_nest_binding()
            pouch, actual = parse_engram_container(pouch_path.read_bytes(), expected_digest=expected_digest, require_unexpired=False)
            lineage = pouch.get("lineage") or {}
            tissue = pouch.get("tissue") or {}
            lease = pouch.get("lease") or {}

            did = str(lineage.get("diplomat_id") or lineage.get("engram_id") or pouch.get("diplomat_id") or "")
            if not did:
                raise MantleError("Return Engram missing diplomat_id")
            parent_bid = str(lineage.get("parent_birth_id") or pouch.get("parent_birth_id") or "")
            p_hash = lineage.get("primer_sha256") or pouch.get("primer_sha256")

            with self.ticker._conn() as conn:
                proj = conn.execute("SELECT * FROM projections WHERE projection_id=?", (did,)).fetchone()
                if not proj:
                    raise MantleError(f"Unknown diplomat_id: {did}")
                if not int(proj["grant_active"]) or time.time() > float(proj["expires_at"]):
                    raise MantleError("Diplomatic grant revoked or expired")
                if parent_bid != proj["source_identity"]:
                    raise MantleError("Diplomatic return parent_birth_id mismatch")
                ident = self._identity_row()
                if ident and p_hash:
                    expected_p_hash = sha256(ident["primer"].encode("utf-8")).hexdigest()
                    if p_hash != expected_p_hash:
                        raise MantleError("Diplomatic PRIMER alignment mismatch on return")
                if "transition_tensor" in tissue:
                    profile = anchor_tensor(parse_anchor(tissue.get("anchor_source", "")))
                    if canonical_json(profile) != canonical_json(tissue["transition_tensor"]):
                        raise MantleError("Returned transition tensor disagrees with Anchor")
                    code = tissue.get("compiled_code", "")
                    literals = {node.targets[0].id: ast.literal_eval(node.value)
                                for node in ast.parse(code).body if isinstance(node, ast.Assign)
                                and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                                and node.targets[0].id in ("ANCHOR_SOURCE", "TRANSITION_TENSOR")}
                    if (literals.get("ANCHOR_SOURCE") != tissue["anchor_source"] or
                            canonical_json(literals.get("TRANSITION_TENSOR")) != canonical_json(profile)):
                        raise MantleError("Returned code and transition tensor disagree")
                raw_tokens = pouch.get("tokens_used", lease.get("budget_used", 0))
                tokens_used = min(int(proj["budget_allocated"]), max(0, int(raw_tokens)))
                with conn:
                    conn.execute(
                        "UPDATE projections SET budget_used=?, status='reconciled' WHERE projection_id=?",
                        (tokens_used, did),
                    )
            settlement = self.settle_energy(f"dip-{did}", tokens_used, 0)
            ev = self.ticker.append_event(
                stream="diplomacy",
                kind="diplomat_reconciled",
                subject=did,
                detail=canonical_json({
                    "receiver": pouch.get("receiver_nest") or lineage.get("receiver"),
                    "status": pouch.get("status"),
                    "note": pouch.get("response_note"),
                }),
                event_id=f"dip-ret-{did}-{actual[:12]}",
            )

            admitted_organ = None
            compiled_code = tissue.get("compiled_code") or pouch.get("compiled_code")
            if admit_organ and compiled_code:
                expected_code_sha = tissue.get("code_sha256") or pouch.get("compiled_code_sha256")
                if expected_code_sha:
                    actual_code_sha = sha256(compiled_code.encode("utf-8")).hexdigest()
                    if actual_code_sha != expected_code_sha:
                        raise MantleError(f"Compiled BioSoftware digest mismatch: {actual_code_sha} != {expected_code_sha}")
                cap = str(tissue.get("capability") or pouch.get("capability") or "compiled_organ")
                bin_src = tissue.get("binary_anchor_source")
                shield = str(tissue.get("shield") or pouch.get("shield") or "observe")
                cp_meta = None
                if isinstance(bin_src, str) and bin_src.strip():
                    bin_rule = parse_anchor(bin_src)
                    wiring = tissue.get("wiring")
                    if isinstance(wiring, dict):
                        circ = Circuit(G, tuple(tuple(g) for g in wiring["gates"]), tuple(wiring["registers"]), int(wiring["output"]), bool(wiring.get("heart", True)))
                        proof = verify_anchor(bin_rule, circ)
                        if not proof["equivalent"]:
                            raise MantleError(f"Refused Compiled Organ failing BFS Anchor equivalence: {proof}")
                    imm_cert = tissue.get("immunity_certificate")
                    if isinstance(imm_cert, dict):
                        try:
                            verify_portfolio(imm_cert, [(f"{cap}.anchor", bin_src)])
                        except ValueError as exc:
                            raise MantleError(f"Refused Compiled Organ failing zero-trust Immunity audit: {exc}") from exc
                    cp_meta = {
                        "binary_anchor_source": bin_src,
                        **({"transition_tensor": profile} if "transition_tensor" in tissue else {}),
                        "wiring": wiring or {},
                        "shield": shield,
                        "checkpoint_bits": 0 if shield == "observe" else len(codebook(len(bin_rule.binary()))[0]),
                    }
                hmap = self._load_map() or discover_nest(self.nest)
                admitted_organ = self._admit_biosoftware_organ_unlocked(
                    cap,
                    compiled_code,
                    host_revision=hmap["host_revision"],
                    tier_label="THE_COMPILER_ORGAN",
                    anchor_summary={
                        "source": "TheCompiler_Engram",
                        "code_sha256": expected_code_sha,
                        "circuit_signature": tissue.get("circuit_signature"),
                        "shield": shield,
                    },
                    checkpoint_meta=cp_meta,
                )

            self._refresh_context_projection()
            out: dict[str, Any] = {
                "diplomat_id": did,
                "reconciled": True,
                "event_seq": ev["seq"],
                "dedup": ev["dedup"],
                "settlement": settlement,
            }
            if admitted_organ is not None:
                out["organ_admitted"] = admitted_organ
            return out

    # ------------------------------------------------------------------
    # Autonomous End-to-End AppAI Constructor (Beats 0 .. 7)
    # ------------------------------------------------------------------

    def autonomize(
        self,
        *,
        owner: str | None = None,
        persona: str | None = None,
        purpose: str | None = None,
        adapter_path: Path | None = None,
        adapter_digest: str | None = None,
        isolated_home: Path | None = None,
    ) -> dict[str, Any]:
        """Independently transform any host NEST into a qualified, born AppAI."""
        sandbox_home = isolated_home or (self.mantle_dir / "sandbox_home")

        # Beat 0: Bootstrap, Brain pin verification, Anchor checks
        install_res = self.install()
        hmap = self._load_map() or self.discover()

        # Beat 1: Register discovered obligations
        obl_id = f"obl-host-{hmap['project_name']}"
        with self.ticker._conn() as conn:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO obligations(
                        id, scope, conditions, expected, allowed_effects, prerequisites,
                        preserve_props, check_ref, evidence_ref, status, priority, created_at, updated_at
                    ) VALUES (?, ?, 'clean_sandbox_home', 'cli_help_and_workflows_match_baseline',
                              'read_and_sandbox_cli', 'brain_verified', 'native_behavior_and_detach_parity',
                              'challenge_4way', 'pending', 'open', 1, ?, ?)
                    """,
                    (obl_id, str(self.nest), time.time(), time.time()),
                )

        # Beat 2: Independent root inspection / native baseline
        root_probe = self.inspect_root(isolated_home=sandbox_home)
        hmap = self._load_map() or hmap

        # Beat 2b: Three-tier capability resolution (BODY -> NEST -> ECOSYSTEM -> grow BioSoftware Organ only if absent)
        desired_caps = [
            "cli_surface",
            "extension_hook",
            "tool_registry",
            "cognition_transport",
            "python_runtime",
            "sqlite_storage",
            "freshness_reconciler",
            "startle_reflex_gate",
        ]
        if (self.nest / ".git").exists():
            desired_caps.append("vcs_git")
        cap_resolution = [self.resolve_or_grow_organ(cap, needed=True) for cap in desired_caps]

        # Beat 3: Attach reversible nerves + optional cooperative developmental MIND consultation
        connect_res = self.connect(plugin_home=sandbox_home)
        dev_proposal = None
        if adapter_path is not None and adapter_digest is not None:
            dev_proposal = self.invoke_broker(
                role="MIND",
                adapter_path=adapter_path,
                expected_digest=adapter_digest,
                task=f"Qualify primary workflow of {hmap['project_name']}",
                purpose=purpose or f"Build AppAI for {hmap['project_name']}",
                evidence={
                    "S": hmap["S_count"],
                    "M": hmap["M_count"],
                    "G": hmap["G_count"],
                    "entrypoints": [e["name"] for e in hmap["entrypoints"]],
                    "cli_cmds": root_probe["discovered_cli_commands"][:10],
                },
            )

        # Beat 4: 4-way Challenge (baseline, attached, observer fault, detach parity)
        challenge_res = self.challenge(isolated_home=sandbox_home)
        if not challenge_res["passed"]:
            raise MantleError(f"Autonomous 4-way challenge failed: {challenge_res}")
        hmap = self._load_map() or hmap

        with self.ticker._conn() as conn:
            with conn:
                conn.execute(
                    "UPDATE obligations SET status='verified', evidence_ref=?, updated_at=? WHERE id=?",
                    (canonical_json(challenge_res), time.time(), obl_id),
                )

        # Beat 5: Compile shared Face procedures & verify demonstrate
        procs = self.compile_face_procedures(hmap)
        face_demo = self.face_action("demonstrate", task_name=procs[0]["name"], isolated_home=sandbox_home)

        # Beat 6: Qualify & Atomic Personal Activation (Birth)
        qual = self.qualify()
        if not qual["qualified"]:
            raise MantleError(f"Qualification gate rejected birth: {qual}")
        eff_owner = owner or f"{hmap['project_name']}-appai"
        eff_persona = persona or (
            f"Steward of {hmap['project_name']}. Separate observation from inference, "
            f"preserve native host workflows, verify receiver receipts, and hold ungranted effects."
        )
        birth_res = self.activate(owner=eff_owner, persona=eff_persona, local_custody=True)

        # Beat 7: First Personal Wake, optional PRIMER-first BODY/MIND check & Prediction
        personal_beat = self.beat(cause="natural")
        personal_call = None
        if adapter_path is not None and adapter_digest is not None:
            personal_call = self.invoke_broker(
                role="BODY",
                adapter_path=adapter_path,
                expected_digest=adapter_digest,
                task=f"Confirm post-birth readiness for {hmap['project_name']}",
                purpose="First personal BODY judgment",
                evidence={"birth_id": birth_res["birth_id"], "revision": hmap["host_revision"]},
            )
        pred_res = self.add_prediction(
            pred_id="pred-initial-help",
            signal="cli_help_exit",
            predicted_value="0",
            assumptions="Host environment and .venv remain intact",
            due_at=time.time() + NATURAL_CADENCE_SEC,
        )

        imm_summary = self.immunity_plan()

        report = {
            "appai_created": True,
            "heart_version": HEART_VERSION,
            "genesis_core_sha256": GENESIS_CORE_SHA256,
            "nest": str(self.nest),
            "project_name": hmap["project_name"],
            "host_revision": hmap["host_revision"],
            "install": install_res,
            "discovery": {
                "S": hmap["S_count"],
                "M": hmap["M_count"],
                "G": hmap["G_count"],
                "plugin_conventions": hmap["plugin_conventions"],
                "entrypoints": hmap["entrypoints"],
            },
            "root_probe": {
                "returncode": root_probe["returncode"],
                "elapsed_ms": root_probe["elapsed_ms"],
                "cli_commands": root_probe["discovered_cli_commands"],
            },
            "tiers": hmap.get("tiers", {}),
            "substrate_economy": hmap.get("substrate_economy", {}),
            "capability_resolution": cap_resolution,
            "nest_binding": self.nest_status(),
            "mind_status": self.mind_status(),
            "nerves": connect_res,
            "developmental_proposal": dev_proposal,
            "challenge": challenge_res,
            "face_demonstration": face_demo,
            "qualification": qual,
            "birth": birth_res,
            "first_personal_beat": personal_beat,
            "first_personal_call": personal_call,
            "initial_prediction": pred_res,
            "immunity": imm_summary,
            "energy": self.energy_status(),
        }
        safe_write_private(self.report_path, canonical_bytes(report))
        self._refresh_context_projection()
        return report

    # ------------------------------------------------------------------
    # MIND Online/Offline State, Custody Vault & NEST Startle Autonomics
    # ------------------------------------------------------------------

    _DROP_NOTE_EXACT = {"note.txt", "note.md", "inbox.txt", "inbox.md", "to_mantle.txt", "to_compiler.txt"}

    def mind_status(self) -> dict[str, Any]:
        """Return whether high-level MIND cognition is online or shut down (BODY remains independent)."""
        online = self.ticker.get_meta("mind_online", "1") == "1" if self.ticker.db_path.is_file() else True
        return {"mind_online": online, "body_independent": True}

    def set_mind_state(self, online: bool) -> dict[str, Any]:
        """Toggle MIND online/offline state without degrading independent BODY functions."""
        self._ensure_installed()
        self.ticker.set_meta("mind_online", "1" if online else "0")
        self.ticker.append_event(
            kind="mind_state",
            subject="mind",
            detail=f"MIND set {'online' if online else 'offline'} (BODY remains independent)",
        )
        self._refresh_context_projection()
        return self.mind_status()

    def seal_vault_secret(
        self,
        key_name: str,
        plaintext: str,
        source_ref: str = "nest_note",
        passphrase: str | None = None,
    ) -> dict[str, Any]:
        """Encrypt and store a discovered secret under the private Body Key (never written unsealed)."""
        self._ensure_installed()
        sealed_box = self.custody.seal_secret(plaintext, passphrase=passphrase)
        with self.ticker._conn() as conn:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO vault_secrets(key_name, sealed_box, source_ref, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (key_name, sealed_box, source_ref, time.time()),
                )
        return {"key_name": key_name, "sealed": True, "source_ref": source_ref}

    def unseal_vault_secret(self, key_name: str, passphrase: str | None = None) -> str:
        """Decrypt a sealed secret from Custody Vault using the private Body Key."""
        self._ensure_installed()
        with self.ticker._conn() as conn:
            row = conn.execute("SELECT sealed_box FROM vault_secrets WHERE key_name=?", (key_name,)).fetchone()
        if not row:
            raise MantleError(f"Secret {key_name!r} not found in Custody Vault")
        return self.custody.unseal_secret(row["sealed_box"], passphrase=passphrase)

    @classmethod
    def _is_nest_drop_note(cls, path: Path) -> bool:
        if not path.is_file():
            return False
        name_l = path.name.lower()
        return (
            name_l in cls._DROP_NOTE_EXACT
            or name_l.endswith(".note.txt")
            or name_l.endswith(".mantle.txt")
        )

    def _inspect_and_redact_note(self, rel_path: str, human_segment: str) -> tuple[str, list[str], list[str]]:
        """Extract/seal credentials via Body Key Custody and parse structured DATA/FACT/CONFIG/GOAL lines."""
        sealed_keys: list[str] = []
        sanitized = human_segment
        can_seal = (self._identity_row() is not None)

        def _redact_secret(kname: str, val: str) -> str:
            if can_seal:
                try:
                    self.seal_vault_secret(kname, val, source_ref=rel_path)
                    if kname not in sealed_keys:
                        sealed_keys.append(kname)
                    return f"[SEALED_IN_CUSTODY:{kname}]"
                except CustodyError:
                    if kname not in sealed_keys:
                        sealed_keys.append(f"{kname}(locked)")
                    return f"[REDACTED_CUSTODY_LOCKED:{kname}]"
            sealed_keys.append(f"{kname}(pre_birth)")
            return f"[REDACTED_PRE_BIRTH:{kname}]"

        kv_pat = re.compile(r"(?m)^(\s*([A-Z][A-Z0-9_]*(?:API_KEY|SECRET|TOKEN|PASSWORD))\s*[:=]\s*)(\S+)(\s*)$")

        def _kv_sub(m: re.Match[str]) -> str:
            marker = _redact_secret(m.group(2), m.group(3))
            return f"{m.group(1)}{marker}{m.group(4)}"

        sanitized = kv_pat.sub(_kv_sub, sanitized)

        sk_idx = 0
        sk_pat = re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b")

        def _sk_sub(m: re.Match[str]) -> str:
            nonlocal sk_idx
            sk_idx += 1
            return _redact_secret(f"INLINE_SECRET_{sk_idx}", m.group(0))

        sanitized = sk_pat.sub(_sk_sub, sanitized)

        extracted_data: list[str] = []
        for dm in re.finditer(r"(?mi)^\s*(DATA|FACT|CONFIG|GOAL)\s*:\s*(.+)$", sanitized):
            entry = f"{dm.group(1).upper()}: {dm.group(2).strip()}"
            extracted_data.append(entry)
            self.ticker.append_event(
                kind="note",
                subject=f"nest_data:{rel_path}",
                detail=entry,
            )

        return sanitized.strip(), sealed_keys, extracted_data

    def sense_nest_notes(
        self,
        *,
        adapter_path: Path | None = None,
        expected_digest: str | None = None,
    ) -> dict[str, Any]:
        """Sense human drop-notes in NEST root; raise Startle Beat -> BODY instructions -> MIND reply."""
        self._ensure_installed()
        self.verify_nest_binding()

        candidates = sorted((p for p in self.nest.iterdir() if self._is_nest_drop_note(p)), key=lambda x: x.name.lower())
        mind_online = self.mind_status()["mind_online"]
        mind_ready = bool(mind_online and adapter_path is not None and expected_digest is not None)

        events_out: list[dict[str, Any]] = []
        startled = False

        for fpath in candidates:
            rel = fpath.name
            cur_sha = file_sha256(fpath)
            with self.ticker._conn() as conn:
                row = conn.execute("SELECT * FROM nest_notes WHERE rel_path=?", (rel,)).fetchone()

            digest_changed = (row is None) or (cur_sha != row["last_seen_sha256"])
            self_authored = (row is not None) and (cur_sha == row["last_authored_sha256"])
            pending_duty = int(row["pending_duty_seq"]) if row else 0
            last_beat_seq = int(row["last_beat_seq"]) if row else 0

            if not digest_changed and pending_duty == 0:
                if _runtime_anchor("startle-reflex").evaluate("no", "no", "no", "yes" if mind_ready else "no")[0] == "IGNORE":
                    continue
            if digest_changed and self_authored and pending_duty == 0:
                if _runtime_anchor("startle-reflex").evaluate("yes", "yes", "no", "yes" if mind_ready else "no")[0] == "IGNORE":
                    continue

            sanitized_text = ""
            body_summary: dict[str, Any] = {}
            beat_seq = last_beat_seq

            if digest_changed and not self_authored:
                raw_text = fpath.read_text(encoding="utf-8", errors="replace")
                if "--- [/MantleOS MIND Reply] ---" in raw_text:
                    human_segment = raw_text.rsplit("--- [/MantleOS MIND Reply] ---", 1)[-1].strip()
                else:
                    human_segment = raw_text.strip()

                sanitized_text, sealed_keys, extracted_data = self._inspect_and_redact_note(rel, human_segment)
                startle_dec = _runtime_anchor("startle-reflex").evaluate(
                    "yes",
                    "no",
                    "yes" if sealed_keys else "no",
                    "yes" if mind_ready else "no",
                )[0]
                if startle_dec == "IGNORE":
                    continue
                body_summary = {
                    "file": rel,
                    "sealed_keys": sealed_keys,
                    "extracted_data": extracted_data,
                    "note_chars": len(sanitized_text),
                }
                self.ticker.append_event(
                    stream="body",
                    kind="body_instruction",
                    subject=rel,
                    detail=canonical_json(body_summary),
                )
                self.record_pressure(
                    pid="pain-startle-nest",
                    kind="pain",
                    source=rel,
                    severity=8,
                    relief_condition="mind_note_answered",
                    event_id=f"startle-{rel}-{cur_sha[:12]}",
                )
                # Unscheduled Startle Heartbeat (outside writer_guard)
                beat_res = self.beat(cause="startle")
                beat_seq = int(beat_res["beat_seq"])
                startled = True
            elif pending_duty > 0:
                if not mind_ready:
                    events_out.append({
                        "file": rel,
                        "action": "HOLD_PENDING_DUTY",
                        "pending_duty_seq": pending_duty,
                        "beat_seq": beat_seq,
                    })
                    continue
                with self.ticker._conn() as conn:
                    drow = conn.execute("SELECT detail FROM events WHERE seq=?", (pending_duty,)).fetchone()
                if drow:
                    try:
                        saved = json.loads(drow["detail"])
                        sanitized_text = str(saved.get("sanitized_text", ""))
                        body_summary = saved.get("body_instructions") or {}
                    except Exception:
                        sanitized_text = fpath.read_text(encoding="utf-8", errors="replace").strip()

            route_dec = anchor_route("allow", "create", True, mind_ready)
            if route_dec == "MIND_CALL" and adapter_path is not None and expected_digest is not None:
                cog = self.invoke_broker(
                    role="MIND",
                    adapter_path=adapter_path,
                    expected_digest=expected_digest,
                    task=f"Respond to human NEST drop-note in {rel}",
                    purpose="Startle reflex MIND answer & custodian confirmation",
                    evidence={
                        "note_file": rel,
                        "human_note": sanitized_text[:400],
                        "body_instructions": body_summary,
                        "startle_beat_seq": beat_seq,
                    },
                )
                proposal_txt = str(cog["reply"]["proposal"]).strip()
                reply_block = (
                    f"\n\n--- [MantleOS MIND Reply · beat #{beat_seq}] ---\n"
                    f"{proposal_txt}\n"
                    f"--- [/MantleOS MIND Reply] ---\n"
                )
                # Effect Protocol: prepare -> atomic append -> verify read-back -> settle
                intent_id = f"note-reply-{uuid.uuid4().hex[:10]}"
                hmap = self._load_map() or {}
                rev = hmap.get("host_revision", "unmapped")
                eff_ev = self.ticker.append_event(
                    kind="effect_intent",
                    subject=rel,
                    detail=canonical_json({"intent_id": intent_id, "action": "append_mind_reply", "beat_seq": beat_seq}),
                    revision=rev,
                )
                with writer_guard(self.lock_path):
                    with self.ticker._conn() as conn:
                        with conn:
                            conn.execute(
                                """
                                INSERT INTO effects(
                                    intent_id, event_seq, target, revision, grant_ref,
                                    expected_consequence, reservation, attempt_id, actual_cost,
                                    state, receipt_json, updated_at
                                ) VALUES (?, ?, ?, ?, 'nest-note-reply', ?, 0, ?, ?, 'dispatched', '{}', ?)
                                """,
                                (
                                    intent_id, eff_ev["seq"], rel, rev,
                                    "appended_reply_verified", f"att-{intent_id}",
                                    int(cog["reply"]["input"]) + int(cog["reply"]["output"]), time.time(),
                                ),
                            )
                    prior_bytes = fpath.read_bytes()
                    new_bytes = prior_bytes + reply_block.encode("utf-8")
                    tmp_note = fpath.with_suffix(fpath.suffix + f".tmp-{os.getpid()}")
                    tmp_note.write_bytes(new_bytes)
                    os.replace(tmp_note, fpath)
                    readback = fpath.read_bytes()
                    if readback != new_bytes:
                        raise MantleError(f"Read-back mismatch appending MIND reply to {rel}")
                    new_sha = sha256(readback).hexdigest()

                    if pending_duty > 0:
                        self.ticker.append_event(
                            kind="closed",
                            subject=f"nest_note:{rel}",
                            detail="Answered human NEST note via MIND",
                            supersedes=pending_duty,
                        )
                    self.relieve_pressure("pain-startle-nest", f"Answered {rel} at beat #{beat_seq}")
                    with self.ticker._conn() as conn:
                        with conn:
                            conn.execute(
                                "UPDATE effects SET state='settled', receipt_json=?, updated_at=? WHERE intent_id=?",
                                (canonical_json({"file": rel, "sha256": new_sha, "reply_chars": len(proposal_txt)}), time.time(), intent_id),
                            )
                            conn.execute(
                                """
                                INSERT OR REPLACE INTO nest_notes(
                                    rel_path, last_seen_sha256, last_authored_sha256, pending_duty_seq, last_beat_seq, updated_at
                                ) VALUES (?, ?, ?, 0, ?, ?)
                                """,
                                (rel, new_sha, new_sha, beat_seq, time.time()),
                            )
                    self._refresh_context_projection()

                events_out.append({
                    "file": rel,
                    "action": "STARTLE_AND_ANSWERED",
                    "beat_seq": beat_seq,
                    "sealed_keys": body_summary.get("sealed_keys", []),
                    "reply_excerpt": proposal_txt[:160],
                    "new_sha256": new_sha,
                })
            else:
                # MIND offline or no adapter: BODY holds note cleanly as an open duty
                if pending_duty == 0:
                    d_ev = self.ticker.append_event(
                        kind="duty",
                        subject=f"nest_note:{rel}",
                        detail=canonical_json({
                            "sanitized_text": sanitized_text,
                            "body_instructions": body_summary,
                            "reason": "MIND offline or adapter absent",
                        }),
                    )
                    pending_duty = int(d_ev["seq"])
                with self.ticker._conn() as conn:
                    with conn:
                        conn.execute(
                            """
                            INSERT OR REPLACE INTO nest_notes(
                                rel_path, last_seen_sha256, last_authored_sha256, pending_duty_seq, last_beat_seq, updated_at
                            ) VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                rel,
                                cur_sha,
                                row["last_authored_sha256"] if row else "",
                                pending_duty,
                                beat_seq,
                                time.time(),
                            ),
                        )
                self._refresh_context_projection()
                events_out.append({
                    "file": rel,
                    "action": "STARTLE_HELD_DUTY",
                    "beat_seq": beat_seq,
                    "pending_duty_seq": pending_duty,
                    "sealed_keys": body_summary.get("sealed_keys", []),
                })

        return {
            "scanned_files": len(candidates),
            "startled": startled,
            "mind_online": mind_online,
            "events": events_out,
        }

    def _collect_immunity_sources(self) -> list[tuple[str, str]]:
        """Collect canonical Genesis binary immune machines plus any binary admitted organs."""
        baseline_names = ("parity", "remember", "rhythm", "count-four", "fourth", "inbox", "echo", "long-reset")
        sources: list[tuple[str, str]] = [(name, EMBEDDED_ANCHORS[name]) for name in baseline_names]
        seen_srcs = {src.strip() for _, src in sources}
        with self.ticker._conn() as conn:
            rows = conn.execute(
                "SELECT capability, anchor_source FROM organ_checkpoints ORDER BY capability"
            ).fetchall()
        for row in rows:
            raw_src = str(row["anchor_source"] or "")
            src_key = raw_src.strip()
            cap = str(row["capability"])
            if not src_key or src_key in seen_srcs:
                continue
            rule = parse_anchor(raw_src)
            if list(rule.inputs.values()) == [("0", "1")] and len(rule.states) <= 4:
                sources.append((f"organ:{cap}", raw_src))
                seen_srcs.add(src_key)
        return sources

    def immunity_plan(self, *, budget: int | None = None, deadline: int | None = None, petals: int = 3) -> dict[str, Any]:
        """Compute exact fault-tolerant Immunity portfolio certificate under bit budget & observation deadline."""
        self._ensure_installed()
        if petals < 3:
            raise MantleError("Expected at least three petals")
        eff_budget = int(budget if budget is not None else self.ticker.get_meta("immunity_budget_bits", "24"))
        eff_deadline = int(deadline if deadline is not None else self.ticker.get_meta("immunity_deadline", "16"))
        with writer_guard(self.lock_path):
            if budget is not None:
                self.ticker.set_meta("immunity_budget_bits", str(eff_budget))
            if deadline is not None:
                self.ticker.set_meta("immunity_deadline", str(eff_deadline))
            named_sources = self._collect_immunity_sources()
            doc = portfolio_certificate(named_sources, budget=eff_budget, deadline=eff_deadline)
            cert_path = self.mantle_dir / "immunity_certificate.json"
            sources_path = self.mantle_dir / "immunity_sources.json"
            safe_write_private(cert_path, canonical_bytes(doc))
            safe_write_private(sources_path, canonical_bytes([[n, s] for n, s in named_sources]))

            # Sync selected shield allocations back into organ_checkpoints by anchor SHA-256 (covers both custom & reused baseline fixtures)
            alloc_sel = doc["allocation"]["selection"]
            code_map = doc["codebooks"]
            now = time.time()
            sha_alloc: dict[str, tuple[str, int]] = {}
            for item, sel_shield in zip(doc["items"], alloc_sel):
                width = int(code_map[str(len(item["rows"]))][sel_shield]["width"]) if sel_shield != "observe" else 0
                sha_alloc[str(item["sha256"])] = (sel_shield, width)
            synced_organs: dict[str, str] = {}
            with self.ticker._conn() as conn:
                oc_rows = conn.execute("SELECT capability, anchor_source FROM organ_checkpoints ORDER BY capability").fetchall()
                with conn:
                    for oc in oc_rows:
                        oc_sha = sha256(str(oc["anchor_source"]).encode("utf-8")).hexdigest()
                        if oc_sha in sha_alloc:
                            sel_shield, width = sha_alloc[oc_sha]
                            conn.execute(
                                "UPDATE organ_checkpoints SET shield=?, checkpoint_bits=?, updated_at=? WHERE capability=?",
                                (sel_shield, width, now, oc["capability"]),
                            )
                            synced_organs[str(oc["capability"])] = sel_shield

            self.ticker.append_event(
                kind="immunity_plan",
                subject="immunity-portfolio",
                detail=canonical_json({
                    "budget": eff_budget,
                    "deadline": eff_deadline,
                    "used": doc["allocation"]["used"],
                    "score": doc["allocation"]["score"],
                    "maximum": doc["allocation"]["maximum"],
                    "items": [it["source"] for it in doc["items"]],
                    "selection": alloc_sel,
                    "synced_organs": synced_organs,
                    "cert_sha256": sha256(cert_path.read_bytes()).hexdigest(),
                }),
            )
            audit = verify_portfolio(doc, source_pairs=named_sources)
            # Detect shared fragility cores across tiers/organs via Genesis sunflower helper
            dep_sets: dict[str, set[str]] = {}
            hmap = self._load_map() or {}
            for tname, slots in (hmap.get("tiers") or {}).items():
                for slot_cap, info in (slots or {}).items():
                    prov = str((info or {}).get("provider", ""))
                    if prov:
                        dep_sets[f"{tname}:{slot_cap}"] = {f"tier:{tname}", f"provider:{prov}", "scope:host_tier"}
            for oc in oc_rows:
                oc_cap = str(oc["capability"])
                oc_sh = synced_organs.get(oc_cap, "observe")
                dep_sets[f"organ:{oc_cap}"] = {f"shield:{oc_sh}", "kind:binary_continuity", "scope:body"}
            fragility_sunflowers = find_sunflower_cores(dep_sets, petals)
        return {
            "certificate_path": str(cert_path),
            "profile": doc["profile"],
            "allocation": doc["allocation"],
            "items": [
                {"source": it["source"], "anchor": it["anchor"], "states": len(it["rows"]), "shield": sh}
                for it, sh in zip(doc["items"], alloc_sel)
            ],
            "synced_organs": synced_organs,
            "fragility_sunflowers": fragility_sunflowers,
            "sunflower_saturation": sunflower_saturation(dep_sets, petals),
            "audit": audit,
        }

    def immunity_verify(
        self,
        cert_path: Path | None = None,
        *,
        dual_kernel: bool = False,
        js_verifier: Path | None = None,
    ) -> dict[str, Any]:
        """Independently replay and audit .mantle/immunity_certificate.json (optionally across Python + Node kernels)."""
        self._ensure_installed()
        cpath = cert_path or (self.mantle_dir / "immunity_certificate.json")
        if not cpath.exists():
            raise MantleError(f"Immunity certificate not found: {cpath}")
        try:
            doc = json.loads(cpath.read_text(encoding="utf-8"))
        except Exception as exc:
            raise MantleError(f"Unreadable immunity certificate {cpath}: {exc}") from exc

        profile = doc.get("profile")
        spath = self.mantle_dir / "immunity_sources.json"
        source_pairs: list[tuple[str, str]] | None = None
        if profile != "genesis-immunity-v1":
            saved_sources: dict[str, str] = {}
            if spath.exists():
                try:
                    for n, s in json.loads(spath.read_text(encoding="utf-8")):
                        saved_sources[str(n)] = str(s)
                except Exception:
                    saved_sources = {}
            with self.ticker._conn() as conn:
                oc_rows = conn.execute("SELECT capability, anchor_source FROM organ_checkpoints").fetchall()
            organ_sources = {f"organ:{r['capability']}": str(r["anchor_source"]) for r in oc_rows}
            source_pairs = []
            for item in doc.get("items", []):
                sname = str(item.get("source", ""))
                if sname in EMBEDDED_ANCHORS:
                    source_pairs.append((sname, EMBEDDED_ANCHORS[sname]))
                elif sname in organ_sources:
                    source_pairs.append((sname, organ_sources[sname]))
                elif sname in saved_sources:
                    source_pairs.append((sname, saved_sources[sname]))
                else:
                    raise MantleError(f"Certificate references unknown anchor source: {sname}")

        try:
            audit = verify_portfolio(doc, source_pairs=source_pairs)
        except Exception as exc:
            self.ticker.append_event(
                kind="immunity_audit_failed",
                subject=str(cpath.name),
                detail=str(exc),
            )
            raise MantleError(f"Immunity certificate audit failed: {exc}") from exc

        kernels_verified = ["python:genesis.audit"]
        js_audit: dict[str, Any] | None = None
        if dual_kernel:
            candidates = [js_verifier] if js_verifier is not None else [
                self.nest / "lab" / "verify_immunity.mjs",
                Path(__file__).resolve().parent.parent / "lab" / "verify_immunity.mjs",
            ]
            mjs_path = next((p for p in candidates if p is not None and p.is_file()), None)
            if mjs_path is None:
                raise MantleError("Dual-kernel verification requested, but lab/verify_immunity.mjs was not found")
            node_bin = shutil.which("node")
            if not node_bin:
                raise MantleError("Dual-kernel verification requested, but Node.js executable 'node' was not found")
            cmd = [node_bin, str(mjs_path), str(cpath)]
            if spath.is_file():
                cmd.append(str(spath))
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=20)
            if proc.returncode != 0:
                self.ticker.append_event(
                    kind="immunity_audit_failed",
                    subject="dual-kernel-node",
                    detail=proc.stderr.strip() or proc.stdout.strip(),
                )
                raise MantleError(f"Dual-kernel Node verifier rejected certificate: {proc.stderr.strip() or proc.stdout.strip()}")
            js_audit = json.loads(proc.stdout.strip())
            if js_audit.get("verdict") != "verified":
                raise MantleError(f"Dual-kernel Node verifier returned unexpected verdict: {js_audit}")
            kernels_verified.append("node:lab/verify_immunity.mjs")

        out: dict[str, Any] = {
            "certificate_path": str(cpath),
            "cert_sha256": file_sha256(cpath),
            "allocation": doc["allocation"],
            "kernels_verified": kernels_verified,
            "audit": audit,
        }
        if js_audit is not None:
            out["js_audit"] = js_audit
        return out

    def _checkpoint_rule(self, capability):
        anchor_src = ""
        stored_shield = None
        with self.ticker._conn() as conn:
            row = conn.execute(
                "SELECT anchor_source, shield FROM organ_checkpoints WHERE capability=?",
                (capability,),
            ).fetchone()
        if row:
            anchor_src = str(row["anchor_source"])
            stored_shield = str(row["shield"])
        elif capability in EMBEDDED_ANCHORS:
            anchor_src = EMBEDDED_ANCHORS[capability]
        else:
            raise MantleError(f"No binary checkpoint metadata found for organ '{capability}'")

        rule = parse_anchor(anchor_src)
        if list(rule.inputs.values()) != [("0", "1")]:
            raise MantleError(f"Organ '{capability}' anchor is symbolic, not binary Continuity G+H")
        return rule, stored_shield, bool(row)

    def replay_cut(self, capability: str, word: str, tick: int | None = None,
                   *, ticks: list[int] | None = None) -> dict:
        self._ensure_installed()
        rule, _, _ = self._checkpoint_rule(capability)
        if tick is not None and ticks is not None:
            raise MantleError("Choose a single tick or a batch")
        index = ReplayIndex(rule.binary(), word)
        report = index.cut(tick) if ticks is None else index.cuts(ticks)
        return dict(capability=capability, **report)

    def organ_recover(
        self,
        capability: str,
        *,
        word: str,
        signal: str,
        decode_mode: str = "unique",
        fault: str = "none",
        shield: str | None = None,
    ) -> dict[str, Any]:
        """Execute protected Continuity checkpoint recovery for a binary BioSoftware Organ across MIND outages."""
        self._ensure_installed()
        rule, stored_shield, row = self._checkpoint_rule(capability)
        rows = rule.binary()
        circuit, info = synthesize(rows, rule.bits, rule.gates)
        if circuit is None:
            raise MantleError(f"Organ circuit synthesis failed: {info.get('status')}")

        eff_shield = shield or stored_shield or "repair3"
        res = recover(rows, circuit, word=word, signal=signal, fault=fault, shield=eff_shield, decode_mode=decode_mode)
        with writer_guard(self.lock_path):
            with self.ticker._conn() as conn:
                if row:
                    with conn:
                        conn.execute(
                            "UPDATE organ_checkpoints SET last_tick=?, encoded_state=?, updated_at=? WHERE capability=?",
                            (len(word), str(res["final"]), time.time(), capability),
                        )
            self.ticker.append_event(
                kind="organ_recover",
                subject=capability,
                detail=canonical_json({
                    "shield": eff_shield,
                    "fault": fault,
                    "decode_mode": decode_mode,
                    "settled": res["settled"],
                    "incorrect": res["incorrect"],
                    "final": res["final"],
                }),
            )
        return {
            "capability": capability,
            "shield": eff_shield,
            **res,
        }

    def autonomic_pulse(
        self,
        *,
        cycles: int = 1,
        interval_ms: int = 0,
        adapter_path: Path | None = None,
        expected_digest: str | None = None,
    ) -> dict[str, Any]:
        """Run bounded background maintenance, immunity, NEST note sensing, and goal planning cycles."""
        self._ensure_installed()
        self.verify_nest_binding()
        reports: list[dict[str, Any]] = []
        n_cycles = max(1, min(100, int(cycles)))

        for idx in range(n_cycles):
            now = time.time()
            # 1. Immunity: Ticker chain integrity + NEST binding check + Certificate replay audit
            integrity = self.ticker.verify_integrity()
            nest_st = self.verify_nest_binding()
            immunity_audit_ok = True
            cert_path = self.mantle_dir / "immunity_certificate.json"
            if cert_path.exists():
                try:
                    self.immunity_verify(cert_path)
                except MantleError:
                    immunity_audit_ok = False
                    self.record_pressure(
                        pid="pain-immunity-audit",
                        kind="pain",
                        source="immunity_certificate.json",
                        severity=9,
                        relief_condition="immunity_verify_passed",
                        event_id=f"imm-fail-{idx}-{int(now)}",
                    )

            # 2. Maintenance: drain sensory queue & expire overdue projection leases
            sensory = self.ingest_sensory_queue()
            expired_count = 0
            with self.ticker._conn() as conn:
                with conn:
                    cur = conn.execute(
                        "UPDATE projections SET grant_active=0, status='expired' WHERE grant_active=1 AND expires_at<?",
                        (now,),
                    )
                    expired_count = int(cur.rowcount or 0)

            # 3. Sensing: detect human NEST drop-notes -> startle reflex -> MIND dialogue when online
            note_res = self.sense_nest_notes(adapter_path=adapter_path, expected_digest=expected_digest)

            # 4. Planning/Goals: check open pressures/curiosity via Anchor B
            mind_online = self.mind_status()["mind_online"]
            mind_ready = bool(mind_online and adapter_path is not None and expected_digest is not None)
            plan_route = anchor_route("allow", "create", True, mind_ready)
            goal_proposal = None
            with self.ticker._conn() as conn:
                cur_rows = conn.execute(
                    "SELECT * FROM pressures WHERE kind='curiosity' AND status='open' AND pressure>=4 ORDER BY pressure DESC LIMIT 1"
                ).fetchone()
            if cur_rows and plan_route == "MIND_CALL" and adapter_path is not None and expected_digest is not None:
                goal_cog = self.invoke_broker(
                    role="MIND",
                    adapter_path=adapter_path,
                    expected_digest=expected_digest,
                    task=f"Reflect on open curiosity pressure: {cur_rows['source']}",
                    purpose="Autonomous background goal planning check",
                    evidence={"pressure": int(cur_rows["pressure"]), "relief_condition": cur_rows["relief_condition"]},
                )
                goal_proposal = goal_cog["reply"]["proposal"]

            ctx = self._refresh_context_projection()
            reports.append({
                "cycle": idx + 1,
                "immunity_ok": bool(integrity["verified"] and nest_st.get("path_match", True) and immunity_audit_ok),
                "immunity_audit_ok": immunity_audit_ok,
                "maintenance": {"ingested_sensory": sensory, "expired_leases": expired_count},
                "nest_notes": note_res,
                "planning": {"mind_route": plan_route, "goal_proposal": goal_proposal},
                "head_seq": ctx["head_seq"],
                "mind_online": mind_online,
            })
            if idx + 1 < n_cycles and interval_ms > 0:
                time.sleep(interval_ms / 1000.0)

        return {
            "cycles_run": n_cycles,
            "mind_status": self.mind_status(),
            "nest_binding": self.nest_status(),
            "cycles": reports,
        }

    # ------------------------------------------------------------------
    # Maintenance, Rebirth, NetAI Wake/Anomaly, Economy & Element Synthesis
    # ------------------------------------------------------------------

    def reader_upgrade(self, new_version: str, *, fail_postcheck: bool = False, check_term: str = "mantle") -> dict[str, Any]:
        """Trial a new VCW reader on pinned history; roll back cleanly if postcheck fails (T25)."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            prev_reader = self.ticker.get_meta("reader_version", "v1-indexed")
            pinned_cut, _ = self.ticker.head()
            # Trial side-by-side at pinned cut without disturbing live reads
            _ = self.ticker.project_view(
                question=check_term, cut=pinned_cut, budget=4096, reader_override=new_version
            )
            # Switch active reader
            self.ticker.set_meta("reader_version", new_version)
            self.ticker.append_event(kind="reader_change", subject=new_version, detail=f"Upgraded from {prev_reader}")
            if fail_postcheck:
                self.ticker.set_meta("reader_version", prev_reader)
                self.ticker.append_event(kind="reader_rollback", subject=prev_reader, detail=f"Postcheck failed on {new_version}")
                return {"upgraded": False, "rolled_back_to": prev_reader, "reader": self.ticker.get_meta("reader_version")}
            return {"upgraded": True, "reader": new_version, "previous": prev_reader}

    def reader_rollback(self, target_version: str = "v1-indexed") -> dict[str, Any]:
        """Restore prior reader version while preserving all newer events, identity, and grants."""
        with writer_guard(self.lock_path):
            self._ensure_installed()
            cur = self.ticker.get_meta("reader_version", "v1-indexed")
            self.ticker.set_meta("reader_version", target_version)
            self.ticker.append_event(kind="reader_rollback", subject=target_version, detail=f"Rolled back from {cur}")
            return {"rolled_back_to": target_version, "previous": cur}

    def rebirth(
        self,
        *,
        successor_nest: Path,
        owner: str,
        persona: str,
        local_custody: bool = True,
        passphrase: str | None = None,
    ) -> dict[str, Any]:
        """Create an explicitly linked independent successor organism (T36) without touching parent."""
        parent_ident = self._identity_row()
        if not parent_ident:
            raise MantleError("Parent must be activated before creating a successor rebirth")
        child = Heart(successor_nest)
        child.install()
        res = child.activate(
            owner=owner,
            persona=persona,
            passphrase=passphrase,
            local_custody=local_custody,
            lineage_parent=parent_ident["birth_id"],
            force_unqualified=True,
        )
        self.ticker.append_event(
            kind="lineage",
            subject=res["birth_id"],
            detail=f"Rebirth successor owner={owner} at {successor_nest}",
        )
        return {
            "parent_birth_id": parent_ident["birth_id"],
            "successor_birth_id": res["birth_id"],
            "successor_handle_id": res["handle_id"],
            "successor_nest": str(successor_nest),
        }

    def net_wake(self, *, adapter_path: Path | None = None, adapter_digest: str | None = None) -> dict[str, Any]:
        """Wake NetAI with its own PRIMER first and once, treating net_inbox as quoted data (T31)."""
        ident = self._identity_row()
        if not ident:
            raise MantleError("NetAI must be activated before personal net_wake")
        with self.ticker._conn() as conn:
            inbox_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT source_organism, call_seq, role, packet_json, status FROM net_inbox ORDER BY source_organism, call_seq"
                ).fetchall()
            ]
        # Detect gaps per source stream
        gaps: list[dict[str, Any]] = []
        by_src: dict[str, list[int]] = {}
        for row in inbox_rows:
            by_src.setdefault(row["source_organism"], []).append(int(row["call_seq"]))
        for src, seqs in by_src.items():
            for expected_s in range(1, max(seqs) + 1):
                if expected_s not in seqs:
                    gaps.append({"source": src, "missing_seq": expected_s})

        packet, qid, cut = self.prepare_cognitive_packet(
            role="MIND",
            task="Interpret voluntary source observations and preserve gaps/uncertainty",
            purpose="Autonomous NetAI observation beat",
            evidence={"observations": inbox_rows, "gaps": gaps},
        )
        proposal = None
        if adapter_path is not None and adapter_digest is not None:
            proposal = self.invoke_broker(
                role="MIND",
                adapter_path=adapter_path,
                expected_digest=adapter_digest,
                task="Interpret voluntary source observations and preserve gaps/uncertainty",
                purpose="Autonomous NetAI observation beat",
                evidence={"observations": inbox_rows, "gaps": gaps},
            )
        return {
            "primer_first": packet[0][0] == "PRIMER",
            "observed_count": len(inbox_rows),
            "gaps": gaps,
            "packet": packet,
            "proposal": proposal,
        }

    def net_anomaly(
        self,
        *,
        baseline_packet: dict[str, Any],
        candidate_packet: dict[str, Any],
        cache_changed: bool = False,
        template_changed: bool = False,
    ) -> dict[str, Any]:
        """Compare equivalent logical inputs and raise at most one bounded Pain inquiry on real anomaly (T24)."""
        same_logical = canonical_json(baseline_packet) == canonical_json(candidate_packet)
        if same_logical and (cache_changed or template_changed):
            return {"anomaly": False, "classification": "benign_transport_or_template_change", "pain_raised": False}
        if not same_logical and template_changed:
            return {"anomaly": False, "classification": "revised_template", "pain_raised": False}
        if not same_logical:
            p = self.record_pressure(
                pid="pain-net-anomaly",
                kind="pain",
                source="net_anomaly",
                severity=8,
                relief_condition="operator_reviewed_logical_diff",
                event_id=f"anom-{sha256(canonical_bytes(candidate_packet)).hexdigest()[:12]}",
            )
            return {
                "anomaly": True,
                "classification": "logical_input_discrepancy",
                "pain_raised": True,
                "early_wake": p["early_wake"],
                "dedup": p["dedup"],
            }
        return {"anomaly": False, "classification": "identical", "pain_raised": False}

    @staticmethod
    def economy_check(
        *,
        original_per_use: int,
        best_per_use: int,
        setup: int,
        proposed_per_use: int,
        uses: int,
        refresh: int = 0,
        cleanup: int = 0,
        mandatory_passed: bool = True,
    ) -> dict[str, Any]:
        """Compare setup + uses*per_use + refresh + cleanup against original and best verified (T18, T37)."""
        orig_total = original_per_use * uses
        best_total = best_per_use * uses
        prop_total = setup + (proposed_per_use * uses) + refresh + cleanup
        wins = mandatory_passed and (prop_total < min(orig_total, best_total))
        return {
            "verdict": "verified" if wins else "unchanged",
            "original_total": orig_total,
            "best_total": best_total,
            "proposed_total": prop_total,
            "mandatory_passed": mandatory_passed,
        }

    def coordination_plan(self, spec: dict) -> dict:
        """Read an installed host's policy, energy and admitted policy tensors. Never dispatch."""
        known = {"sites", "indices", "uses", "routes", "purpose", "wire_budget", "token_budget", "geometric_budget", "role"}
        if not isinstance(spec, dict) or set(spec) - known or not {"sites", "indices", "routes"} <= spec.keys():
            raise MantleError("Expected sites, indices and routes with no unknown fields")
        role = spec.get("role", "BODY")
        if role not in ("BODY", "MIND") or not isinstance(spec["indices"], list):
            raise MantleError("Expected BODY or MIND and an array of indices")
        if not self.ticker.db_path.is_file():
            raise MantleError("Install Heart before planning coordination")
        profiles, sources = {}, {}
        with self.ticker._conn() as conn:
            for item in spec["indices"]:
                cap = item.get("capability") if isinstance(item, dict) else None
                if not isinstance(cap, str):
                    raise MantleError("Each index needs a capability")
                if cap in profiles:
                    continue
                row = conn.execute("SELECT anchor_json, micro_path FROM organs "
                                   "WHERE capability=? AND status='admitted'", (cap,)).fetchone()
                if row:
                    meta = json.loads(row["anchor_json"])
                    path = Path(row["micro_path"])
                    if not meta.get("transition_tensor") or not path.is_file():
                        raise MantleError(f"Recompile {cap} to obtain a bound Anchor profile")
                    code = path.read_bytes()
                    if sha256(code).hexdigest() != meta.get("tensor_code_sha256"):
                        raise MantleError(f"Organ changed since admission: {cap}")
                    declared = [ast.literal_eval(node.value) for node in ast.parse(code).body
                                if isinstance(node, ast.Assign) and len(node.targets) == 1
                                and isinstance(node.targets[0], ast.Name)
                                and node.targets[0].id == "ANCHOR_SOURCE"]
                    if (len(declared) != 1 or canonical_json(anchor_tensor(parse_anchor(declared[0]))) !=
                            canonical_json(meta["transition_tensor"])):
                        raise MantleError(f"Stale transition tensor for {cap}")
                    profiles[cap] = meta["transition_tensor"]
                    sources[cap] = "admitted"
                elif cap in EMBEDDED_ANCHORS:
                    profiles[cap] = anchor_tensor(parse_anchor(EMBEDDED_ANCHORS[cap]))
                    sources[cap] = "fixture"
                else:
                    raise MantleError(f"No known Anchor for {cap}")
        geometry = tensor_plan(spec["sites"], spec["indices"], profiles, spec.get("uses", 1))
        net = (self.ticker.get_meta("net_revoked", "0") == "0"
               and self.ticker.get_meta("net_allow_" + role.lower(), "0") == "1")
        result = rank_coordination(geometry, spec["routes"], available=self.energy_status()["ordinary_available"],
                                   activated=bool(self._identity_row()), net_allowed=net,
                                   purpose=spec.get("purpose", "snapshot"),
                                   geometric_budget=spec.get("geometric_budget"),
                                   wire_budget=spec.get("wire_budget"), token_budget=spec.get("token_budget"))
        return dict(result, sources=sources, profiles=profiles, role=role,
                    spec_sha256=_tensor_digest(spec), planning_only=True)

    def anchor_certify(
        self,
        anchor_path: Path | str,
        *,
        reference_path: Path | str | None = None,
        out_path: Path | str | None = None,
    ) -> dict[str, Any]:
        """Distill an Anchor to its minimal quotient and certify equivalence against an isolated reference."""
        candidate = load_anchor(anchor_path)
        ref = load_anchor(reference_path) if reference_path is not None else None
        report = compress_and_certify_anchor(candidate, ref)
        report.pop("minimized_anchor", None)
        if out_path is not None:
            if report["verdict"] != "certified":
                raise MantleError(f"Certification rejected for {candidate.name}; refusing to write {out_path}")
            Path(out_path).write_text(report["minimized_source"], encoding="utf-8", newline="\n")
        return report

    def spectral_audit(
        self,
        capability: str,
        *,
        outputs: str | None = None,
        horizon: int = 32,
        confidence_sigma: float = 3.0,
    ) -> dict[str, Any]:
        """Compute finite-horizon spectral envelope or check an observed binary stream for anomalies."""
        rule = None
        source = "fixture"
        if self.ticker.db_path.is_file():
            with self.ticker._conn() as conn:
                row = conn.execute(
                    "SELECT anchor_json, micro_path FROM organs WHERE capability=? AND status='admitted'",
                    (capability,),
                ).fetchone()
            if row:
                meta = json.loads(row["anchor_json"])
                if meta.get("anchor_source"):
                    rule = parse_anchor(meta["anchor_source"])
                    source = "admitted"
        if rule is None:
            if capability in EMBEDDED_ANCHORS:
                rule = parse_anchor(EMBEDDED_ANCHORS[capability])
            else:
                raise MantleError(f"No known Anchor for {capability}")
        try:
            rows = rule.binary()
        except ValueError as exc:
            raise MantleError(f"Spectral audit requires a binary Mealy Anchor: {exc}") from exc
        if outputs is not None:
            res = check_spectral_anomaly(rows, outputs, confidence_sigma=confidence_sigma)
        else:
            res = spectral_envelope(rows, horizon=horizon, confidence_sigma=confidence_sigma)
        return dict(res, capability=capability, source=source)

    def validate_trace(
        self,
        capability: str,
        trace: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Continuously validate an observed (inputs, output) execution trace against an admitted or embedded Anchor (arXiv:2612.24719)."""
        if not isinstance(trace, list) or not trace:
            raise MantleError("Expected a nonempty list of trace steps")
        rule = None
        source = "fixture"
        if self.ticker.db_path.is_file():
            with self.ticker._conn() as conn:
                row = conn.execute(
                    "SELECT anchor_json FROM organs WHERE capability=? AND status='admitted'",
                    (capability,),
                ).fetchone()
            if row:
                meta = json.loads(row["anchor_json"])
                if meta.get("anchor_source"):
                    rule = parse_anchor(meta["anchor_source"])
                    source = "admitted"
        if rule is None:
            if capability in EMBEDDED_ANCHORS:
                rule = parse_anchor(EMBEDDED_ANCHORS[capability])
            else:
                raise MantleError(f"No known Anchor for {capability}")
        state = rule.states[0]
        for tick, step in enumerate(trace, 1):
            if not isinstance(step, dict) or "inputs" not in step or "output" not in step:
                raise MantleError(f"Malformed trace step at tick {tick}")
            raw_in = step["inputs"]
            vals = [str(v) for v in raw_in] if isinstance(raw_in, (list, tuple)) else [str(raw_in)]
            expected_out, next_state = rule.evaluate(*vals, state=state)
            observed_out = str(step["output"])
            if observed_out != expected_out:
                return {
                    "profile": "mantle-trace-validate-v1",
                    "capability": capability,
                    "source": source,
                    "verdict": "drift_detected",
                    "steps_checked": tick,
                    "total_steps": len(trace),
                    "first_mismatch": {
                        "tick": tick,
                        "state": state,
                        "inputs": vals,
                        "expected_output": expected_out,
                        "observed_output": observed_out,
                    },
                    "authority": "NONE",
                }
            state = next_state
        return {
            "profile": "mantle-trace-validate-v1",
            "capability": capability,
            "source": source,
            "verdict": "valid",
            "steps_checked": len(trace),
            "total_steps": len(trace),
            "final_state": state,
            "first_mismatch": None,
            "authority": "NONE",
        }

    def derive_element(
        self,
        *,
        claim_id: str,
        scope: str,
        rivals: dict[str, Callable[[Any, Any], Any]],
        observations: list[tuple[Any, Any, Any]],
        disprove_pair: tuple[Any, Any],
        disprove_actual: Any,
        domain: list[tuple[Any, Any]],
        host_fn: Callable[[Any, Any], Any],
    ) -> dict[str, Any]:
        """Disprove rival hypotheses on fresh evidence and admit bounded finite-domain Element (T15)."""
        self._ensure_installed()
        # Filter rivals matching historical observations
        fitting = [k for k, fn in rivals.items() if all(fn(a, b) == out for a, b, out in observations)]
        # Fresh prediction separates rivals
        survivors = [k for k in fitting if rivals[k](*disprove_pair) == disprove_actual]
        if len(survivors) != 1:
            raise MantleError(f"Rival elimination failed to isolate single hypothesis: {survivors}")
        winner = survivors[0]
        fn = rivals[winner]
        table: dict[tuple[Any, Any], Any] = {}
        for pt in domain:
            actual = host_fn(*pt)
            if actual != fn(*pt):
                raise MantleError(f"Counterexample at {pt}: host={actual} != {winner}={fn(*pt)}")
            table[pt] = actual
        with self.ticker._conn() as conn:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO claims(
                        claim_id, kind, scope, assumptions, relationship, evidence_ids,
                        counterexample, revision, verification_result, dependencies, status
                    ) VALUES (?, 'Element', ?, 'finite_checked_domain_only', ?, '[]', 'outside_declared_domain', 'dev', 'verified', '[]', 'admitted')
                    """,
                    (claim_id, scope, f"{winner} on {len(domain)} points"),
                )
        return {"claim_id": claim_id, "winner": winner, "verified_points": len(table), "table": table}

    def promote_or_restore(
        self,
        *,
        candidate_id: str,
        independent_approval: bool,
        activation_ok: bool,
        grant_active: bool,
    ) -> dict[str, Any]:
        """Admit candidate only under independent authorization and preserve rollback + later memory (T14)."""
        self._ensure_installed()
        if not independent_approval:
            self.ticker.append_event(kind="candidate_rejected", subject=candidate_id, detail="Self-approval refused")
            return {"admitted": False, "reason": "independent_approval_required", "parent_intact": True}
        if not grant_active:
            self.ticker.append_event(kind="action_held", subject=candidate_id, detail="Revoked grant stays held")
            return {"admitted": False, "action_held": True, "reason": "grant_revoked", "parent_intact": True}
        if not activation_ok:
            self.ticker.append_event(kind="rollback", subject=candidate_id, detail="Activation failed; restored parent")
            return {"admitted": False, "rolled_back": True, "parent_intact": True}
        self.ticker.append_event(kind="promotion", subject=candidate_id, detail="Admitted under independent grant")
        return {"admitted": True, "candidate_id": candidate_id}

    def crystallize_reflex(
        self,
        *,
        capability: str,
        input_domains: dict[str, list[Any]],
        rivals: dict[str, Any],
        observations: list[tuple[list[Any] | tuple[Any, ...], Any]],
        disprove_input: list[Any] | tuple[Any, ...],
        disprove_actual: Any,
        host_observations: dict[str, Any] | dict[tuple[Any, ...], Any] | Callable[..., Any],
        falsifier: str,
        falsifier_args: list[str] | None = None,
        expect_substr: str | None = None,
        mind_per_use: int = 120,
        setup_tokens: int = 160,
        expected_uses: int = 5,
        isolated_home: Path | None = None,
    ) -> dict[str, Any]:
        """Turn verified experiential observation into a zero-token Anchor 2.0 BioSoftware Organ reflex.

        1. Disprove rival hypotheses via initial observations + distinguishing experiment (L5).
        2. Challenge full declared finite domain against independent host measurements -> record Element claim.
        3. Gate Organ crystallization by lifetime token economy (setup + 0*uses < mind_per_use*uses) (L3).
        4. Emit total Anchor Code 2.0 contract with distinguishing experiment as `always` invariant (L1).
        5. AST-audit, self-test, run optional live host falsifier probe, and admit Organ into BODY (L4/L6).
        """
        self._ensure_installed()
        if not input_domains:
            raise MantleError("crystallize_reflex requires non-empty input_domains")
        str_domains: dict[str, list[str]] = {
            str(k): [str(v) for v in vals] for k, vals in input_domains.items()
        }
        if any(not vals for vals in str_domains.values()):
            raise MantleError("Each input domain in crystallize_reflex must be non-empty")

        rival_fns = {str(name): _resolve_rival_callable(str(name), spec) for name, spec in rivals.items()}
        norm_obs = [([str(x) for x in inp], str(out)) for inp, out in observations]
        fitting = [
            name
            for name, fn in rival_fns.items()
            if all(fn(*inp) == out for inp, out in norm_obs)
        ]
        if not fitting:
            raise MantleError("No candidate hypothesis matched initial observations")

        disprove_pt = tuple(str(x) for x in disprove_input)
        disprove_str = str(disprove_actual)
        survivors = [name for name in fitting if rival_fns[name](*disprove_pt) == disprove_str]
        eliminated = [name for name in fitting if name not in survivors]
        if len(survivors) != 1:
            raise MantleError(f"Distinguishing experiment failed to isolate a single hypothesis: {survivors}")

        winner = survivors[0]
        win_fn = rival_fns[winner]

        def _lookup_host(pt: tuple[str, ...]) -> str:
            if callable(host_observations):
                return str(host_observations(*pt))
            if pt in host_observations:
                return str(host_observations[pt])  # type: ignore[index]
            comma_key = ",".join(pt)
            if comma_key in host_observations:
                return str(host_observations[comma_key])  # type: ignore[index]
            raise MantleError(f"Missing host measurement at point {pt}")

        verified_table: dict[tuple[str, ...], str] = {}
        for pt in product(*str_domains.values()):
            actual = _lookup_host(pt)
            pred = win_fn(*pt)
            if actual != pred:
                raise MantleError(f"Counterexample at {pt}: host={actual!r} != {winner}={pred!r}")
            verified_table[pt] = actual

        safe_cap = re.sub(r"[^a-zA-Z0-9_]", "_", capability)
        claim_id = f"elem-{safe_cap}"
        scope_desc = ",".join(f"{k} in [{','.join(v)}]" for k, v in str_domains.items())
        with self.ticker._conn() as conn:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO claims(
                        claim_id, kind, scope, assumptions, relationship, evidence_ids,
                        counterexample, revision, verification_result, dependencies, status
                    ) VALUES (?, 'Element', ?, 'finite_checked_domain_only', ?, '[]', 'outside_declared_domain', 'dev', 'verified', '[]', 'admitted')
                    """,
                    (claim_id, scope_desc, f"{winner} on {len(verified_table)} points"),
                )

        econ = self.economy_check(
            original_per_use=int(mind_per_use),
            best_per_use=int(mind_per_use),
            setup=int(setup_tokens),
            proposed_per_use=0,
            uses=int(expected_uses),
        )
        if econ["verdict"] != "verified":
            return {
                "admitted": False,
                "reason": "economy_unchanged",
                "claim_id": claim_id,
                "winner": winner,
                "eliminated_rivals": eliminated,
                "verified_points": len(verified_table),
                "economy": econ,
            }

        anchor_src = emit_anchor_from_table(
            capability,
            str_domains,
            verified_table,
            invariants=[(disprove_pt, disprove_str)],
        )
        anchors_dir = self.mantle_dir / "anchors"
        anchors_dir.mkdir(parents=True, exist_ok=True)
        anchor_file = anchors_dir / f"{safe_cap}.anchor"
        safe_write_private(anchor_file, anchor_src.encode("utf-8"))

        adm = self.anchor_admit(
            capability,
            anchor_file,
            falsifier=falsifier,
            falsifier_args=falsifier_args,
            expect_substr=expect_substr,
            isolated_home=isolated_home,
        )
        reflex_probe = self.organ_eval(capability, list(disprove_pt))
        if reflex_probe["output"] != disprove_str:
            raise MantleError(f"Crystallized Organ parity mismatch: {reflex_probe['output']} != {disprove_str}")
        return {
            "admitted": True,
            "capability": capability,
            "claim_id": claim_id,
            "winner": winner,
            "initial_fitting_rivals": fitting,
            "eliminated_rivals": eliminated,
            "verified_points": len(verified_table),
            "economy": econ,
            "anchor_file": str(anchor_file),
            "anchor_name": adm["anchor_name"],
            "falsifier_verified": adm["falsifier_verified"],
            "organ_id": adm["organ"]["organ_id"],
            "organ_path": adm["organ"]["organ_path"],
            "reflex_probe": reflex_probe,
        }

    def continuity_status(self) -> dict[str, Any]:
        """Return unified Layer 0 mathematical checkpoint state + Layer 2 cognitive outage & duty continuity."""
        self._ensure_installed()
        mind = self.mind_status()
        ident = self._identity_row()
        energy = self.energy_status()
        integ = self.ticker.verify_integrity()
        open_duties = self.ticker.open_duties()
        with self.ticker._conn() as conn:
            held_notes = [
                {
                    "file": str(r["rel_path"]),
                    "pending_duty_seq": int(r["pending_duty_seq"]),
                    "last_beat_seq": int(r["last_beat_seq"]),
                }
                for r in conn.execute(
                    "SELECT rel_path, pending_duty_seq, last_beat_seq FROM nest_notes WHERE pending_duty_seq > 0 ORDER BY rel_path"
                ).fetchall()
            ]
            checkpoints = [
                {
                    "capability": str(r["capability"]),
                    "shield": str(r["shield"]),
                    "checkpoint_bits": int(r["checkpoint_bits"]),
                    "encoded_state": str(r["encoded_state"]),
                    "last_tick": int(r["last_tick"]),
                }
                for r in conn.execute(
                    "SELECT capability, shield, checkpoint_bits, encoded_state, last_tick FROM organ_checkpoints ORDER BY capability"
                ).fetchall()
            ]
        head_seq, _ = self.ticker.head()
        return {
            "mind_online": bool(mind["mind_online"]),
            "supply_pin": "H=1" if mind["mind_online"] else "H=0",
            "body_independent": True,
            "identity_intact": ident is not None,
            "birth_id": ident["birth_id"] if ident else None,
            "primer_sha256": sha256(ident["primer"].encode("utf-8")).hexdigest() if ident else None,
            "ticker_chain_verified": bool(integ["verified"]),
            "head_seq": int(head_seq),
            "open_duties_count": len(open_duties),
            "held_note_duties": held_notes,
            "organ_checkpoints": checkpoints,
            "energy_floor_intact": int(energy["uncommitted"]) >= int(energy["recovery_floor"]),
            "energy": energy,
        }

    def verify_provider_continuity(
        self,
        *,
        adapter_a: Path,
        digest_a: str,
        adapter_b: Path,
        digest_b: str,
        task: str = "Verify cross-provider identity and duty continuity",
    ) -> dict[str, Any]:
        """Prove PRIMER identity, pinned open duties, authority==NONE, and energy conservation across a cold provider switch."""
        self._ensure_installed()
        ident = self._identity_row()
        if ident is None:
            raise MantleError("Personal activation (PRIMER) required for cross-provider continuity verification")
        primer_sha = sha256(ident["primer"].encode("utf-8")).hexdigest()
        energy_before = self.energy_status()

        probe_subj = f"provider_continuity:{uuid.uuid4().hex[:8]}"
        duty_ev = self.ticker.append_event(
            kind="duty",
            subject=probe_subj,
            detail="Pinned cross-provider continuity obligation",
        )
        duty_seq = int(duty_ev["seq"])
        try:
            pkt_a, _, _ = self.prepare_cognitive_packet(role="MIND", task=task, purpose="Provider A check")
            view_a = self.ticker.project_view(question=task, primer=ident["primer"], budget=2048)
            res_a = self.invoke_broker(
                role="MIND",
                adapter_path=adapter_a,
                expected_digest=digest_a,
                task=task,
                purpose="Provider A cognitive session",
                evidence={"vcw_status": view_a["status"], "open_duties_count": len(self.ticker.open_duties())},
            )

            pkt_b, _, _ = self.prepare_cognitive_packet(role="MIND", task=task, purpose="Provider B replacement check")
            view_b = self.ticker.project_view(question=task, primer=ident["primer"], budget=2048)
            duties_at_b = [int(d["seq"]) for d in self.ticker.open_duties()]
            res_b = self.invoke_broker(
                role="MIND",
                adapter_path=adapter_b,
                expected_digest=digest_b,
                task=task,
                purpose="Provider B cold replacement session",
                evidence={"vcw_status": view_b["status"], "open_duties_count": len(duties_at_b)},
            )
        finally:
            self.ticker.append_event(
                kind="closed",
                subject=probe_subj,
                detail="Verified cross-provider duty survival",
                supersedes=duty_seq,
            )

        energy_after = self.energy_status()
        used_a = int(res_a["reply"]["input"]) + int(res_a["reply"]["output"])
        used_b = int(res_b["reply"]["input"]) + int(res_b["reply"]["output"])
        settled_delta = int(energy_after["settled"]) - int(energy_before["settled"])
        primer_a_sha = sha256(str(pkt_a[0][1]).encode("utf-8")).hexdigest()
        primer_b_sha = sha256(str(pkt_b[0][1]).encode("utf-8")).hexdigest()
        duty_survived = duty_seq in duties_at_b
        conserved = settled_delta == (used_a + used_b)
        primer_intact = (pkt_a[0][0] == "PRIMER" == pkt_b[0][0]) and (primer_a_sha == primer_b_sha == primer_sha)
        authority_bounded = (res_a["authority"] == "NONE" == res_b["authority"])
        if not (primer_intact and duty_survived and conserved and authority_bounded):
            raise MantleError("Cross-provider continuity invariant failed")
        return {
            "verified": True,
            "birth_id": ident["birth_id"],
            "primer_sha256": primer_sha,
            "primer_identical_across_providers": primer_intact,
            "duty_survived_provider_switch": duty_survived,
            "providers": [adapter_a.name, adapter_b.name],
            "provider_a_proposal": res_a["reply"]["proposal"],
            "provider_b_proposal": res_b["reply"]["proposal"],
            "tokens_settled": {"provider_a": used_a, "provider_b": used_b, "total_delta": settled_delta},
            "energy_conserved": conserved,
            "authority": "NONE",
        }


def _resolve_rival_callable(name: str, spec: Any) -> Callable[..., str]:
    """Resolve a rival hypothesis from a Python callable, explicit finite table dict, or safe built-in primitive."""
    if callable(spec):
        return lambda *pt: str(spec(*pt))
    if isinstance(spec, dict):
        str_map = {str(k): str(v) for k, v in spec.items()}
        return lambda *pt: str_map[",".join(str(x) for x in pt)]
    key = str(spec if spec not in ("builtin", True, None) else name).strip().lower()
    safe_library: dict[str, Callable[..., str]] = {
        "add": lambda a, b: str(int(a) + int(b)),
        "mul": lambda a, b: str(int(a) * int(b)),
        "sub_clamp": lambda a, b: str(max(0, int(a) - int(b))),
        "max": lambda a, b: str(max(int(a), int(b))),
        "min": lambda a, b: str(min(int(a), int(b))),
        "const0": lambda *_: "0",
        "const1": lambda *_: "1",
        "const4": lambda *_: "4",
        "eq": lambda a, b: "yes" if str(a) == str(b) else "no",
        "le": lambda a, b: "FIT" if int(a) <= int(b) else "OVERFLOW",
        "fit_5": lambda a, b="5": "FIT" if int(a) <= int(b) else "OVERFLOW",
    }
    if key not in safe_library:
        raise MantleError(f"Unknown rival hypothesis primitive {key!r}; supply an explicit finite table or built-in key")
    return safe_library[key]


def emit_anchor_from_table(
    anchor_name: str,
    input_domains: dict[str, list[str]],
    table: dict[tuple[str, ...], str],
    *,
    invariants: list[tuple[tuple[str, ...], str]] | None = None,
) -> str:
    """Emit a verified total deterministic Anchor Code 2.0 contract from a verified finite-domain table."""
    pascal = re.sub(
        r"[^A-Za-z0-9]",
        "",
        "".join(part.capitalize() for part in re.split(r"[^A-Za-z0-9]+", anchor_name)),
    ) or "LearnedReflex"
    if not pascal[0].isalpha():
        pascal = f"Reflex{pascal}"
    lines = [f"anchor {pascal} 2.0"]
    for inp_name, vals in input_domains.items():
        clean_inp = re.sub(r"[^A-Za-z0-9_]", "_", str(inp_name))
        lines.append(f"input {clean_inp} " + " ".join(str(v) for v in vals))
    lines.append("states idle")
    ordered_outputs: list[str] = []
    for pt in product(*input_domains.values()):
        if pt not in table:
            raise MantleError(f"Incomplete table for Anchor emission: missing point {pt}")
        out_val = str(table[pt])
        if out_val not in ordered_outputs:
            ordered_outputs.append(out_val)
    lines.append("outputs " + " ".join(ordered_outputs))
    for pt in product(*input_domains.values()):
        cond = " ".join(str(x) for x in pt)
        lines.append(f"on idle {cond} -> {table[pt]} idle")
    for inv_pt, inv_out in (invariants or []):
        cond = " ".join(str(x) for x in inv_pt)
        lines.append(f"always idle {cond} -> {inv_out} idle")
    src = "\n".join(lines) + "\n"
    parse_anchor(src)
    return src


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def _parse_bool_flag(val: str) -> bool:
    if val in ("1", "true", "True", "yes"):
        return True
    if val in ("0", "false", "False", "no"):
        return False
    raise argparse.ArgumentTypeError(f"Expected 0/1 or true/false, got {val!r}")


def build_cli() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="Heart.py", description="MantleOS Portable Heart Runtime")
    p.add_argument("--nest", default=None, help="Target application root (defaults to Heart.py directory)")
    p.add_argument("--agent", action="store_true", help="Run one bounded BODY/MIND exchange via stdin/stdout")
    p.add_argument("--role", choices=("BODY", "MIND"), default="MIND", help="Cognitive role for --agent or propose")
    p.add_argument("--adapter", default=None, help="Absolute path to approved broker adapter")
    p.add_argument("--approve", default=None, help="Expected SHA-256 hex digest for adapter or Engram admission")

    sub = p.add_subparsers(dest="command")

    sub.add_parser("install", help="Initialize .mantle/, verify Brain/Anchors, and map NEST")
    sub.add_parser("brief", help="Show current phase, counts, pending work, and gaps")

    p_auto = sub.add_parser("autonomize", help="Independently convert the host NEST into a complete AppAI")
    p_auto.add_argument("--owner", default=None)
    p_auto.add_argument("--persona", default=None)
    p_auto.add_argument("--purpose", default=None)
    p_auto.add_argument("--sandbox-home", default=None)

    p_app = sub.add_parser("app", help="Managed launch of host application entrypoint")
    p_app.add_argument("--sandbox-home", default=None)
    p_app.add_argument("app_args", nargs=argparse.REMAINDER)

    sub.add_parser("tool", help="Read one TOOLS.json query from stdin and reply on stdout")
    sub.add_parser("discover", help="Run static AST/manifest host discovery")

    p_root = sub.add_parser("inspect-root", help="Probe host CLI --help in isolated sandbox home")
    p_root.add_argument("--sandbox-home", default=None)

    p_conn = sub.add_parser("connect", help="Attach reversible nerves to host")
    p_conn.add_argument("--plugin-home", default=None)

    sub.add_parser("detach", help="Remove attached nerves and restore host state")
    sub.add_parser("challenge", help="Run 4-way host challenge (baseline/attached/fault/detach)")
    sub.add_parser("qualify", help="Check qualification gate for personal activation")

    p_beat = sub.add_parser("beat", help="Run one Heartbeat")
    p_beat.add_argument("--cause", default="natural")

    p_act = sub.add_parser("activate", help="Commit immutable Persona, PRIMER, and Body Key")
    p_act.add_argument("--owner", required=True)
    p_act.add_argument("--persona", required=True)
    p_act.add_argument("--passphrase-env", default=None)
    p_act.add_argument("--local-custody", action="store_true")

    p_face = sub.add_parser("face", help="Explain, demonstrate, or perform a Face procedure")
    p_face.add_argument("mode", choices=("explain", "demonstrate", "perform"))
    p_face.add_argument("--task", default="help_surface")

    p_prop = sub.add_parser("propose", help="Run one bounded BODY/MIND proposal via approved adapter")
    p_prop.add_argument("--task", default="Propose one bounded check of an essential workflow")
    p_prop.add_argument("--purpose", default="Developmental or personal proposal")
    p_prop.add_argument("--cap", type=int, default=HARD_TOKEN_CAP)

    p_rec = sub.add_parser("record", help="Record note/duty/correction/closed JSON")
    p_rec.add_argument("json_file")

    p_rcl = sub.add_parser("recall", help="Recall term with supersessions")
    p_rcl.add_argument("term")
    p_rcl.add_argument("cut", nargs="?", type=int, default=0)
    p_rcl.add_argument("after", nargs="?", type=int, default=0)

    sub.add_parser("review", help="Review pending work, energy, and open effects")

    p_hist = sub.add_parser("history", help="Inspect Ticker history")
    p_hist.add_argument("limit", nargs="?", type=int, default=20)

    p_exp = sub.add_parser("export", help="Export passive Engram records by seq")
    p_exp.add_argument("--png", default=None)
    p_exp.add_argument("seqs", nargs="+", type=int)

    p_adm = sub.add_parser("admit", help="Admit digest-verified passive Engram")
    p_adm.add_argument("file")

    p_for = sub.add_parser("foreign", help="Inspect admitted foreign event by local seq")
    p_for.add_argument("seq", type=int)

    sub.add_parser("energy-status", help="Display energy conservation ledger")
    p_eg = sub.add_parser("energy-grant", help="Add energy tokens")
    p_eg.add_argument("--amount", type=int, required=True)

    p_pv = sub.add_parser("project-view", help="Project bounded VCW packet")
    p_pv.add_argument("--question", required=True)
    p_pv.add_argument("--budget", type=int, default=1024)
    p_pv.add_argument("--order-aware", action="store_true")

    sub.add_parser("rotate-segment", help="Seal current events into a verifiable segment")

    p_pc = sub.add_parser("pseudopod-create", help="Create active Engram pseudopod bundle")
    p_pc.add_argument("--target-nest", required=True)
    p_pc.add_argument("--task", required=True)
    p_pc.add_argument("--lease-sec", type=int, default=3600)
    p_pc.add_argument("--budget", type=int, default=400)
    p_pc.add_argument("--png", default=None)

    p_pe = sub.add_parser("pseudopod-embody", help="Embody pseudopod bundle in this NEST")
    p_pe.add_argument("--bundle", required=True)

    p_ps = sub.add_parser("pseudopod-step", help="Record pseudopod observation")
    p_ps.add_argument("--id", required=True)
    p_ps.add_argument("--action", required=True)
    p_ps.add_argument("--effect-uncertain", action="store_true")

    p_pt = sub.add_parser("pseudopod-think", help="Invoke broker inside an embodied Engram limb using parent PRIMER & lease budget")
    p_pt.add_argument("--id", required=True)
    p_pt.add_argument("--task", required=True)
    p_pt.add_argument("--purpose", default="Embodied Engram limb external cognition")
    p_pt.add_argument("--role", choices=("BODY", "MIND"), default="MIND")
    p_pt.add_argument("--out", default=None)

    p_psy = sub.add_parser("pseudopod-sync", help="Synchronize pseudopod back into parent NEST")
    p_psy.add_argument("--from-nest", required=True)
    p_psy.add_argument("--id", required=True)
    p_psy.add_argument("--drop-ack", action="store_true")

    p_pr = sub.add_parser("pseudopod-revoke", help="Revoke pseudopod grant")
    p_pr.add_argument("--id", required=True)

    p_np = sub.add_parser("net-policy", help="Configure NetAI voluntary sharing policy")
    p_np.add_argument("--allow-body", type=_parse_bool_flag, default=False)
    p_np.add_argument("--allow-mind", type=_parse_bool_flag, default=False)
    p_np.add_argument("--queue-cap", type=int, default=64)
    p_np.add_argument("--revoked", action="store_true")

    sub.add_parser("net-flush", help="Release eligible copies from NetAI outbox")

    p_ni = sub.add_parser("net-ingest", help="Ingest voluntary NetAI observations from JSON file")
    p_ni.add_argument("--file", required=True)

    sub.add_parser("net-wake", help="Wake NetAI with own PRIMER and inspect inbox")

    p_ru = sub.add_parser("reader-upgrade", help="Upgrade VCW reader version with postcheck")
    p_ru.add_argument("--version", required=True)
    p_ru.add_argument("--fail-postcheck", action="store_true")

    p_rr = sub.add_parser("reader-rollback", help="Rollback VCW reader version")
    p_rr.add_argument("--version", default="v1-indexed")

    p_rb = sub.add_parser("rebirth", help="Create explicitly linked independent successor organism")
    p_rb.add_argument("--successor-nest", required=True)
    p_rb.add_argument("--owner", required=True)
    p_rb.add_argument("--persona", required=True)

    p_ec = sub.add_parser("economy-check", help="Evaluate lifetime resource economy formula")
    p_ec.add_argument("--orig", type=int, required=True)
    p_ec.add_argument("--best", type=int, required=True)
    p_ec.add_argument("--setup", type=int, required=True)
    p_ec.add_argument("--prop", type=int, required=True)
    p_ec.add_argument("--uses", type=int, required=True)
    p_ec.add_argument("--refresh", type=int, default=0)
    p_ec.add_argument("--cleanup", type=int, default=0)

    p_ro = sub.add_parser("resolve-organ", help="Check BODY/NEST/ECOSYSTEM and grow Organ only if absent")
    p_ro.add_argument("--capability", required=True)
    p_ro.add_argument("--needed", type=_parse_bool_flag, default=True)

    sub.add_parser("nest-status", help="Inspect NEST directory & dependency binding")

    p_rq = sub.add_parser("requalify-nest", help="Re-discover, challenge, and rebind a relocated NEST")
    p_rq.add_argument("--sandbox-home", default=None)

    p_dc = sub.add_parser("diplomat-create", help="Create a PRIMER-aligned Diplomatic Engram")
    p_dc.add_argument("--mission", required=True)
    p_dc.add_argument("--target-hint", default="")
    p_dc.add_argument("--capability", default=None)
    p_dc.add_argument("--spec-file", default=None)
    p_dc.add_argument("--anchor-file", default=None, help="Path to an Anchor Code 2.0 .anchor file for constructive synthesis")
    p_dc.add_argument("--out", default=None)
    p_dc.add_argument("--budget", type=int, default=400)
    p_dc.add_argument("--no-primer", action="store_true")

    p_dr = sub.add_parser("diplomat-receive", help="Receive a digest-verified Diplomatic Engram")
    p_dr.add_argument("file")
    p_dr.add_argument("--note", default="")
    p_dr.add_argument("--out", default=None)

    p_drec = sub.add_parser("diplomat-reconcile", help="Reconcile returned Diplomatic Engram pouch")
    p_drec.add_argument("--admit-organ", action="store_true", help="Verify & admit compiled BioSoftware organ into .mantle/organs/")
    p_drec.add_argument("file")

    p_ms = sub.add_parser("mind-state", help="Inspect or toggle MIND online/offline (BODY stays completely independent)")
    p_ms.add_argument("--online", action="store_true")
    p_ms.add_argument("--offline", action="store_true")

    sub.add_parser("sense-notes", help="Sense human drop-notes in NEST -> Startle Beat -> BODY instructions -> MIND reply")

    p_pls = sub.add_parser("pulse", help="Run background autonomic maintenance, immunity, note-sensing & planning cycles")
    p_pls.add_argument("--cycles", type=int, default=1)
    p_pls.add_argument("--interval-ms", type=int, default=0)

    p_ip = sub.add_parser("immunity-plan", help="Compute exact Genesis Immunity portfolio certificate")
    p_ip.add_argument("--petals", type=int, default=3)
    p_ip.add_argument("--budget", type=int, default=None, help="Total checkpoint bit budget (0..128)")
    p_ip.add_argument("--deadline", type=int, default=None, help="Observation deadline horizon (0..64)")

    p_iv = sub.add_parser("immunity-verify", help="Independently replay and audit Immunity certificate")
    p_iv.add_argument("--file", default=None, help="Optional certificate JSON path")
    p_iv.add_argument("--dual-kernel", action="store_true", help="Verify with both Python audit and Node verify_immunity.mjs")
    p_iv.add_argument("--js-verifier", default=None, help="Optional explicit path to lab/verify_immunity.mjs")

    p_or = sub.add_parser("organ-recover", help="Run fault-tolerant Continuity checkpoint recovery for an organ")
    p_or.add_argument("--capability", required=True)
    p_or.add_argument("--list-decode", action="store_true")
    p_cut = sub.add_parser("replay-cut", help="Replay a binary organ or verify a Ticker sequence")
    mode = p_cut.add_mutually_exclusive_group(required=True)
    mode.add_argument("--seq", type=int)
    mode.add_argument("--capability")
    p_cut.add_argument("--word")
    tick_group = p_cut.add_mutually_exclusive_group()
    tick_group.add_argument("--tick", type=int)
    tick_group.add_argument("--ticks", type=int, nargs="+")

    p_min = sub.add_parser("anchor-minimize", help="Produce a behaviorally equivalent reachable quotient")
    p_min.add_argument("--anchor-file", required=True)
    p_min.add_argument("--out")
    p_cert = sub.add_parser("anchor-certify", help="Compress an Anchor to its minimal quotient and certify equivalence against a reference")
    p_cert.add_argument("--anchor-file", required=True)
    p_cert.add_argument("--reference", type=Path, default=None)
    p_cert.add_argument("--out", default=None)
    p_spec = sub.add_parser("spectral-audit", help="Compute finite spectral envelope or detect stream anomalies on a binary Organ")
    p_spec.add_argument("--capability", required=True)
    p_spec.add_argument("--outputs", default=None, help="Observed binary output stream (0/1) to test against envelope")
    p_spec.add_argument("--horizon", type=int, default=32)
    p_spec.add_argument("--sigma", type=float, default=3.0)
    p_learn = sub.add_parser("learn-stateful-reflex", help="Learn from binary reset traces")
    p_learn.add_argument("--spec-file", required=True)
    p_or.add_argument("--word", required=True, help="Binary input stream of 0 and 1")
    p_or.add_argument("--signal", required=True, help="Binary MIND-health signal stream (1=online, 0=offline)")
    p_or.add_argument("--fault", choices=["none", "single", "double", "erase", "triple"], default="none")
    p_or.add_argument("--shield", choices=["observe", "detect", "repair1", "repair2", "repair3", "legacy"], default=None)

    p_ac = sub.add_parser("anchor-check", help="Validate an Anchor Code 2.0 file and report G/G+H synthesis readiness")
    p_ac.add_argument("--anchor-file", required=True)
    p_ac.add_argument("--reference", type=Path)

    p_aa = sub.add_parser("anchor-admit", help="Compile, AST-audit, self-test, and admit an Anchor 2.0 organ into BODY")
    p_aa.add_argument("--capability", required=True)
    p_aa.add_argument("--reference", type=Path)
    p_aa.add_argument("--strict-semantics", action="store_true")
    p_aa.add_argument("--auto-minimize", action="store_true")
    p_aa.add_argument("--anchor-file", required=True)
    p_aa.add_argument("--falsifier", required=True, help="Concrete host-receiver falsifier bridging spec to reality")
    p_aa.add_argument("--shield", choices=["observe", "detect", "repair1", "repair2", "repair3"], default=None)
    p_aa.add_argument("--falsifier-cmd", default=None, help="Optional read-only host CLI args probed live before admission")
    p_aa.add_argument("--expect-substr", default=None, help="Optional expected substring in live falsifier probe output")
    p_aa.add_argument("--sandbox-home", default=None)

    p_oe = sub.add_parser("organ-eval", help="Execute an admitted BioSoftware Organ locally at 0 cognitive tokens")
    p_oe.add_argument("--capability", required=True)
    p_oe.add_argument("--args", nargs="*", default=[])

    p_aco = sub.add_parser("anchor-compose", help="Verify serial WH->BH interface totality across composed Anchor 2.0 files")
    p_aco.add_argument("--anchors", nargs="+", required=True)
    p_aco.add_argument("--bind-input", action="append", default=None)

    p_cr = sub.add_parser("crystallize-reflex", help="Disprove rivals, verify domain, emit Anchor 2.0, check economy, and admit 0-token Organ")
    p_cr.add_argument("--spec-file", required=True)
    p_cr.add_argument("--sandbox-home", default=None)

    sub.add_parser("continuity-status", help="Inspect unified Layer 0 organ checkpoints + Layer 2 cognitive outage & duty continuity")

    p_pvc = sub.add_parser("provider-continuity", help="Verify PRIMER identity, open duties, and energy conservation across two providers")
    p_pvc.add_argument("--adapter-a", required=True)
    p_pvc.add_argument("--approve-a", required=True)
    p_pvc.add_argument("--adapter-b", required=True)
    p_pvc.add_argument("--approve-b", required=True)
    p_pvc.add_argument("--task", default="Verify cross-provider identity and duty continuity")

    p_cp = sub.add_parser("coordination-plan", help="Price shared Anchor indices and compare eligible routes")
    p_cp.add_argument("--plan-file", required=True, type=Path)
    p_tv = sub.add_parser("trace-validate", help="Validate an observed execution trace against an admitted or embedded Anchor")
    p_tv.add_argument("--capability", required=True)
    p_tv.add_argument("--trace-file", required=True, type=Path)
    p_iv = sub.add_parser("inductive-verify", help="Verify a compact inductive safety invariant certificate on an Anchor")
    p_iv.add_argument("--anchor-file", required=True)
    p_iv.add_argument("--invariant", required=True, help="Comma-separated state names forming the inductive invariant")
    p_iv.add_argument("--unsafe-output", action="append", default=[])
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_cli()
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    norm_argv: list[str] = []
    idx = 0
    while idx < len(raw_argv):
        if raw_argv[idx] == "--falsifier-cmd" and idx + 1 < len(raw_argv):
            norm_argv.append(f"--falsifier-cmd={raw_argv[idx + 1]}")
            idx += 2
        else:
            norm_argv.append(raw_argv[idx])
            idx += 1
    args = parser.parse_args(norm_argv)
    heart = Heart(args.nest)

    try:
        if args.agent:
            heart._ensure_installed()
            packet, qid, _ = heart.prepare_cognitive_packet(
                role=args.role,
                task="Interactive operator cognitive exchange",
                purpose="Bounded advisory proposal",
                evidence=heart.brief(),
            )
            res_key = f"agent-{qid}"
            heart.reserve_energy(res_key, args.role, "interactive-agent", HARD_TOKEN_CAP)
            wire = canonical_bytes(packet)
            sys.stdout.buffer.write(wire + b"\n")
            sys.stdout.buffer.flush()
            raw_reply = sys.stdin.buffer.readline(MAX_BROKER_REPLY_BYTES + 64)
            out = heart.validate_and_record_proposal(
                role=args.role,
                qid=qid,
                cap=HARD_TOKEN_CAP,
                raw_reply=raw_reply,
                adapter_id="interactive-agent",
                packet_bytes=wire,
                reservation_key=res_key,
            )
            print(canonical_json(out))
            return 0

        cmd = args.command
        if not cmd:
            parser.print_help()
            return 2

        if cmd == "tool":
            raw = sys.stdin.buffer.read(MAX_TOOL_INPUT_BYTES + 1)
            if len(raw) > MAX_TOOL_INPUT_BYTES:
                raise MantleError(f"Tool stdin exceeds {MAX_TOOL_INPUT_BYTES} bytes")
            line = raw.decode("utf-8").strip()
            if not line:
                raise MantleError("Empty tool request")
            req = json.loads(line)
            out = heart.handle_tool_request(req)
            sys.stdout.write(canonical_json(out) + "\n")
            return 0

        if cmd == "install":
            print(json.dumps(heart.install(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "brief":
            print(json.dumps(heart.brief(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "autonomize":
            res = heart.autonomize(
                owner=args.owner,
                persona=args.persona,
                purpose=args.purpose,
                adapter_path=Path(args.adapter) if args.adapter else None,
                adapter_digest=args.approve,
                isolated_home=Path(args.sandbox_home) if args.sandbox_home else None,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "app":
            clean_app_args = args.app_args[1:] if args.app_args and args.app_args[0] == "--" else args.app_args
            res = heart.app(
                clean_app_args,
                isolated_home=Path(args.sandbox_home) if args.sandbox_home else None,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0 if res["returncode"] == 0 else res["returncode"]
        if cmd == "discover":
            print(json.dumps(heart.discover(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "inspect-root":
            print(json.dumps(heart.inspect_root(Path(args.sandbox_home) if args.sandbox_home else None), indent=2, ensure_ascii=False))
            return 0
        if cmd == "connect":
            print(json.dumps(heart.connect(Path(args.plugin_home) if args.plugin_home else None), indent=2, ensure_ascii=False))
            return 0
        if cmd == "detach":
            print(json.dumps(heart.detach(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "challenge":
            res = heart.challenge()
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0 if res["passed"] else 1
        if cmd == "qualify":
            print(json.dumps(heart.qualify(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "beat":
            print(json.dumps(heart.beat(cause=args.cause), indent=2, ensure_ascii=False))
            return 0
        if cmd == "activate":
            pw = os.environ.get(args.passphrase_env) if args.passphrase_env else None
            if pw is None and not args.local_custody:
                pw = getpass.getpass("New Body Key passphrase: ")
            res = heart.activate(owner=args.owner, persona=args.persona, passphrase=pw, local_custody=args.local_custody)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "face":
            print(json.dumps(heart.face_action(args.mode, task_name=args.task), indent=2, ensure_ascii=False))
            return 0
        if cmd == "propose":
            if not args.adapter or not args.approve:
                raise MantleError("propose requires --adapter PATH and --approve DIGEST")
            res = heart.invoke_broker(
                role=args.role,
                adapter_path=Path(args.adapter),
                expected_digest=args.approve,
                task=args.task,
                purpose=args.purpose,
                evidence=heart.brief(),
                cap=args.cap,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "record":
            print(json.dumps(heart.record_operator_json(Path(args.json_file)), indent=2, ensure_ascii=False))
            return 0
        if cmd == "recall":
            print(json.dumps(heart.ticker.recall(args.term, cut=args.cut, after=args.after), indent=2, ensure_ascii=False))
            return 0
        if cmd == "review":
            with heart.ticker._conn() as conn:
                effects = [dict(r) for r in conn.execute("SELECT * FROM effects").fetchall()]
                ledger = [dict(r) for r in conn.execute("SELECT * FROM energy_ledger").fetchall()]
                pressures = [dict(r) for r in conn.execute("SELECT * FROM pressures").fetchall()]
            print(json.dumps({
                "energy": heart.energy_status(),
                "open_duties": heart.ticker.open_duties(),
                "effects": effects,
                "energy_ledger": ledger,
                "pressures": pressures,
            }, indent=2, ensure_ascii=False))
            return 0
        if cmd == "history":
            with heart.ticker._conn() as conn:
                rows = [dict(r) for r in conn.execute("SELECT * FROM events ORDER BY seq DESC LIMIT ?", (args.limit,)).fetchall()]
            print(json.dumps(list(reversed(rows)), indent=2, ensure_ascii=False))
            return 0
        if cmd == "export":
            res = heart.export_engram(args.seqs, png_out=Path(args.png) if args.png else None)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "admit":
            if not args.approve:
                raise MantleError("admit requires --approve DIGEST")
            res = heart.admit_engram(Path(args.file), args.approve)
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "foreign":
            with heart.ticker._conn() as conn:
                row = conn.execute("SELECT * FROM foreign_events WHERE local_seq=?", (args.seq,)).fetchone()
            print(json.dumps(dict(row) if row else {"local_seq": args.seq, "status": "unknown"}, indent=2, ensure_ascii=False))
            return 0
        if cmd == "energy-status":
            print(json.dumps(heart.energy_status(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "energy-grant":
            print(json.dumps(heart.energy_grant(args.amount), indent=2, ensure_ascii=False))
            return 0
        if cmd == "project-view":
            ident = heart._identity_row()
            res = heart.ticker.project_view(
                question=args.question,
                primer=ident["primer"] if ident else None,
                budget=args.budget,
                order_aware=args.order_aware,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "rotate-segment":
            print(json.dumps(heart.ticker.rotate_segment(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "pseudopod-create":
            res = heart.pseudopod_create(
                target_nest=Path(args.target_nest),
                task=args.task,
                lease_sec=args.lease_sec,
                budget=args.budget,
                png_out=Path(args.png) if args.png else None,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "pseudopod-embody":
            print(json.dumps(heart.pseudopod_embody(Path(args.bundle)), indent=2, ensure_ascii=False))
            return 0
        if cmd == "pseudopod-step":
            print(json.dumps(heart.pseudopod_step(projection_id=args.id, action=args.action, effect_uncertain=args.effect_uncertain), indent=2, ensure_ascii=False))
            return 0
        if cmd == "pseudopod-think":
            if not args.adapter or not args.approve:
                raise MantleError("pseudopod-think requires --adapter PATH and --approve DIGEST")
            res = heart.pseudopod_think(
                projection_id=args.id,
                task=args.task,
                adapter_path=Path(args.adapter),
                expected_digest=args.approve,
                role=args.role,
                purpose=args.purpose,
                out_engram=Path(args.out) if args.out else None,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "pseudopod-sync":
            print(json.dumps(heart.pseudopod_sync(remote_nest=Path(args.from_nest), projection_id=args.id, drop_ack=args.drop_ack), indent=2, ensure_ascii=False))
            return 0
        if cmd == "pseudopod-revoke":
            print(json.dumps(heart.pseudopod_revoke(args.id), indent=2, ensure_ascii=False))
            return 0
        if cmd == "net-policy":
            print(json.dumps(heart.net_policy(allow_body=args.allow_body, allow_mind=args.allow_mind, queue_cap=args.queue_cap, revoked=args.revoked), indent=2, ensure_ascii=False))
            return 0
        if cmd == "net-flush":
            print(json.dumps(heart.net_flush_outbox(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "net-ingest":
            copies = json.loads(Path(args.file).read_text(encoding="utf-8"))
            print(json.dumps(heart.net_ingest(copies), indent=2, ensure_ascii=False))
            return 0
        if cmd == "net-wake":
            res = heart.net_wake(
                adapter_path=Path(args.adapter) if args.adapter else None,
                adapter_digest=args.approve,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "reader-upgrade":
            print(json.dumps(heart.reader_upgrade(args.version, fail_postcheck=args.fail_postcheck), indent=2, ensure_ascii=False))
            return 0
        if cmd == "reader-rollback":
            print(json.dumps(heart.reader_rollback(args.version), indent=2, ensure_ascii=False))
            return 0
        if cmd == "rebirth":
            print(json.dumps(heart.rebirth(successor_nest=Path(args.successor_nest), owner=args.owner, persona=args.persona), indent=2, ensure_ascii=False))
            return 0
        if cmd == "economy-check":
            print(json.dumps(heart.economy_check(original_per_use=args.orig, best_per_use=args.best, setup=args.setup, proposed_per_use=args.prop, uses=args.uses, refresh=args.refresh, cleanup=args.cleanup), indent=2, ensure_ascii=False))
            return 0
        if cmd == "resolve-organ":
            print(json.dumps(heart.resolve_or_grow_organ(args.capability, needed=args.needed), indent=2, ensure_ascii=False))
            return 0
        if cmd == "nest-status":
            print(json.dumps(heart.nest_status(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "requalify-nest":
            print(json.dumps(heart.requalify_nest(isolated_home=Path(args.sandbox_home) if args.sandbox_home else None), indent=2, ensure_ascii=False))
            return 0
        if cmd == "diplomat-create":
            a_spec, g_spec, a_src = None, None, None
            if args.spec_file:
                spec_obj = json.loads(Path(args.spec_file).read_text(encoding="utf-8"))
                a_spec = spec_obj.get("anchor_spec")
                g_spec = spec_obj.get("gate_spec")
                a_src = spec_obj.get("anchor_source")
            if args.anchor_file:
                a_src = Path(args.anchor_file).read_text(encoding="utf-8")
            print(json.dumps(heart.diplomat_create(
                mission=args.mission,
                target_hint=args.target_hint,
                include_primer=not args.no_primer,
                budget=args.budget,
                capability=args.capability,
                anchor_source=a_src,
                anchor_spec=a_spec,
                gate_spec=g_spec,
                out_path=Path(args.out) if args.out else None,
            ), indent=2, ensure_ascii=False))
            return 0
        if cmd == "diplomat-receive":
            if not args.approve:
                raise MantleError("diplomat-receive requires --approve DIGEST")
            print(json.dumps(heart.diplomat_receive(Path(args.file), expected_digest=args.approve, response_note=args.note, out_pouch=Path(args.out) if args.out else None), indent=2, ensure_ascii=False))
            return 0
        if cmd == "diplomat-reconcile":
            if not args.approve:
                raise MantleError("diplomat-reconcile requires --approve DIGEST")
            print(json.dumps(heart.diplomat_reconcile(Path(args.file), expected_digest=args.approve, admit_organ=args.admit_organ), indent=2, ensure_ascii=False))
            return 0
        if cmd == "mind-state":
            if args.online and args.offline:
                raise MantleError("Specify at most one of --online or --offline")
            if args.online:
                res = heart.set_mind_state(True)
            elif args.offline:
                res = heart.set_mind_state(False)
            else:
                res = heart.mind_status()
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "sense-notes":
            res = heart.sense_nest_notes(
                adapter_path=Path(args.adapter) if args.adapter else None,
                expected_digest=args.approve,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "pulse":
            res = heart.autonomic_pulse(
                cycles=args.cycles,
                interval_ms=args.interval_ms,
                adapter_path=Path(args.adapter) if args.adapter else None,
                expected_digest=args.approve,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 0
        if cmd == "immunity-plan":
            print(json.dumps(heart.immunity_plan(
                petals=args.petals,
                budget=args.budget,
                deadline=args.deadline,
            ), indent=2, ensure_ascii=False))
            return 0
        if cmd == "immunity-verify":
            print(json.dumps(heart.immunity_verify(
                cert_path=Path(args.file) if args.file else None,
                dual_kernel=args.dual_kernel,
                js_verifier=Path(args.js_verifier) if args.js_verifier else None,
            ), indent=2, ensure_ascii=False))
            return 0
        if cmd == "anchor-minimize":
            report = minimize_anchor(load_anchor(args.anchor_file))
            report.pop("minimized_anchor")
            if args.out:
                Path(args.out).write_text(report["minimized_source"], encoding="utf-8")
            print(json.dumps(report, indent=2))
            return 0
        if cmd == "anchor-certify":
            report = heart.anchor_certify(
                args.anchor_file,
                reference_path=args.reference,
                out_path=args.out,
            )
            print(json.dumps(report, indent=2, allow_nan=False))
            return 0 if report["verdict"] == "certified" else 1
        if cmd == "spectral-audit":
            report = heart.spectral_audit(
                args.capability,
                outputs=args.outputs,
                horizon=args.horizon,
                confidence_sigma=args.sigma,
            )
            print(json.dumps(report, indent=2, allow_nan=False))
            return 0
        if cmd == "learn-stateful-reflex":
            spec = json.loads(Path(args.spec_file).read_text(encoding="utf-8-sig"))
            print(json.dumps(heart.learn_stateful_reflex(spec), indent=2))
            return 0
        if cmd == "replay-cut":
            if args.seq is not None:
                if args.word is not None or args.tick is not None or args.ticks is not None:
                    raise MantleError("--seq cannot be combined with --word or --tick")
                report = heart.ticker.verify_cut_sqrt(args.seq)
            elif args.word:
                report = heart.replay_cut(args.capability, args.word, args.tick, ticks=args.ticks)
            else:
                raise MantleError("Organ replay requires --word")
            print(json.dumps(report, indent=2))
            return 0
        if cmd == "organ-recover":
            print(json.dumps(heart.organ_recover(
                args.capability,
                word=args.word,
                signal=args.signal,
                fault=args.fault,
                decode_mode="list" if args.list_decode else "unique",
                shield=args.shield,
            ), indent=2, ensure_ascii=False))
            return 0
        if cmd == "anchor-check":
            print(json.dumps(heart.anchor_check(Path(args.anchor_file), args.reference), indent=2, ensure_ascii=False))
            return 0
        if cmd == "anchor-admit":
            f_args = shlex.split(args.falsifier_cmd) if args.falsifier_cmd else None
            print(json.dumps(heart.anchor_admit(
                args.capability,
                Path(args.anchor_file),
                falsifier=args.falsifier,
                reference=args.reference,
                strict_semantics=args.strict_semantics,
                auto_minimize=args.auto_minimize,
                shield=args.shield,
                falsifier_args=f_args,
                expect_substr=args.expect_substr,
                isolated_home=Path(args.sandbox_home) if args.sandbox_home else None,
            ), indent=2, ensure_ascii=False))
            return 0
        if cmd == "organ-eval":
            print(json.dumps(heart.organ_eval(args.capability, list(args.args)), indent=2, ensure_ascii=False))
            return 0
        if cmd == "anchor-compose":
            print(json.dumps(heart.compose_anchors(
                [Path(p) for p in args.anchors],
                bind_inputs=args.bind_input,
            ), indent=2, ensure_ascii=False))
            return 0
        if cmd == "crystallize-reflex":
            spec = json.loads(Path(args.spec_file).read_text(encoding="utf-8"))
            f_cmd = spec.get("falsifier_cmd")
            f_args = spec.get("falsifier_args")
            if f_args is None and isinstance(f_cmd, str) and f_cmd.strip():
                f_args = shlex.split(f_cmd)
            print(json.dumps(heart.crystallize_reflex(
                capability=str(spec["capability"]),
                input_domains=dict(spec["input_domains"]),
                rivals=dict(spec["rivals"]),
                observations=[(list(pair[0]), pair[1]) for pair in spec["observations"]],
                disprove_input=list(spec["disprove_input"]),
                disprove_actual=spec["disprove_actual"],
                host_observations=dict(spec["host_observations"]),
                falsifier=str(spec["falsifier"]),
                falsifier_args=f_args,
                expect_substr=spec.get("expect_substr"),
                mind_per_use=int(spec.get("mind_per_use", 120)),
                setup_tokens=int(spec.get("setup_tokens", 160)),
                expected_uses=int(spec.get("expected_uses", 5)),
                isolated_home=Path(args.sandbox_home) if args.sandbox_home else None,
            ), indent=2, ensure_ascii=False))
            return 0
        if cmd == "continuity-status":
            print(json.dumps(heart.continuity_status(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "provider-continuity":
            print(json.dumps(heart.verify_provider_continuity(
                adapter_a=Path(args.adapter_a),
                digest_a=args.approve_a,
                adapter_b=Path(args.adapter_b),
                digest_b=args.approve_b,
                task=args.task,
            ), indent=2, ensure_ascii=False))
            return 0
        if cmd == "coordination-plan":
            spec = json.loads(args.plan_file.read_text(encoding="utf-8-sig"))
            print(json.dumps(heart.coordination_plan(spec), indent=2, allow_nan=False))
            return 0
        if cmd == "trace-validate":
            trace = json.loads(args.trace_file.read_text(encoding="utf-8-sig"))
            rep = heart.validate_trace(args.capability, trace)
            print(json.dumps(rep, indent=2, allow_nan=False))
            return 0 if rep["verdict"] == "valid" else 1
        if cmd == "inductive-verify":
            inv_states = [s.strip() for s in args.invariant.split(",") if s.strip()]
            rep = verify_inductive_invariant(load_anchor(args.anchor_file), inv_states, args.unsafe_output)
            print(json.dumps(rep, indent=2, allow_nan=False))
            return 0 if rep["verdict"] == "verified" else 1
    except MantleError as exc:
        sys.stderr.write(f"REFUSED: {exc}\n")
        return 1
    except Exception as exc:
        sys.stderr.write(f"ERROR: {type(exc).__name__}: {exc}\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
