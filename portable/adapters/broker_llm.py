"""Optional live LLM broker adapter for MantleOS (stdlib urllib only).

Supports:
- Gemini API (GEMINI_API_KEY + optional MANTLE_GEMINI_MODEL, default gemini-2.5-flash)
- OpenAI-compatible API (OPENAI_API_KEY + optional OPENAI_BASE_URL, OPENAI_MODEL)
- Local Ollama API (OLLAMA_HOST + optional OLLAMA_MODEL)

Preserves BUILD or PRIMER strictly as the first system/logical instruction,
never logs credentials or authorization headers, enforces 40s timeout and
1024 combined token cap, and withholds if provider token usage is absent.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

MAX_REPLY_BYTES = 4096
HARD_TOKEN_CAP = 1024
DEFAULT_TIMEOUT = 35.0


def _build_prompts(packet: list[Any]) -> tuple[str, str, dict[str, Any]]:
    if not isinstance(packet, list) or len(packet) != 3:
        raise ValueError("packet must be an ordered 3-pair array")
    opening_tag, opening_text = packet[0]
    role = packet[1][1]
    q = packet[2][1]
    if opening_tag not in ("BUILD", "PRIMER"):
        raise ValueError("opening must be BUILD or PRIMER")
    system_prompt = (
        f"[{opening_tag}]\n{opening_text}\n\n"
        "Respond ONLY with a single JSON object having keys: "
        '"id", "proposal", "falsifier". '
        "Each string must be 1 to 800 characters. No markdown fences."
    )
    user_prompt = json.dumps(
        {"role": role, "question": q},
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return system_prompt, user_prompt, q


def _http_json(url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _call_gemini(api_key: str, system_prompt: str, user_prompt: str, cap: int) -> tuple[dict[str, Any], int, int]:
    model = os.environ.get("MANTLE_GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "maxOutputTokens": min(512, max(64, cap // 2)),
            "temperature": 0.2,
        },
    }
    res = _http_json(
        url,
        payload,
        {"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    usage = res.get("usageMetadata", {})
    in_tok = usage.get("promptTokenCount")
    out_tok = usage.get("candidatesTokenCount")
    if not isinstance(in_tok, int) or not isinstance(out_tok, int):
        raise RuntimeError("missing Gemini usageMetadata token counts; withholding")
    text = res["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(text), in_tok, out_tok


def _call_openai(api_key: str, system_prompt: str, user_prompt: str, cap: int) -> tuple[dict[str, Any], int, int]:
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "response_format": {"type": "json_object"},
        "max_tokens": min(512, max(64, cap // 2)),
        "temperature": 0.2,
    }
    res = _http_json(
        f"{base}/chat/completions",
        payload,
        {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
    )
    usage = res.get("usage", {})
    in_tok = usage.get("prompt_tokens")
    out_tok = usage.get("completion_tokens")
    if not isinstance(in_tok, int) or not isinstance(out_tok, int):
        raise RuntimeError("missing OpenAI usage token counts; withholding")
    text = res["choices"][0]["message"]["content"]
    return json.loads(text), in_tok, out_tok


def _call_ollama(host: str, system_prompt: str, user_prompt: str) -> tuple[dict[str, Any], int, int]:
    model = os.environ.get("OLLAMA_MODEL", "llama3.2")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "format": "json",
        "stream": False,
    }
    res = _http_json(
        f"{host.rstrip('/')}/api/chat",
        payload,
        {"Content-Type": "application/json"},
    )
    in_tok = res.get("prompt_eval_count")
    out_tok = res.get("eval_count")
    if not isinstance(in_tok, int) or not isinstance(out_tok, int):
        raise RuntimeError("missing Ollama token counts; withholding")
    text = res["message"]["content"]
    return json.loads(text), in_tok, out_tok


def main() -> int:
    packet = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    system_prompt, user_prompt, q = _build_prompts(packet)
    cap = min(int(q["cap"]), HARD_TOKEN_CAP)

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    ollama_host = os.environ.get("OLLAMA_HOST", "").strip()

    if gemini_key:
        parsed, in_tok, out_tok = _call_gemini(gemini_key, system_prompt, user_prompt, cap)
    elif openai_key:
        parsed, in_tok, out_tok = _call_openai(openai_key, system_prompt, user_prompt, cap)
    elif ollama_host:
        parsed, in_tok, out_tok = _call_ollama(ollama_host, system_prompt, user_prompt)
    else:
        sys.stderr.write("No external LLM provider configured (GEMINI_API_KEY, OPENAI_API_KEY, or OLLAMA_HOST)\n")
        return 2

    if in_tok < 0 or out_tok < 0 or in_tok + out_tok > cap:
        sys.stderr.write(f"Token usage {in_tok}+{out_tok} exceeds cap {cap}; withholding\n")
        return 3

    reply = {
        "id": q["id"],
        "proposal": str(parsed.get("proposal", ""))[:800],
        "falsifier": str(parsed.get("falsifier", ""))[:800],
        "input": in_tok,
        "output": out_tok,
    }
    if not reply["proposal"] or not reply["falsifier"]:
        sys.stderr.write("Empty proposal or falsifier from provider\n")
        return 4

    encoded = json.dumps(reply, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_REPLY_BYTES:
        sys.stderr.write("Reply exceeds 4096 bytes\n")
        return 5
    sys.stdout.buffer.write(encoded + b"\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
