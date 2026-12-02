"""Command-line interface for Question Budget."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Sequence

from .config import load_model
from .engine import rank_questions
from .reports import render_csv, render_json, render_text


_BUNDLED_IDS = ("eight-causes", "network", "requirements")
_BUDGET = re.compile(r"[0-9]+\Z", re.ASCII)


def _budget_value(value: str) -> int:
    if _BUDGET.fullmatch(value) is None:
        raise argparse.ArgumentTypeError("budget must be an ASCII decimal integer")
    parsed = int(value)
    if parsed > 1_000_000:
        raise argparse.ArgumentTypeError("budget must be from 0 to 1000000")
    return parsed


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="question-budget", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="list bundled model ids", allow_abbrev=False)
    rank = commands.add_parser("rank", help="rank questions for a model", allow_abbrev=False)
    rank.add_argument("model", help="bundled model id or JSON file path")
    rank.add_argument("--budget", type=_budget_value)
    rank.add_argument("--answer", action="append", default=[], metavar="QUESTION=ANSWER")
    rank.add_argument("--format", choices=("text", "json", "csv"), default="text")
    return parser


def _write_stdout(text: str) -> None:
    binary = getattr(sys.stdout, "buffer", None)
    if binary is not None:
        binary.write(text.encode("utf-8"))
    else:
        sys.stdout.write(text)


def _write_stderr(text: str) -> None:
    binary = getattr(sys.stderr, "buffer", None)
    if binary is not None:
        binary.write(text.encode("utf-8"))
    else:
        sys.stderr.write(text)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        return int(error.code)

    try:
        if args.command == "list":
            _write_stdout("".join(f"{model_id}\n" for model_id in sorted(_BUNDLED_IDS)))
            return 0

        model_argument = args.model
        if model_argument in _BUNDLED_IDS:
            model_path = Path(__file__).resolve().parent.parent / "examples" / f"{model_argument}.json"
        else:
            model_path = Path(model_argument)
        model = load_model(model_path)
        history: list[tuple[str, str]] = []
        for answer in args.answer:
            if "=" not in answer:
                raise ValueError("each --answer must be QUESTION=ANSWER")
            history.append(tuple(answer.split("=", 1)))
        report = rank_questions(model, history, args.budget)
        renderer = {
            "text": render_text,
            "json": render_json,
            "csv": render_csv,
        }[args.format]
        _write_stdout(renderer(report))
        return 0
    except (OSError, UnicodeError, ValueError) as error:
        _write_stderr(f"question-budget: {error}\n")
        return 2
