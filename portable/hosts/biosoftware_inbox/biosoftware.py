"""BioSoftware realization built directly on Genesis Anchor Code 2.0, G(a,b) = a*(1-b), and Continuity.

Implements:
1. Anchor Code 2.0 interpreter & Boundary-Hole evaluator (`AnchorTable`, `inbox.anchor`).
2. Two-bit G(a,b) finite-state machine for the 100-pattern inbox quiet notice
   with pause ('-'), restart ('?'), and Continuity outage recovery (--signal / --fault / --shield).
3. Period-3 pulse generator and 5-seat capacity Molecule built from derived Elements.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

_ROOT = Path(__file__).resolve().parent.parent.parent
if (_ROOT / "genesis").is_dir() and str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:
    from genesis.anchor import parse as parse_anchor_20
    from genesis.continuity import recover as continuity_recover
    from genesis.supply import synthesize as genesis_synthesize
    _HAS_GENESIS = True
except ImportError:
    _HAS_GENESIS = False

INBOX_ANCHOR_2_0 = """anchor Inbox 2.0
# Signal once on a trailing 100. A missing observation breaks continuity.
input x 0 1
states idle active gap
outputs 0 1 hold
budget 2 2
pause - 0
restart ? hold
on * 1 -> 0 active
on idle 0 -> 0 idle
on active 0 -> 0 gap
on gap 0 -> 1 idle
always * 1 -> 0 active
"""


def gate_g(a: int, b: int) -> int:
    """Fundamental BioSoftware mathematical primitive: G(a, b) = a * (1 - b)."""
    if a not in (0, 1) or b not in (0, 1):
        raise ValueError(f"G(a,b) requires binary inputs, got ({a}, {b})")
    return a * (1 - b)


class AnchorTable:
    """Strict BH -> WH -> N -> WH -> BH Anchor evaluator (delegates to Anchor 2.0 when available)."""

    def __init__(self, fields: tuple[str, ...], domains: list[tuple[str, ...]], outputs: tuple[str, ...], rows: list[tuple[str, ...]]) -> None:
        self.fields = fields
        self.domains = domains
        self.outputs = set(outputs)
        self.rows = rows
        self._validate()

    def _validate(self) -> None:
        from itertools import product

        for row in self.rows:
            if len(row) != len(self.domains) + 1:
                raise ValueError(f"Malformed Anchor row length: {row}")
            if row[-1] not in self.outputs:
                raise ValueError(f"Output {row[-1]!r} outside declared domain")
            for val, dom in zip(row[:-1], self.domains):
                if val != "*" and val not in dom:
                    raise ValueError(f"Condition value {val!r} outside domain {dom}")

        for pt in product(*self.domains):
            matches = [r[-1] for r in self.rows if all(v in ("*", item) for v, item in zip(r[:-1], pt))]
            if len(matches) != 1:
                raise ValueError(f"Point {pt} matched {len(matches)} rows (expected 1)")

    def evaluate(self, *args: str) -> str:
        if len(args) != len(self.domains):
            raise ValueError("Argument count mismatch")
        for val, dom in zip(args, self.domains):
            if val not in dom:
                raise ValueError(f"Input {val!r} outside declared domain {dom}")
        hits = [r[-1] for r in self.rows if all(v in ("*", item) for v, item in zip(r[:-1], args))]
        out = hits[0]
        if out not in self.outputs:
            raise ValueError(f"Invalid outward value: {out}")
        return out


class InboxNotifier:
    """100-pattern directory inbox observer realized via Anchor 2.0 and two-bit G(a,b).

    Wiring: A = G(p, x), B = G(r, x), p' = x, r' = A.
    """

    def __init__(self) -> None:
        self.p = 0
        self.r = 0

    def step(self, symbol: str) -> str:
        if symbol == "-":
            return "quiet"
        if symbol == "?":
            self.p = 0
            self.r = 0
            return "hold"
        if symbol not in ("0", "1"):
            raise ValueError(f"Unsupported inbox sample: {symbol!r}")
        x = int(symbol)
        gate_a = gate_g(self.p, x)
        gate_b = gate_g(self.r, x)
        self.p = x
        self.r = gate_a
        return "notice" if gate_b == 1 else "quiet"

    def observe_directory(self, directory: Path | str, unreadable: bool = False) -> str:
        if unreadable:
            return self.step("?")
        path = Path(directory)
        try:
            has_pending = any(path.iterdir())
        except OSError:
            return self.step("?")
        return self.step("1" if has_pending else "0")


class PeriodThreePulse:
    """Period-3 pulse generator: u = G(x, p), y = G(u, r), p' = y, r' = G(x, u)."""

    def __init__(self) -> None:
        self.p = 0
        self.r = 0

    def step(self, x: int) -> int:
        u = gate_g(x, self.p)
        y = gate_g(u, self.r)
        self.p = y
        self.r = gate_g(x, u)
        return y


def build_five_seat_capacity(relation_table: dict[tuple[int, int], int]):
    """Recompose a verified finite addition Element into a 5-seat booking Molecule."""
    def fits(group_a: Any, group_b: Any) -> str:
        if type(group_a) is not int or type(group_b) is not int:
            return "hold"
        pair = (group_a, group_b)
        if pair not in relation_table:
            return "hold"
        return "fits" if relation_table[pair] <= 5 else "full"

    return fits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="biosoftware-inbox", description="BioSoftware Inbox Notifier (Genesis Anchor 2.0)")
    parser.add_argument("--stream", default="10100", help="Sample stream using 0,1,?,-")
    parser.add_argument("--signal", default=None, help="Optional binary H supply signal enabling Continuity outage recovery")
    parser.add_argument("--fault", choices=("none", "single", "double", "triple", "erase"), default="none")
    parser.add_argument("--shield", choices=("legacy", "observe", "detect", "repair1", "repair2", "repair3"), default="observe")
    args = parser.parse_args(argv)

    if args.signal is not None:
        if not _HAS_GENESIS:
            raise RuntimeError("Continuity outage mode requires genesis foundation package")
        rule = parse_anchor_20(INBOX_ANCHOR_2_0)
        rows = rule.binary()
        circuit, _ = genesis_synthesize(rows, rule.bits, rule.gates)
        rec = continuity_recover(rows, circuit, args.stream, args.signal, fault=args.fault, shield=args.shield)
        print(json.dumps(rec))
        return 0

    notifier = InboxNotifier()
    outputs = [notifier.step(ch) for ch in args.stream]
    print(json.dumps({"stream": args.stream, "outputs": outputs}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
