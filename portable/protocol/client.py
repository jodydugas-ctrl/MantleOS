"""Bounded JSON tool-interface client for MantleOS Heart.py.

Exposes ``evidence(trusted_heart, expected_sha256, request)`` matching the
protocol contract in ``protocol/TOOLS.json``. Enforces:
- Trusted SHA-256 verification of ``Heart.py`` before execution
- UTF-8 JSON single-line stdin <= 8192 bytes
- UTF-8 JSON single-object stdout <= 32768 bytes (+ optional trailing newline)
- ``authority == "NONE"`` on accepted replies
- Mapping any refusal, nonzero exit, timeout, or malformed data to a held reply
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import sys
from typing import Any

MAX_INPUT_BYTES = 8192
MAX_OUTPUT_BYTES = 32769  # 32768 payload + '\n'


def _hold(reason: str, detail: str = "") -> dict[str, Any]:
    """Return a standardized held tool reply without raising raw host errors."""
    out: dict[str, Any] = {
        "ok": False,
        "authority": "NONE",
        "status": "hold",
        "reason": reason,
    }
    if detail:
        out["detail"] = detail[:512]
    return out


def file_sha256(path: Path | str) -> str:
    """Compute hex SHA-256 digest of a file."""
    h = sha256()
    with Path(path).open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def split_tool_schemas(tools_schema: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Expand top-level oneOf into individual fixed-op tool definitions.

    Useful for LLM providers that reject top-level ``oneOf`` in function schemas.
    """
    if tools_schema is None:
        schema_path = Path(__file__).with_name("TOOLS.json")
        tools_schema = json.loads(schema_path.read_text(encoding="utf-8"))
    defs = tools_schema.get("$defs", {})
    branches: list[dict[str, Any]] = []
    for name, branch in defs.items():
        props = dict(branch.get("properties", {}))
        props.pop("op", None)
        req = [field for field in branch.get("required", []) if field != "op"]
        branches.append({
            "name": f"mantle_evidence_{name}",
            "op": name,
            "description": branch.get("description", ""),
            "parameters": {
                "type": "object",
                "additionalProperties": False,
                "required": req,
                "properties": props,
            },
        })
    return branches


def evidence(
    trusted_heart: Path | str,
    expected_sha256: str,
    request: dict[str, Any],
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Send one bounded evidence request to a digest-verified Heart.py."""
    heart_path = Path(trusted_heart)
    if not heart_path.is_file():
        return _hold("heart_missing", str(heart_path))
    if not isinstance(expected_sha256, str) or len(expected_sha256) != 64:
        return _hold("invalid_expected_digest")
    actual_digest = file_sha256(heart_path)
    if actual_digest.lower() != expected_sha256.lower():
        return _hold(
            "heart_digest_mismatch",
            f"expected={expected_sha256.lower()} actual={actual_digest.lower()}",
        )
    if not isinstance(request, dict) or not isinstance(request.get("op"), str):
        return _hold("malformed_request", "request must be a JSON object with string 'op'")
    try:
        wire = (
            json.dumps(request, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
            + "\n"
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        return _hold("malformed_request", str(exc))
    if len(wire) > MAX_INPUT_BYTES:
        return _hold("request_too_large", f"{len(wire)} > {MAX_INPUT_BYTES}")

    env = {
        "PATH": os.environ.get("PATH", ""),
        "SystemRoot": os.environ.get("SystemRoot", ""),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    env = {k: v for k, v in env.items() if v}

    try:
        proc = subprocess.run(
            [sys.executable, "-I", str(heart_path.resolve()), "tool"],
            input=wire,
            capture_output=True,
            cwd=str(heart_path.resolve().parent),
            env=env,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return _hold("tool_timeout")
    except OSError as exc:
        return _hold("launch_failed", str(exc))

    if proc.returncode != 0:
        diag = proc.stderr.decode("utf-8", errors="replace").strip()
        return _hold("tool_refused", diag or f"exit={proc.returncode}")

    raw_out = proc.stdout
    if len(raw_out) > MAX_OUTPUT_BYTES:
        return _hold("reply_too_large", f"{len(raw_out)} > {MAX_OUTPUT_BYTES}")
    try:
        text = raw_out.decode("utf-8").strip()
        parsed = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return _hold("malformed_reply", str(exc))

    if not isinstance(parsed, dict) or parsed.get("ok") is not True:
        return _hold("unverified_reply")
    if parsed.get("authority") != "NONE":
        return _hold("invalid_authority")
    return parsed
