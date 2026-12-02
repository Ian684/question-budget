"""Deterministic weighted conditioning and information-gain ranking."""

from __future__ import annotations

import math
from typing import Any, Iterable

from .config import validate_model


def _entropy(weights: Iterable[tuple[str, int]]) -> float:
    ordered = sorted(weights, key=lambda item: item[0])
    total = sum(weight for _, weight in ordered)
    if len(ordered) <= 1:
        return 0.0
    return math.fsum(
        -(weight / total) * math.log2(weight / total)
        for _, weight in ordered
    )


def _number(value: float) -> str:
    rendered = format(value, ".6f")
    return "0.000000" if rendered == "-0.000000" else rendered


def _rank_key(value: float) -> float:
    return round(value, 12)


def rank_questions(
    model: Any,
    history: Iterable[tuple[str, str]] = (),
    budget: int | None = None,
) -> dict[str, Any]:
    """Replay answers and rank remaining questions without mutating inputs."""
    checked_model = validate_model(model)
    if budget is not None and (
        isinstance(budget, bool) or not isinstance(budget, int) or not 0 <= budget <= 1_000_000
    ):
        raise ValueError("budget must be an integer from 0 to 1000000, or None")
    if not isinstance(history, (list, tuple)):
        raise ValueError("history must be a list or tuple")

    questions_by_id = {question["id"]: question for question in checked_model["questions"]}
    hypotheses = checked_model["hypotheses"]
    active = {hypothesis["id"] for hypothesis in hypotheses}
    history_rows: list[dict[str, Any]] = []
    answered: set[str] = set()
    spent = 0
    for index, pair in enumerate(history):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError(f"history[{index}] must be a pair of question and answer ids")
        question_id, answer_id = pair
        if not isinstance(question_id, str) or not isinstance(answer_id, str):
            raise ValueError(f"history[{index}] question and answer ids must be strings")
        question = questions_by_id.get(question_id)
        if question is None:
            raise ValueError(f"unknown question id: {question_id}")
        if question_id in answered:
            raise ValueError(f"question answered more than once: {question_id}")
        if answer_id not in set(question["answers"].values()):
            raise ValueError(f"unknown answer {answer_id!r} for question {question_id!r}")
        next_active = {
            hypothesis_id
            for hypothesis_id in active
            if question["answers"][hypothesis_id] == answer_id
        }
        if not next_active:
            raise ValueError(f"answer {answer_id!r} contradicts the preceding answers")
        active = next_active
        answered.add(question_id)
        spent += question["cost"]
        history_rows.append(
            {"question": question_id, "answer": answer_id, "cost": question["cost"]}
        )
    if budget is not None and spent > budget:
        raise ValueError("answered question costs exceed the total budget")

    surviving = [hypothesis for hypothesis in hypotheses if hypothesis["id"] in active]
    weights = [(hypothesis["id"], hypothesis["weight"]) for hypothesis in surviving]
    total_weight = sum(weight for _, weight in weights)
    prior_entropy = _entropy(weights)
    remaining = None if budget is None else budget - spent
    report_questions: list[dict[str, Any]] = []

    for question in checked_model["questions"]:
        if question["id"] in answered:
            continue
        buckets: dict[str, list[dict[str, Any]]] = {}
        for hypothesis in surviving:
            outcome = question["answers"][hypothesis["id"]]
            buckets.setdefault(outcome, []).append(hypothesis)

        outcome_rows: list[dict[str, Any]] = []
        expected_terms: list[float] = []
        for answer in sorted(buckets):
            bucket = buckets[answer]
            bucket_weight = sum(hypothesis["weight"] for hypothesis in bucket)
            bucket_entropy = _entropy(
                (hypothesis["id"], hypothesis["weight"]) for hypothesis in bucket
            )
            probability = bucket_weight / total_weight
            expected_terms.append(probability * bucket_entropy)
            outcome_rows.append(
                {
                    "answer": answer,
                    "weight": bucket_weight,
                    "probability": _number(probability),
                    "entropy": _number(bucket_entropy),
                    "hypotheses": [hypothesis["id"] for hypothesis in bucket],
                }
            )

        expected_entropy = math.fsum(expected_terms)
        raw_gain = prior_entropy - expected_entropy
        if raw_gain < -1e-10 or raw_gain > prior_entropy + 1e-10:
            raise RuntimeError("information gain exceeded numerical bounds")
        gain = min(prior_entropy, max(0.0, raw_gain))
        if prior_entropy == 0.0 or len(buckets) == 1:
            gain = 0.0
            expected_entropy = prior_entropy
        score = gain / question["cost"]
        informative = _rank_key(gain) > 0
        if not informative:
            reason = "no-information"
        elif remaining is not None and question["cost"] > remaining:
            reason = "over-budget"
        else:
            reason = "eligible"
        report_questions.append(
            {
                "id": question["id"],
                "prompt": question["prompt"],
                "cost": question["cost"],
                "expected_entropy": _number(expected_entropy),
                "gain": _number(gain),
                "score": _number(score),
                "eligible": reason == "eligible",
                "reason": reason,
                "outcomes": outcome_rows,
                "_sort_score": _rank_key(score),
                "_sort_gain": _rank_key(gain),
            }
        )

    report_questions.sort(
        key=lambda row: (
            -row["_sort_score"],
            -row["_sort_gain"],
            row["cost"],
            row["id"],
        )
    )
    for row in report_questions:
        del row["_sort_score"]
        del row["_sort_gain"]

    if len(surviving) == 1:
        status = "resolved"
    elif any(question["eligible"] for question in report_questions):
        status = "ready"
    elif any(question["reason"] == "over-budget" for question in report_questions):
        status = "budget-exhausted"
    else:
        status = "no-informative-question"
    recommendation = next(
        (question["id"] for question in report_questions if question["eligible"]), None
    )

    return {
        "schema_version": 1,
        "model": checked_model["id"],
        "title": checked_model["title"],
        "budget": budget,
        "spent": spent,
        "remaining_budget": remaining,
        "history": history_rows,
        "hypotheses": [
            {
                "id": hypothesis["id"],
                "label": hypothesis["label"],
                "weight": hypothesis["weight"],
                "probability": _number(hypothesis["weight"] / total_weight),
            }
            for hypothesis in surviving
        ],
        "entropy": _number(prior_entropy),
        "status": status,
        "recommendation": recommendation,
        "questions": report_questions,
    }
