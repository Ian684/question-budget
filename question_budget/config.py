"""Strict loading and validation for Question Budget models."""

from __future__ import annotations

import json
import re
import stat
from pathlib import Path
from typing import Any


MAX_FILE_BYTES = 256 * 1024
_ID_PATTERN = re.compile(r"[a-z][a-z0-9-]{0,39}\Z", re.ASCII)
_ROOT_KEYS = {"schema_version", "id", "title", "hypotheses", "questions"}
_HYPOTHESIS_KEYS = {"id", "label", "weight"}
_QUESTION_KEYS = {"id", "prompt", "cost", "answers"}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"invalid JSON numeric constant: {value}")


def _keys(value: Any, expected: set[str], context: str) -> None:
    if not isinstance(value, dict):
        raise ValueError(f"{context} must be an object")
    actual = set(value)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected, key=str)
        details = []
        if missing:
            details.append(f"missing keys: {', '.join(missing)}")
        if extra:
            details.append(f"unknown keys: {', '.join(map(str, extra))}")
        raise ValueError(f"{context} has invalid keys ({'; '.join(details)})")


def _identifier(value: Any, context: str) -> str:
    if not isinstance(value, str) or _ID_PATTERN.fullmatch(value) is None:
        raise ValueError(f"{context} must match [a-z][a-z0-9-]{{0,39}}")
    return value


def _display_string(value: Any, context: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{context} must be a string")
    if not 1 <= len(value) <= 160 or not value.strip():
        raise ValueError(f"{context} must contain 1 to 160 non-whitespace characters")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"{context} must not contain ASCII control characters")
    if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
        raise ValueError(f"{context} must not contain unpaired surrogates")
    return value


def _integer(value: Any, minimum: int, maximum: int, context: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ValueError(f"{context} must be an integer from {minimum} to {maximum}")
    return value


def validate_model(obj: Any) -> dict[str, Any]:
    """Validate a model and return a defensive copy in canonical key order."""
    _keys(obj, _ROOT_KEYS, "model")
    _integer(obj["schema_version"], 1, 1, "schema_version")
    model_id = _identifier(obj["id"], "model id")
    title = _display_string(obj["title"], "title")

    hypotheses = obj["hypotheses"]
    if not isinstance(hypotheses, list) or not 1 <= len(hypotheses) <= 64:
        raise ValueError("hypotheses must be a list containing 1 to 64 items")
    checked_hypotheses: list[dict[str, Any]] = []
    hypothesis_ids: list[str] = []
    for index, hypothesis in enumerate(hypotheses):
        context = f"hypotheses[{index}]"
        _keys(hypothesis, _HYPOTHESIS_KEYS, context)
        hypothesis_id = _identifier(hypothesis["id"], f"{context}.id")
        if hypothesis_id in hypothesis_ids:
            raise ValueError(f"duplicate hypothesis id: {hypothesis_id}")
        hypothesis_ids.append(hypothesis_id)
        checked_hypotheses.append(
            {
                "id": hypothesis_id,
                "label": _display_string(hypothesis["label"], f"{context}.label"),
                "weight": _integer(hypothesis["weight"], 1, 10000, f"{context}.weight"),
            }
        )

    questions = obj["questions"]
    if not isinstance(questions, list) or len(questions) > 100:
        raise ValueError("questions must be a list containing 0 to 100 items")
    checked_questions: list[dict[str, Any]] = []
    question_ids: set[str] = set()
    expected_answers = set(hypothesis_ids)
    for index, question in enumerate(questions):
        context = f"questions[{index}]"
        _keys(question, _QUESTION_KEYS, context)
        question_id = _identifier(question["id"], f"{context}.id")
        if question_id in question_ids:
            raise ValueError(f"duplicate question id: {question_id}")
        question_ids.add(question_id)
        answers = question["answers"]
        if not isinstance(answers, dict):
            raise ValueError(f"{context}.answers must be an object")
        if any(not isinstance(key, str) for key in answers):
            raise ValueError(f"{context}.answers keys must be hypothesis ids")
        answer_hypotheses = set(answers)
        if answer_hypotheses != expected_answers:
            missing = sorted(expected_answers - answer_hypotheses)
            extra = sorted(answer_hypotheses - expected_answers)
            raise ValueError(
                f"{context}.answers must map every hypothesis exactly once "
                f"(missing: {missing}; extra: {extra})"
            )
        checked_answers: dict[str, str] = {}
        for hypothesis_id in hypothesis_ids:
            checked_answers[hypothesis_id] = _identifier(
                answers[hypothesis_id], f"{context}.answers[{hypothesis_id!r}]"
            )
        if not 1 <= len(set(checked_answers.values())) <= 16:
            raise ValueError(f"{context}.answers must contain 1 to 16 distinct answer ids")
        checked_questions.append(
            {
                "id": question_id,
                "prompt": _display_string(question["prompt"], f"{context}.prompt"),
                "cost": _integer(question["cost"], 1, 10000, f"{context}.cost"),
                "answers": checked_answers,
            }
        )

    return {
        "schema_version": 1,
        "id": model_id,
        "title": title,
        "hypotheses": checked_hypotheses,
        "questions": checked_questions,
    }


def load_model(path: str | Path) -> dict[str, Any]:
    """Load strict UTF-8 JSON from a regular file no larger than 256 KiB."""
    model_path = Path(path)
    try:
        file_stat = model_path.stat()
    except OSError:
        raise
    if not stat.S_ISREG(file_stat.st_mode):
        raise ValueError("model path must be a regular file")
    with model_path.open("rb") as model_file:
        raw = model_file.read(MAX_FILE_BYTES + 1)
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError(f"model file exceeds {MAX_FILE_BYTES} bytes")
    try:
        text = raw.decode("utf-8-sig")
        parsed = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError(f"invalid model JSON: {error}") from error
    return validate_model(parsed)
