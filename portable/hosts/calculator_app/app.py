"""Reference calculator host with an opaque operation registry and text Face.

Completely independent of MantleOS: knows nothing about Heart.py or obligations.
Exposes both an importable CalculatorHost registry and a CLI interface.
"""
from __future__ import annotations

import argparse
import json
from operator import add, mul
from pathlib import Path
from typing import Callable


class CalculatorHost:
    """Native calculator with an opaque command registry and JSON Face receiver."""

    def __init__(self, face_path: Path | str, op_name: str = "op_alpha") -> None:
        self.face_path = Path(face_path)
        self.op_name = op_name
        self.commands: dict[str, Callable[[int, int], int]] = {op_name: add}
        self.frame = 0

    def invoke(
        self,
        name: str,
        a: int,
        b: int,
        *,
        display_error: int = 0,
        refresh: bool = True,
        corrupt_face: bool = False,
    ) -> int:
        if name not in self.commands:
            raise KeyError(f"Unknown command: {name}")
        self.frame += 1
        result = self.commands[name](a, b)
        if corrupt_face:
            self.face_path.parent.mkdir(parents=True, exist_ok=True)
            self.face_path.write_text("{corrupt-face", encoding="utf-8")
        elif refresh:
            self.face_path.parent.mkdir(parents=True, exist_ok=True)
            self.face_path.write_text(
                json.dumps([self.frame, result + display_error]),
                encoding="utf-8",
            )
        return result

    def clear(self) -> int:
        self.frame += 1
        self.face_path.parent.mkdir(parents=True, exist_ok=True)
        self.face_path.write_text(json.dumps([self.frame, 0]), encoding="utf-8")
        return 0

    def status(self) -> dict[str, object]:
        face_val = None
        if self.face_path.is_file():
            try:
                face_val = json.loads(self.face_path.read_text(encoding="utf-8"))
            except ValueError:
                face_val = "unreadable"
        return {
            "frame": self.frame,
            "commands": sorted(self.commands),
            "face": face_val,
        }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="calc-host", description="Reference calculator host")
    parser.add_argument("--face", default="face.json", help="Path to text Face JSON file")
    parser.add_argument("--op-name", default="op_alpha", help="Opaque operation name")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    run_p = sub.add_parser("run", help="Execute opaque binary integer operation")
    run_p.add_argument("a", type=int)
    run_p.add_argument("b", type=int)
    run_p.add_argument("--stale", action="store_true", help="Skip refreshing Face")
    run_p.add_argument("--display-offset", type=int, default=0, help="Inject Face offset")
    run_p.add_argument("--break-host", action="store_true", help="Switch native op to mul")

    clr_p = sub.add_parser("clear", help="Reset Face display to zero")
    clr_p.add_argument("--quiet", action="store_true")

    sub.add_parser("status", help="Inspect current Face and registered commands")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    face_path = Path(args.face)
    state_path = face_path.with_suffix(".state.json")

    host = CalculatorHost(face_path, op_name=args.op_name)
    if state_path.is_file():
        try:
            saved = json.loads(state_path.read_text(encoding="utf-8"))
            host.frame = int(saved.get("frame", 0))
        except (ValueError, TypeError):
            pass

    if args.subcommand == "run":
        if args.break_host:
            host.commands[args.op_name] = mul
        val = host.invoke(
            args.op_name,
            args.a,
            args.b,
            display_error=args.display_offset,
            refresh=not args.stale,
        )
        state_path.write_text(json.dumps({"frame": host.frame}), encoding="utf-8")
        print(json.dumps({"op": args.op_name, "frame": host.frame, "result": val}))
        return 0
    if args.subcommand == "clear":
        host.clear()
        state_path.write_text(json.dumps({"frame": host.frame}), encoding="utf-8")
        if not args.quiet:
            print(json.dumps({"frame": host.frame, "result": 0}))
        return 0
    if args.subcommand == "status":
        print(json.dumps(host.status()))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
