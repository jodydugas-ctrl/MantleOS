"""Deterministically bundle canonical genesis/ + anchors/ into single-file runtime/Heart.py and runtime/TheCompiler.py.

Usage:
    python scripts/sync_genesis_core.py          # Update marked blocks in place
    python scripts/sync_genesis_core.py --check  # Verify zero drift (exit 1 if stale)
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
GENESIS_DIR = ROOT / "genesis"
ANCHORS_DIR = ROOT / "anchors"
TARGETS = (
    ROOT / "runtime" / "Heart.py",
    ROOT / "runtime" / "TheCompiler.py",
)

BEGIN_MARKER = "# === BEGIN GENESIS FOUNDATION CORE ==="
END_MARKER = "# === END GENESIS FOUNDATION CORE ==="

MODULE_ORDER = (
    "circuits.py",
    "anchor.py",
    "geometry.py",
    "closure.py",
    "continuity.py",
    "supply.py",
    "immunity.py",
    "audit.py",
)


def _strip_module_header_and_relative_imports(src: str) -> list[str]:
    out: list[str] = []
    skip_future = True
    lines = src.splitlines()
    i = 0
    # Skip leading docstring
    if lines and lines[0].lstrip().startswith(('"""', "'''")):
        q = lines[0].lstrip()[:3]
        if lines[0].count(q) >= 2:
            i = 1
        else:
            i = 1
            while i < len(lines) and q not in lines[i]:
                i += 1
            i += 1
    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()
        if skip_future and (stripped.startswith("from __future__") or not stripped):
            i += 1
            continue
        skip_future = False
        # Skip package-internal relative imports (even multi-line)
        if re.match(r"^\s*from\s+\.[a-zA-Z0-9_]*\s+import\b", ln):
            if "(" in ln and ")" not in ln:
                while i < len(lines) and ")" not in lines[i]:
                    i += 1
            i += 1
            continue
        # Skip standard imports already provided at runtime top-level or re-emitted once cleanly
        if stripped in (
            "from collections import Counter, deque",
            "from collections import Counter",
            "from collections import defaultdict, deque",
            "from collections import defaultdict",
            "from dataclasses import dataclass, field",
            "from dataclasses import dataclass",
            "from fractions import Fraction as Q",
            "from fractions import Fraction",
            "from functools import cache, lru_cache",
            "from functools import cache",
            "from functools import lru_cache",
            "from hashlib import sha256",
            "from itertools import combinations, combinations_with_replacement",
            "from itertools import combinations, permutations, product",
            "from itertools import combinations, product",
            "from itertools import combinations",
            "from itertools import product",
            "from math import prod",
            "from pathlib import Path",
            "import json",
            "import re",
        ):
            i += 1
            continue
        out.append(ln)
        i += 1
    return out


def build_core_payload() -> tuple[str, str]:
    """Assemble flattened Genesis core + checksum."""
    h = sha256()
    anchors_map: dict[str, str] = {}
    for apath in sorted(ANCHORS_DIR.glob("*.anchor")):
        txt = apath.read_text(encoding="utf-8")
        anchors_map[apath.stem] = txt
        h.update(apath.name.encode("utf-8") + b"\x00" + txt.encode("utf-8") + b"\x00")

    raw_modules: dict[str, str] = {}
    for mname in MODULE_ORDER:
        txt = (GENESIS_DIR / mname).read_text(encoding="utf-8")
        raw_modules[mname] = txt
        h.update(mname.encode("utf-8") + b"\x00" + txt.encode("utf-8") + b"\x00")

    digest = h.hexdigest()

    parts: list[str] = [
        BEGIN_MARKER,
        f'GENESIS_CORE_SHA256 = "{digest}"',
        "from fractions import Fraction",
        "from fractions import Fraction as Q",
        "from functools import cache, lru_cache",
        "from itertools import combinations, combinations_with_replacement, permutations, product",
        "from math import prod",
        "from collections import Counter, defaultdict, deque",
        "from dataclasses import dataclass, field",
        "from hashlib import sha256",
        "import json",
        "from pathlib import Path",
        "import re",
        "",
        "EMBEDDED_ANCHORS: dict[str, str] = {",
    ]
    for stem, txt in anchors_map.items():
        parts.append(f"    {stem!r}: {txt!r},")
    parts.append("}")
    parts.append("")
    parts.append("def _load_anchor_with_bytes(path_or_stem):")
    parts.append("    p = Path(path_or_stem)")
    parts.append("    if p.is_file():")
    parts.append('        raw = p.read_bytes()')
    parts.append('        return parse_anchor(raw.decode("utf-8-sig")), raw, p.name')
    parts.append("    stem = p.stem")
    parts.append("    if stem in EMBEDDED_ANCHORS:")
    parts.append('        txt = EMBEDDED_ANCHORS[stem]')
    parts.append('        return parse_anchor(txt), txt.encode("utf-8"), f"{stem}.anchor"')
    parts.append("    raise FileNotFoundError(str(path_or_stem))")
    parts.append("")

    # Transform each module cleanly with collision-free naming
    for mname in MODULE_ORDER:
        lines = _strip_module_header_and_relative_imports(raw_modules[mname])
        text = "\n".join(lines)
        if mname == "anchor.py":
            text = text.replace("def parse(source):", "def parse_anchor(source):")
            text = re.sub(r"\bparse\(", "parse_anchor(", text)
            text = text.replace("def load(path):", "def load_anchor(path):")
            text = text.replace("def verify(anchor, circuit):", "def verify_anchor(anchor, circuit):")
        elif mname == "closure.py":
            text = text.replace("def audit(examples):", "def audit_closure(examples):")
        elif mname == "supply.py":
            text = text.replace("audit(circuits)", "audit_closure(circuits)")
            text = text.replace("def trace(", "def genesis_trace(")
            text = text.replace("def survey(", "def genesis_survey(")
            text = text.replace("def compile_anchor(anchor, op=G, supply=None):", "def genesis_compile_anchor(anchor, op=G, supply=None):")
        elif mname == "immunity.py":
            text = re.sub(r"(?m)^ROOT = .*$", "", text)
            text = re.sub(r"(?m)^ANCHORS_DIR = .*$", "", text)
            text = re.sub(r"\bparse\(", "parse_anchor(", text)
            text = re.sub(r"\bload\(", "load_anchor(", text)
            text = text.replace(
                "def assess(path, horizon=64):\n    p = Path(path)\n    return _assess_parsed(load_anchor(p), p.name, p.read_bytes(), horizon=horizon)",
                "def assess(path, horizon=64):\n    rule, raw, name = _load_anchor_with_bytes(path)\n    return _assess_parsed(rule, name, raw, horizon=horizon)",
            )
            text = text.replace(
                'items = [assess(ANCHORS_DIR / (name + ".anchor")) for name in FIXTURES]',
                'items = [assess(name) for name in FIXTURES]',
            )
        elif mname == "audit.py":
            text = re.sub(r"(?m)^ROOT = .*$", "", text)
            text = re.sub(r"(?m)^BASE = .*$", "", text)
            text = re.sub(r"\bparse\(", "parse_anchor(", text)
            text = re.sub(r"\bload\(", "load_anchor(", text)
            text = text.replace("def verify(doc):", "def verify_certificate(doc):")
            text = text.replace(
                'def audit_machine(item, stem):\n    path = BASE / (stem + ".anchor")\n    a = load_anchor(path)\n    return _audit_anchor_obj(item, a, path.read_bytes(), path.name)',
                'def audit_machine(item, stem):\n    a, raw, name = _load_anchor_with_bytes(stem)\n    return _audit_anchor_obj(item, a, raw, name)',
            )

        parts.append(f"# --- genesis/{mname} ---")
        parts.append(text.strip())
        parts.append("")

    parts.append(END_MARKER)
    bundle = "\n".join(parts)
    ast.parse(bundle)
    return bundle, digest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="Check parity without modifying files")
    args = ap.parse_args()

    bundle, digest = build_core_payload()
    stale: list[str] = []

    for target in TARGETS:
        if not target.is_file():
            raise RuntimeError(f"Target file missing: {target}")
        content = target.read_text(encoding="utf-8")
        if BEGIN_MARKER not in content or END_MARKER not in content:
            stale.append(f"{target.name} (missing markers)")
            continue
        pre, rest = content.split(BEGIN_MARKER, 1)
        _, post = rest.split(END_MARKER, 1)
        updated = pre + bundle + post
        if updated != content:
            if args.check:
                stale.append(target.name)
            else:
                target.write_text(updated, encoding="utf-8", newline="\n")
                print(f"Synced {target.relative_to(ROOT)} (core={digest[:16]}...)")
        else:
            print(f"Up-to-date {target.relative_to(ROOT)} (core={digest[:16]}...)")

    if args.check and stale:
        print(f"STALE GENESIS CORE in: {', '.join(stale)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
