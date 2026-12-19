"""Reference document editor host preserving UTF-8 bytes and trailing newlines.

Independent of MantleOS: exposes native create, append, save, read, and status
operations along with a clean in-process registry for reversible nerve attachment.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


class EditorHost:
    """Simple document editor supporting buffered drafts and atomic-ish saves."""

    def __init__(self, workspace: Path | str) -> None:
        self.workspace = Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.buffers: dict[str, str] = {}
        self.commands: dict[str, Any] = {
            "create": self.create_doc,
            "append": self.append_doc,
            "save": self.save_doc,
            "read": self.read_doc,
        }

    def create_doc(self, name: str, content: str = "") -> str:
        self.buffers[name] = content
        return name

    def append_doc(self, name: str, suffix: str) -> str:
        self.buffers[name] = self.buffers.get(name, "") + suffix
        return self.buffers[name]

    def save_doc(
        self,
        name: str,
        *,
        cancel: bool = False,
        fail_save: bool = False,
        text: str | None = None,
    ) -> dict[str, Any]:
        if text is not None:
            self.buffers[name] = text
        if cancel:
            return {"status": "cancelled", "path": str(self.workspace / name), "bytes": 0}
        if fail_save:
            raise OSError(f"Simulated native save failure for {name}")
        target = self.workspace / name
        target.parent.mkdir(parents=True, exist_ok=True)
        body = self.buffers.get(name, "")
        target.write_text(body, encoding="utf-8", newline="")
        return {
            "status": "saved",
            "path": str(target),
            "bytes": len(body.encode("utf-8")),
        }

    def read_doc(self, name: str) -> str:
        target = self.workspace / name
        return target.read_text(encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="editor-host", description="Reference UTF-8 document editor")
    parser.add_argument("--workspace", default="docs", help="Document directory")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_save = sub.add_parser("save", help="Save text directly to a document without altering newlines")
    p_save.add_argument("name")
    p_save.add_argument("--text", default="")
    p_save.add_argument("--cancel", action="store_true")
    p_save.add_argument("--fail-save", action="store_true")

    p_append = sub.add_parser("append", help="Append text to an existing document")
    p_append.add_argument("name")
    p_append.add_argument("--text", required=True)

    p_read = sub.add_parser("read", help="Read saved document contents")
    p_read.add_argument("name")

    sub.add_parser("status", help="List saved documents")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    host = EditorHost(args.workspace)

    if args.subcommand == "save":
        try:
            res = host.save_doc(
                args.name,
                cancel=args.cancel,
                fail_save=args.fail_save,
                text=args.text,
            )
            print(json.dumps(res, ensure_ascii=False))
            return 0
        except OSError as exc:
            print(json.dumps({"status": "error", "error": str(exc)}))
            return 2

    if args.subcommand == "append":
        target = host.workspace / args.name
        existing = target.read_text(encoding="utf-8") if target.is_file() else ""
        host.buffers[args.name] = existing + args.text
        res = host.save_doc(args.name)
        print(json.dumps(res, ensure_ascii=False))
        return 0

    if args.subcommand == "read":
        target = host.workspace / args.name
        if not target.is_file():
            print(json.dumps({"status": "missing", "name": args.name}))
            return 1
        print(json.dumps({"status": "ok", "name": args.name, "text": host.read_doc(args.name)}, ensure_ascii=False))
        return 0

    if args.subcommand == "status":
        files = sorted(p.name for p in host.workspace.iterdir() if p.is_file())
        print(json.dumps({"workspace": str(host.workspace), "files": files}))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
