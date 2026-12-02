"""Pure deterministic renderers for Question Budget reports."""

from __future__ import annotations

import csv
import io
import json
from typing import Any


_CSV_HEADER = [
    "id",
    "prompt",
    "cost",
    "expected_entropy",
    "gain",
    "score",
    "eligible",
    "reason",
]
_DISCLAIMER = (
    "Conditional on the supplied deterministic model; greedy one-step ranking is not globally optimal."
)


def render_json(report: dict[str, Any]) -> str:
    return json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def render_csv(report: dict[str, Any]) -> str:
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(_CSV_HEADER)
    for question in report["questions"]:
        prompt = question["prompt"]
        first_visible = prompt.lstrip()[:1]
        if first_visible in {"=", "+", "-", "@"}:
            prompt = "'" + prompt
        writer.writerow(
            [
                question["id"],
                prompt,
                question["cost"],
                question["expected_entropy"],
                question["gain"],
                question["score"],
                "true" if question["eligible"] else "false",
                question["reason"],
            ]
        )
    return output.getvalue()


def render_text(report: dict[str, Any]) -> str:
    lines = [
        f"{report['title']} ({report['model']})",
        f"Status: {report['status']}",
    ]
    budget = "unlimited" if report["budget"] is None else str(report["budget"])
    remaining = (
        "unlimited" if report["remaining_budget"] is None else str(report["remaining_budget"])
    )
    lines.extend(
        [
            f"Budget: {budget}; spent: {report['spent']}; remaining: {remaining}",
            f"Entropy: {report['entropy']} bits",
            "History:",
        ]
    )
    if report["history"]:
        lines.extend(
            f"  {item['question']} = {item['answer']} (cost {item['cost']})"
            for item in report["history"]
        )
    else:
        lines.append("  (none)")
    lines.append("Surviving hypotheses (prior weights and conditional probabilities):")
    lines.extend(
        f"  {hypothesis['id']}: {hypothesis['label']} "
        f"(weight {hypothesis['weight']}, probability {hypothesis['probability']})"
        for hypothesis in report["hypotheses"]
    )
    lines.append("Questions:")
    for question in report["questions"]:
        marker = " [RECOMMENDED]" if question["id"] == report["recommendation"] else ""
        lines.append(
            f"  {question['id']}: {question['prompt']}{marker}; "
            f"gain {question['gain']} bits; score {question['score']}; "
            f"cost {question['cost']}; {question['reason']}"
        )
        for outcome in question["outcomes"]:
            lines.append(
                f"    {outcome['answer']}: probability {outcome['probability']}; "
                f"hypotheses {', '.join(outcome['hypotheses'])}"
            )
    if report["recommendation"] is None:
        lines.append("Recommendation: none")
    else:
        lines.append(f"Recommendation: {report['recommendation']}")
    lines.append(_DISCLAIMER)
    return "\n".join(lines) + "\n"
