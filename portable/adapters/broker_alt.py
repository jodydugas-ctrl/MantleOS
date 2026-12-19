"""Alternate independent local broker for provider-switching acceptance checks (T19)."""
from __future__ import annotations

import json
import sys
from typing import Any

MAX_REPLY_BYTES = 4096
HARD_TOKEN_CAP = 1024


def main() -> int:
    raw = sys.stdin.buffer.read()
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, list) or len(data) != 3:
        raise ValueError("invalid packet shape")
    opening_tag, opening_text = data[0]
    role = data[1][1]
    q = data[2][1]
    if opening_tag not in ("BUILD", "PRIMER") or not opening_text:
        raise ValueError("missing opening")
    cap = min(int(q["cap"]), HARD_TOKEN_CAP)
    in_tok = min(cap - 20, max(1, (len(raw) + 3) // 4))
    proposal = (
        f"[alt-provider/{opening_tag}/{role}] Reconstructed check for {q['task']} "
        f"at cut={q['cut']} preserving prior obligations and receiver verification."
    )[:800]
    falsifier = (
        f"Disproved if prior cut={q['cut']} duties are lost or receiver parity fails."
    )[:800]
    out_tok = min(max(1, cap - in_tok), max(1, (len(proposal) + len(falsifier) + 3) // 4))
    reply: dict[str, Any] = {
        "id": q["id"],
        "proposal": proposal,
        "falsifier": falsifier,
        "input": in_tok,
        "output": out_tok,
    }
    encoded = json.dumps(reply, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_REPLY_BYTES:
        raise ValueError("reply exceeds 4096 bytes")
    sys.stdout.buffer.write(encoded + b"\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
