"""Deterministic local bounded cognitive broker for MantleOS BODY/MIND calls.

Reads one ordered JSON pair array from stdin:
    [[opening_tag, opening_text], ["role", role], ["question", question_obj]]
where opening_tag is "BUILD" (pre-birth development) or "PRIMER" (active personal).
Emits one bounded JSON object (<= 4096 bytes) on stdout:
    {"id": ..., "proposal": ..., "falsifier": ..., "input": int, "output": int}

Supports deterministic fault injection via MANTLE_BROKER_FAULT environment
variable for acceptance testing (timeout, malformed, overcap, wrong_id, missing_usage).
"""
from __future__ import annotations

import json
import os
import sys
import time
from typing import Any

MAX_REPLY_BYTES = 4096
MAX_TEXT_CHARS = 800
HARD_TOKEN_CAP = 1024


def estimate_tokens(text: str) -> int:
    """Deterministic conservative token estimate (ceil(len / 4) + 1)."""
    return max(1, (len(text.encode("utf-8")) + 3) // 4)


def parse_packet(raw: bytes) -> tuple[str, str, str, dict[str, Any]]:
    """Validate incoming ordered pair packet."""
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, list) or len(data) != 3:
        raise ValueError("packet must be an ordered 3-pair array")
    first, second, third = data
    if not (isinstance(first, list) and len(first) == 2 and first[0] in ("BUILD", "PRIMER")):
        raise ValueError("first entry must be BUILD or PRIMER opening")
    if not isinstance(first[1], str) or not first[1].strip():
        raise ValueError("opening text must be non-empty string")
    if not (isinstance(second, list) and len(second) == 2 and second[0] == "role" and second[1] in ("BODY", "MIND")):
        raise ValueError("second entry must declare role BODY or MIND")
    if not (isinstance(third, list) and len(third) == 2 and third[0] == "question" and isinstance(third[1], dict)):
        raise ValueError("third entry must be question object")
    q = third[1]
    for req in ("id", "task", "purpose", "evidence", "view", "cut", "deadline", "cap"):
        if req not in q:
            raise ValueError(f"missing question field: {req}")
    return first[0], first[1], second[1], q


def build_proposal(opening_tag: str, role: str, q: dict[str, Any]) -> tuple[str, str]:
    """Produce a grounded, bounded proposal and falsifier from the supplied evidence."""
    task = str(q.get("task", ""))[:120]
    purpose = str(q.get("purpose", ""))[:120]
    cut = q.get("cut", 0)
    ev = q.get("evidence", {})
    ev_keys = sorted(ev.keys()) if isinstance(ev, dict) else []
    mode_label = "developmental" if opening_tag == "BUILD" else "personal"

    if role == "MIND" and isinstance(ev, dict) and "human_note" in ev:
        note_text = str(ev.get("human_note", "")).strip()[:240]
        b_inst = ev.get("body_instructions", {})
        if not isinstance(b_inst, dict):
            b_inst = {}
        sealed_keys = [str(k) for k in b_inst.get("sealed_keys", [])]
        facts = [str(x) for x in b_inst.get("extracted_data", [])]
        note_file = str(ev.get("note_file", "note.txt"))
        parts = [f"[{mode_label}/MIND @cut={cut}] Answered human note '{note_file}'."]
        if sealed_keys:
            parts.append(f"Confirmed secrets sealed in Custody Vault: {', '.join(sealed_keys)}.")
        if facts:
            parts.append(f"Recorded data: {'; '.join(facts)[:180]}.")
        if note_text:
            parts.append(f"Note summary: {note_text}")
        proposal = " ".join(parts)
        falsifier = f"Falsified if appended file receipt disagrees with cut={cut} or leaks sealed secrets."
        return proposal[:MAX_TEXT_CHARS], falsifier[:MAX_TEXT_CHARS]

    if role == "BODY":
        proposal = (
            f"[{mode_label}/BODY @cut={cut}] Classify task '{task}' under purpose '{purpose}'. "
            f"Inspect evidence keys ({', '.join(ev_keys) or 'none'}), verify site/receiver parity "
            f"before advancing, and hold any unverified external mutation."
        )
        falsifier = (
            f"Falsified if independent receiver observation disagrees with internal return, "
            f"if cut={cut} changed during evaluation, or if an ungranted effect occurs."
        )
    else:
        proposal = (
            f"[{mode_label}/MIND @cut={cut}] Propose reversible check for '{task}' ({purpose}). "
            f"Run clean baseline on disposable target, attach supported observer, verify receiver "
            f"freshness and detach parity using evidence ({', '.join(ev_keys) or 'none'})."
        )
        falsifier = (
            f"Falsified if baseline and attached native outcomes differ, if observer fault "
            f"breaks native behavior, or if receiver freshness fails on repeated output."
        )
    return proposal[:MAX_TEXT_CHARS], falsifier[:MAX_TEXT_CHARS]


def main() -> int:
    fault = os.environ.get("MANTLE_BROKER_FAULT", "").strip().lower()
    if fault == "timeout":
        time.sleep(2.5)
        return 1
    if fault == "malformed":
        sys.stdout.write("{not-valid-json\n")
        sys.stdout.flush()
        return 0

    raw = sys.stdin.buffer.read()
    opening_tag, _opening_text, role, q = parse_packet(raw)
    cap = min(int(q["cap"]), HARD_TOKEN_CAP)
    in_tok = estimate_tokens(raw.decode("utf-8"))

    if fault == "overcap":
        in_tok = cap + 50

    proposal, falsifier = build_proposal(opening_tag, role, q)
    out_tok = estimate_tokens(proposal + "\n" + falsifier)

    # Trim text if input + output exceeds cap while keeping valid non-empty bounds.
    if fault != "overcap" and in_tok + out_tok > cap:
        avail_out = max(1, cap - in_tok)
        max_chars = max(16, avail_out * 3)
        half = max(8, max_chars // 2)
        proposal = proposal[:half]
        falsifier = falsifier[:half]
        out_tok = min(avail_out, estimate_tokens(proposal + falsifier))
        if in_tok + out_tok > cap:
            in_tok = max(0, cap - out_tok)

    qid = "WRONG-ID" if fault == "wrong_id" else q["id"]
    reply: dict[str, Any] = {
        "id": qid,
        "proposal": proposal,
        "falsifier": falsifier,
        "input": in_tok,
        "output": out_tok,
    }
    if fault == "missing_usage":
        reply.pop("output")

    encoded = json.dumps(reply, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_REPLY_BYTES:
        raise ValueError("encoded reply exceeds 4096 bytes")
    sys.stdout.buffer.write(encoded + b"\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
