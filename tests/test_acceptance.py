from __future__ import annotations

import ast
import contextlib
import copy
import hashlib
import io
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from question_budget.config import MAX_FILE_BYTES, load_model, validate_model
from question_budget.engine import rank_questions
from question_budget.reports import render_csv, render_json, render_text


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
IMMUTABLE_HASHES = {
    "docs/SPEC.md": "e4e52fd5846ccc21282fcabc035b3f472237ee8b210212ecb0a858483e22275c",
    "docs/ACCEPTANCE.md": "3e6864b7f7cf4c723b93e9bb6fa6ed2adf84e5a1d202cefff60c943109052dc1",
    "examples/eight-causes.json": "a9ae0a22e7aa5d0b574bd90f5b1a0020710758de8464869ff022f5b3122ce8da",
    "examples/network.json": "b4834c88f592f7fd8385d5d208f6569b49a85f225a84f889ff2bca5e512a457d",
    "examples/requirements.json": "4fc166fe5158847723a8fff7b3b95199a261d97a479a547a070d749033199bcf",
    "examples/expected.json": "bfb041c335480aa93e5250984331afeecc0643f021a8cb2cba4150bea776de89",
    "examples/expected.csv": "909febf73f242b15ac047f7b64562caaebd871afc83dfd3bc6875fe38a8099e1",
}


def make_model(
    weights: tuple[int, ...] = (1, 1),
    question_maps: dict[str, tuple[int, ...]] | None = None,
    costs: dict[str, int] | None = None,
    labels: tuple[str, ...] | None = None,
) -> dict:
    ids = tuple(f"h{index + 1}" for index in range(len(weights)))
    questions = []
    for question_id, outcomes in (question_maps or {}).items():
        questions.append(
            {
                "id": question_id,
                "prompt": f"Prompt for {question_id}",
                "cost": (costs or {}).get(question_id, 1),
                "answers": {
                    hypothesis_id: f"o{outcomes[index]}"
                    for index, hypothesis_id in enumerate(ids)
                },
            }
        )
    return {
        "schema_version": 1,
        "id": "test-model",
        "title": "Test model",
        "hypotheses": [
            {
                "id": hypothesis_id,
                "label": labels[index] if labels else f"Hypothesis {index + 1}",
                "weight": weight,
            }
            for index, (hypothesis_id, weight) in enumerate(zip(ids, weights))
        ],
        "questions": questions,
    }


def oracle_entropy(weights: list[int]) -> float:
    total = sum(weights)
    if len(weights) <= 1:
        return 0.0
    return -sum(
        (weight / total) * math.log2(weight / total)
        for weight in weights
    )


def invoke_cli(arguments: list[str]) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    from question_budget.cli import main

    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        result = main(arguments)
    return result, stdout.getvalue(), stderr.getvalue()


class AcceptanceTests(unittest.TestCase):
    def test_a001_load_models_and_defensive_copy(self):
        for model_id in ("eight-causes", "network", "requirements"):
            loaded = load_model(EXAMPLES / f"{model_id}.json")
            source = json.loads((EXAMPLES / f"{model_id}.json").read_text(encoding="utf-8"))
            self.assertEqual(loaded, source)
            loaded["hypotheses"][0]["weight"] += 1
            self.assertEqual(load_model(EXAMPLES / f"{model_id}.json"), source)
        original = make_model()
        checked = validate_model(original)
        checked["hypotheses"][0]["label"] = "changed"
        self.assertEqual(original["hypotheses"][0]["label"], "Hypothesis 1")

    def test_a002_reject_top_level_keys_and_schema_version(self):
        valid = make_model()
        invalid = [
            [],
            {key: value for key, value in valid.items() if key != "title"},
            {**valid, "extra": 1},
            {**valid, "schema_version": 2},
            {**valid, "schema_version": True},
            {**valid, "schema_version": 1.0},
        ]
        for obj in invalid:
            with self.subTest(obj=obj):
                with self.assertRaises(ValueError):
                    validate_model(obj)

    def test_a003_reject_malformed_utf8_and_nonfinite_json(self):
        invalid = [b"{", b"\xff", b'{"value":NaN}', b'{"value":Infinity}']
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.json"
            for payload in invalid:
                path.write_bytes(payload)
                with self.subTest(payload=payload), self.assertRaises(ValueError):
                    load_model(path)

    def test_a004_accept_bom_and_chinese_labels(self):
        model = make_model(labels=("原因一", "原因二"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.json"
            path.write_bytes(b"\xef\xbb\xbf" + json.dumps(model, ensure_ascii=False).encode())
            self.assertEqual(load_model(path)["hypotheses"][0]["label"], "原因一")

    def test_a005_reject_duplicate_keys_at_every_depth(self):
        root_duplicate = (
            '{"schema_version":1,"schema_version":1,"id":"m","title":"M",'
            '"hypotheses":[],"questions":[]}'
        )
        nested_duplicate = (
            '{"schema_version":1,"id":"m","title":"M",'
            '"hypotheses":[{"id":"h1","label":"A","weight":1}],'
            '"questions":[{"id":"q","prompt":"Q","cost":1,'
            '"answers":{"h1":"yes","h1":"no"}}]}'
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.json"
            for text in (root_duplicate, nested_duplicate):
                path.write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    load_model(path)

    def test_a006_reject_invalid_ids(self):
        for invalid_id in ("", "Upper", "é", "a" * 41, "1abc", "with space"):
            model = make_model()
            model["id"] = invalid_id
            with self.subTest(invalid_id=invalid_id), self.assertRaises(ValueError):
                validate_model(model)
        model = make_model()
        model["questions"] = [
            {
                "id": "q",
                "prompt": "Prompt",
                "cost": 1,
                "answers": {"h1": "yes", "h2": "Bad"},
            }
        ]
        with self.assertRaises(ValueError):
            validate_model(model)

    def test_a007_reject_invalid_display_strings(self):
        invalid_values = ("", " \t ", "x" * 161, "bad\nline", "bad\x7f", "\ud800")
        for field in ("title",):
            for value in invalid_values:
                model = make_model()
                model[field] = value
                with self.subTest(field=field, value=repr(value)), self.assertRaises(ValueError):
                    validate_model(model)
        for nested_field in ("label", "prompt"):
            for value in invalid_values:
                model = make_model(question_maps={"q": (0, 1)})
                if nested_field == "label":
                    model["hypotheses"][0]["label"] = value
                else:
                    model["questions"][0]["prompt"] = value
                with self.subTest(field=nested_field, value=repr(value)), self.assertRaises(ValueError):
                    validate_model(model)

    def test_a008_hypothesis_bounds_and_uniqueness(self):
        model = make_model()
        model["hypotheses"] = []
        with self.assertRaises(ValueError):
            validate_model(model)
        model = make_model(tuple([1] * 65))
        with self.assertRaises(ValueError):
            validate_model(model)
        model = make_model()
        model["hypotheses"][1]["id"] = model["hypotheses"][0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicate hypothesis"):
            validate_model(model)

    def test_a009_reject_invalid_weights(self):
        for weight in (0, -1, 10001, True, 1.0, "1", None):
            model = make_model()
            model["hypotheses"][0]["weight"] = weight
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                validate_model(model)

    def test_a010_accept_maximum_model_size_and_reject_overflow(self):
        weights = tuple([1] * 64)
        ids = [f"h{index}" for index in range(64)]
        model = {
            "schema_version": 1,
            "id": "limits",
            "title": "Limits",
            "hypotheses": [
                {"id": hypothesis_id, "label": hypothesis_id, "weight": 1}
                for hypothesis_id in ids
            ],
            "questions": [
                {
                    "id": f"q{index}",
                    "prompt": f"Question {index}",
                    "cost": 1,
                    "answers": {hypothesis_id: "same" for hypothesis_id in ids},
                }
                for index in range(100)
            ],
        }
        self.assertEqual(len(validate_model(model)["hypotheses"]), len(weights))
        self.assertEqual(len(validate_model(model)["questions"]), 100)
        model["questions"].append(copy.deepcopy(model["questions"][0]))
        model["questions"][-1]["id"] = "q-extra"
        with self.assertRaises(ValueError):
            validate_model(model)

    def test_a011_accept_zero_and_constant_questions(self):
        no_questions = make_model()
        self.assertEqual(validate_model(no_questions)["questions"], [])
        constant = make_model(question_maps={"constant": (0, 0)})
        report = rank_questions(constant)
        self.assertEqual(report["questions"][0]["reason"], "no-information")
        self.assertIsNone(report["recommendation"])

    def test_a012_reject_duplicate_questions_and_invalid_costs(self):
        model = make_model(question_maps={"q1": (0, 1), "q2": (1, 0)})
        model["questions"][1]["id"] = "q1"
        with self.assertRaisesRegex(ValueError, "duplicate question"):
            validate_model(model)
        for cost in (0, -1, 10001, True, 1.0, "1", None):
            model = make_model(question_maps={"q": (0, 1)})
            model["questions"][0]["cost"] = cost
            with self.subTest(cost=cost), self.assertRaises(ValueError):
                validate_model(model)

    def test_a013_reject_question_keys_and_answer_mapping_mismatch(self):
        mutations = []
        model = make_model(question_maps={"q": (0, 1)})
        mutations.append({**model["questions"][0], "extra": 1})
        mutations.append({key: value for key, value in model["questions"][0].items() if key != "prompt"})
        for question in mutations:
            model = make_model()
            model["questions"] = [question]
            with self.assertRaises(ValueError):
                validate_model(model)
        for answers in (
            {"h1": "a"},
            {"h1": "a", "h2": "b", "h3": "extra"},
            {"h1": "a", "h2": "b", 3: "extra"},
        ):
            model = make_model(question_maps={"q": (0, 1)})
            model["questions"][0]["answers"] = answers
            with self.assertRaises(ValueError):
                validate_model(model)

    def test_a014_reject_invalid_and_excessive_answer_ids(self):
        model = make_model(question_maps={"q": (0, 1)})
        model["questions"][0]["answers"]["h1"] = "Upper"
        with self.assertRaises(ValueError):
            validate_model(model)
        ids = [f"h{index}" for index in range(17)]
        many = {
            "schema_version": 1,
            "id": "many",
            "title": "Many outcomes",
            "hypotheses": [
                {"id": hypothesis_id, "label": hypothesis_id, "weight": 1}
                for hypothesis_id in ids
            ],
            "questions": [
                {
                    "id": "q",
                    "prompt": "Q",
                    "cost": 1,
                    "answers": {
                        hypothesis_id: f"a{index}" for index, hypothesis_id in enumerate(ids)
                    },
                }
            ],
        }
        with self.assertRaises(ValueError):
            validate_model(many)

    def test_a015_reject_oversized_directory_and_deep_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            oversized = root / "oversized.json"
            oversized.write_bytes(b" " * (MAX_FILE_BYTES + 1))
            with self.assertRaisesRegex(ValueError, "exceeds"):
                load_model(oversized)
            with self.assertRaisesRegex(ValueError, "regular file"):
                load_model(root)
            deep = root / "deep.json"
            deep.write_text("[" * 1500 + "0" + "]" * 1500, encoding="utf-8")
            with self.assertRaises(ValueError):
                load_model(deep)

    def test_a016_equal_eight_hypotheses_have_three_bits(self):
        report = rank_questions(load_model(EXAMPLES / "eight-causes.json"))
        self.assertEqual(report["entropy"], "3.000000")

    def test_a017_singleton_is_resolved_with_zero_entropy(self):
        model = make_model(question_maps={"q": (0, 1)})
        report = rank_questions(model, [("q", "o0")])
        self.assertEqual(report["entropy"], "0.000000")
        self.assertEqual(report["status"], "resolved")

    def test_a018_unequal_binary_entropy_matches_independent_formula(self):
        report = rank_questions(make_model((1, 3)))
        self.assertAlmostEqual(float(report["entropy"]), oracle_entropy([1, 3]), places=6)

    def test_a019_equal_half_split_gain_and_expected_entropy(self):
        model = make_model((1,) * 8, {"half": (0, 0, 0, 0, 1, 1, 1, 1)})
        row = rank_questions(model)["questions"][0]
        self.assertEqual(row["gain"], "1.000000")
        self.assertEqual(row["expected_entropy"], "2.000000")

    def test_a020_singleton_split_gain_and_score(self):
        row = rank_questions(load_model(EXAMPLES / "eight-causes.json"))["questions"][0]
        self.assertEqual(row["id"], "single")
        self.assertEqual(row["gain"], "0.543564")
        self.assertEqual(row["score"], "0.543564")

    def test_a021_full_identification_gain_and_score(self):
        report = rank_questions(load_model(EXAMPLES / "eight-causes.json"))
        row = next(question for question in report["questions"] if question["id"] == "identify")
        self.assertEqual(row["gain"], "3.000000")
        self.assertEqual(row["score"], "0.375000")

    def test_a022_constant_question_is_uninformative(self):
        report = rank_questions(make_model((1, 1), {"constant": (0, 0)}))
        row = report["questions"][0]
        self.assertEqual(row["gain"], "0.000000")
        self.assertEqual(row["reason"], "no-information")
        self.assertFalse(row["eligible"])

    def test_a023_cost_aware_order_uses_score(self):
        report = rank_questions(load_model(EXAMPLES / "eight-causes.json"))
        self.assertEqual([row["id"] for row in report["questions"][:2]], ["single", "half"])
        self.assertGreater(float(next(row for row in report["questions"] if row["id"] == "half")["gain"]),
                           float(report["questions"][0]["gain"]))

    def test_a024_outcome_weights_probabilities_and_order(self):
        model = make_model((1, 3, 2), {"q": (1, 0, 1)})
        outcomes = rank_questions(model)["questions"][0]["outcomes"]
        self.assertEqual([row["answer"] for row in outcomes], ["o0", "o1"])
        self.assertEqual(outcomes[0]["weight"], 3)
        self.assertEqual(outcomes[0]["hypotheses"], ["h2"])
        self.assertEqual(outcomes[1]["weight"], 3)
        self.assertEqual(outcomes[1]["hypotheses"], ["h1", "h3"])
        self.assertEqual(outcomes[0]["probability"], "0.500000")

    def test_a025_question_order_does_not_affect_ranking(self):
        source = load_model(EXAMPLES / "eight-causes.json")
        reversed_model = copy.deepcopy(source)
        reversed_model["questions"].reverse()
        first = rank_questions(source)
        second = rank_questions(reversed_model)
        self.assertEqual(
            [(row["id"], row["score"]) for row in first["questions"]],
            [(row["id"], row["score"]) for row in second["questions"]],
        )

    def test_a026_equal_score_prefers_larger_gain(self):
        model = make_model(
            (1,) * 8,
            {"one-bit": (0, 0, 0, 0, 1, 1, 1, 1),
             "two-bit": (0, 0, 1, 1, 2, 2, 3, 3)},
            {"one-bit": 1, "two-bit": 2},
        )
        report = rank_questions(model)
        self.assertEqual(report["questions"][0]["id"], "two-bit")
        self.assertEqual(report["questions"][0]["score"], "1.000000")

    def test_a027_identical_gain_and_cost_tie_breaks_by_id(self):
        model = make_model((1,) * 4, {"zeta": (0, 0, 1, 1), "alpha": (0, 1, 0, 1)})
        report = rank_questions(model)
        self.assertEqual([row["id"] for row in report["questions"]], ["alpha", "zeta"])

    def test_a028_weighted_partition_uses_weights_not_counts(self):
        model = make_model((9, 1, 1), {"q": (0, 1, 1)})
        row = rank_questions(model)["questions"][0]
        self.assertEqual(row["outcomes"][0]["weight"], 9)
        self.assertEqual(row["outcomes"][1]["weight"], 2)
        self.assertEqual(row["gain"], "0.684038")

    def test_a029_golden_json_matches_exact_ordered_data(self):
        report = rank_questions(load_model(EXAMPLES / "eight-causes.json"))
        expected = json.loads((EXAMPLES / "expected.json").read_text(encoding="utf-8"))
        self.assertEqual(report, expected)
        self.assertEqual(list(report), list(expected))

    def test_a030_golden_csv_matches_exact_utf8_bytes(self):
        report = rank_questions(load_model(EXAMPLES / "eight-causes.json"))
        expected = (EXAMPLES / "expected.csv").read_bytes()
        self.assertEqual(render_csv(report).encode("utf-8"), expected)

    def test_a031_answer_single_yes_resolves_hypothesis(self):
        report = rank_questions(load_model(EXAMPLES / "eight-causes.json"), [("single", "yes")])
        self.assertEqual([item["id"] for item in report["hypotheses"]], ["h1"])
        self.assertEqual(report["spent"], 1)
        self.assertEqual(report["entropy"], "0.000000")
        self.assertEqual(report["status"], "resolved")

    def test_a032_answer_single_no_conditions_seven_hypotheses(self):
        report = rank_questions(load_model(EXAMPLES / "eight-causes.json"), [("single", "no")])
        self.assertEqual(len(report["hypotheses"]), 7)
        self.assertTrue(all(item["probability"] == "0.142857" for item in report["hypotheses"]))
        self.assertEqual(report["entropy"], "2.807355")

    def test_a033_replay_two_sequential_answers(self):
        report = rank_questions(
            load_model(EXAMPLES / "eight-causes.json"),
            [("single", "no"), ("half", "left")],
            budget=3,
        )
        self.assertEqual([item["id"] for item in report["hypotheses"]], ["h2", "h3", "h4"])
        self.assertEqual(report["spent"], 3)
        self.assertEqual([item["question"] for item in report["history"]], ["single", "half"])

    def test_a034_renormalize_unequal_weights(self):
        model = make_model((2, 3, 5), {"q": (0, 0, 1)})
        report = rank_questions(model, [("q", "o0")])
        self.assertEqual([row["probability"] for row in report["hypotheses"]], ["0.400000", "0.600000"])
        self.assertEqual(report["entropy"], "0.970951")

    def test_a035_exclude_answered_questions_and_keep_history_order(self):
        model = make_model((1, 1, 1), {"a": (0, 0, 1), "b": (0, 1, 1)})
        report = rank_questions(model, [("b", "o1"), ("a", "o0")])
        self.assertEqual([row["question"] for row in report["history"]], ["b", "a"])
        self.assertEqual(report["questions"], [])

    def test_a036_reject_unknown_repeated_and_contradictory_answers(self):
        model = make_model((1, 1), {"a": (0, 1), "b": (1, 0)})
        cases = [
            [("missing", "o0")],
            [("a", "unknown")],
            [("a", "o0"), ("a", "o0")],
            [("a", "o0"), ("b", "o0")],
        ]
        for history in cases:
            with self.subTest(history=history), self.assertRaises(ValueError):
                rank_questions(model, history)

    def test_a037_reject_malformed_history_pairs_and_fields(self):
        model = make_model(question_maps={"q": (0, 1)})
        for history in ("q=o0", [("q",)], [("q", "o0", "extra")], [(1, "o0")], [("q", None)]):
            with self.subTest(history=history), self.assertRaises(ValueError):
                rank_questions(model, history)
        for history in (None, {}, set()):
            with self.subTest(history=history), self.assertRaises(ValueError):
                rank_questions(model, history)

    def test_a038_answer_constant_question_and_charge_cost(self):
        model = make_model((1, 1), {"constant": (0, 0)}, {"constant": 4})
        report = rank_questions(model, [("constant", "o0")], budget=4)
        self.assertEqual(report["spent"], 4)
        self.assertEqual(report["remaining_budget"], 0)
        self.assertEqual(report["questions"], [])

    def test_a039_zero_budget_exhausts_informative_questions(self):
        report = rank_questions(make_model((1, 1), {"q": (0, 1)}), budget=0)
        self.assertEqual(report["status"], "budget-exhausted")
        self.assertIsNone(report["recommendation"])
        self.assertEqual(report["questions"][0]["reason"], "over-budget")

    def test_a040_exact_budget_cost_is_eligible(self):
        report = rank_questions(make_model((1, 1), {"q": (0, 1)}), budget=1)
        self.assertTrue(report["questions"][0]["eligible"])
        self.assertEqual(report["remaining_budget"], 1)

    def test_a041_over_budget_top_rank_does_not_become_recommendation(self):
        model = make_model(
            (1,) * 8,
            {
                "cheap": (0, 0, 0, 0, 1, 1, 1, 1),
                "expensive": (0, 0, 1, 1, 2, 2, 3, 3),
            },
            {"cheap": 1, "expensive": 2},
        )
        report = rank_questions(model, budget=1)
        self.assertEqual(report["questions"][0]["id"], "expensive")
        self.assertEqual(report["questions"][0]["reason"], "over-budget")
        self.assertEqual(report["recommendation"], "cheap")

    def test_a042_reject_invalid_budget_and_spent_over_budget(self):
        model = make_model((1, 1), {"q": (0, 1)}, {"q": 2})
        for budget in (-1, True, 1.0, "2", 1_000_001):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                rank_questions(model, budget=budget)
        with self.assertRaisesRegex(ValueError, "exceed"):
            rank_questions(model, [("q", "o0")], budget=1)

    def test_a043_unlimited_budget_keeps_spent_and_null_balance(self):
        report = rank_questions(
            make_model((1, 1), {"q": (0, 1)}, {"q": 3}), [("q", "o0")]
        )
        self.assertIsNone(report["budget"])
        self.assertIsNone(report["remaining_budget"])
        self.assertEqual(report["spent"], 3)

    def test_a044_no_questions_or_constant_questions_has_no_information(self):
        for model in (
            make_model(),
            make_model((1, 2), {"constant": (0, 0)}),
        ):
            report = rank_questions(model)
            self.assertEqual(report["status"], "no-informative-question")
            self.assertIsNone(report["recommendation"])

    def test_a045_resolved_precedes_budget_exhaustion(self):
        model = make_model((1, 1), {"resolve": (0, 1), "other": (1, 0)}, {"other": 10})
        report = rank_questions(model, [("resolve", "o0")], budget=1)
        self.assertEqual(report["status"], "resolved")
        self.assertIsNone(report["recommendation"])
        self.assertEqual(report["questions"][0]["reason"], "no-information")

    def test_a046_generated_gains_match_independent_outcome_entropy_oracle(self):
        rng = random.Random(460046)
        for case in range(180):
            count = rng.randint(2, 10)
            weights = [rng.randint(1, 100) for _ in range(count)]
            assignments = [rng.randrange(2, min(6, count) + 1) for _ in range(count)]
            if len(set(assignments)) == 1:
                assignments[-1] = (assignments[-1] + 1) % 6
            model = make_model(tuple(weights), {"q": tuple(assignments)})
            report = rank_questions(model)
            outcome_weights: dict[int, int] = {}
            for weight, answer in zip(weights, assignments):
                outcome_weights[answer] = outcome_weights.get(answer, 0) + weight
            expected_gain = oracle_entropy(list(outcome_weights.values()))
            actual_gain = float(report["questions"][0]["gain"])
            with self.subTest(case=case):
                self.assertAlmostEqual(actual_gain, expected_gain, delta=1e-6)

    def test_a047_generated_mass_entropy_and_gain_invariants(self):
        rng = random.Random(470047)
        for case in range(160):
            count = rng.randint(2, 12)
            weights = [rng.randint(1, 1000) for _ in range(count)]
            assignments = tuple(rng.randrange(4) for _ in range(count))
            model = make_model(tuple(weights), {"q": assignments})
            report = rank_questions(model)
            row = report["questions"][0]
            self.assertEqual(sum(outcome["weight"] for outcome in row["outcomes"]), sum(weights))
            self.assertGreaterEqual(float(report["entropy"]), 0)
            self.assertGreaterEqual(float(row["gain"]), 0)
            self.assertLessEqual(float(row["gain"]), float(report["entropy"]) + 1e-6)
            self.assertEqual(sum(item["weight"] for item in report["hypotheses"]), sum(weights))

    def test_a048_generated_history_keeps_designated_hypothesis(self):
        rng = random.Random(480048)
        for case in range(100):
            count = rng.randint(3, 12)
            weights = tuple(rng.randint(1, 20) for _ in range(count))
            hypothesis_ids = [f"h{index + 1}" for index in range(count)]
            question_maps: dict[str, tuple[int, ...]] = {}
            history = []
            true_index = rng.randrange(count)
            for qindex in range(rng.randint(1, min(5, count))):
                outcomes = tuple(rng.randrange(3) for _ in range(count))
                question_id = f"q{qindex}"
                question_maps[question_id] = outcomes
                history.append((question_id, f"o{outcomes[true_index]}"))
            report = rank_questions(make_model(weights, question_maps), history)
            self.assertIn(hypothesis_ids[true_index], [item["id"] for item in report["hypotheses"]])

    def test_a049_all_bundled_models_rank_and_condition(self):
        for model_id in ("eight-causes", "network", "requirements"):
            model = load_model(EXAMPLES / f"{model_id}.json")
            ranked = rank_questions(model)
            self.assertEqual(ranked["model"], model_id)
            if ranked["recommendation"] is not None:
                question = next(
                    item for item in model["questions"] if item["id"] == ranked["recommendation"]
                )
                answer = question["answers"][model["hypotheses"][0]["id"]]
                conditioned = rank_questions(model, [(question["id"], answer)])
                self.assertNotEqual(conditioned["history"], [])

    def test_a050_repeated_calls_and_renderers_are_pure(self):
        model = load_model(EXAMPLES / "eight-causes.json")
        history = [("single", "no")]
        model_copy = copy.deepcopy(model)
        history_copy = copy.deepcopy(history)
        first = rank_questions(model, history)
        first_copy = copy.deepcopy(first)
        renders = (render_text(first), render_json(first), render_csv(first))
        self.assertEqual((render_text(first), render_json(first), render_csv(first)), renders)
        self.assertEqual(rank_questions(model, history), first_copy)
        self.assertEqual(model, model_copy)
        self.assertEqual(history, history_copy)

    def test_a051_all_numeric_displays_have_six_places_and_canonical_zero(self):
        report = rank_questions(load_model(EXAMPLES / "eight-causes.json"))
        values = [report["entropy"]]
        values.extend(hypothesis["probability"] for hypothesis in report["hypotheses"])
        for question in report["questions"]:
            values.extend((question["expected_entropy"], question["gain"], question["score"]))
            for outcome in question["outcomes"]:
                values.extend((outcome["probability"], outcome["entropy"]))
        self.assertTrue(all(len(value.rsplit(".", 1)[1]) == 6 for value in values))
        self.assertNotIn("-0.000000", values)
        self.assertEqual(rank_questions(make_model((1,), {"q": (0,)}))["entropy"], "0.000000")

    def test_a052_cli_list_sorted_outside_repository_cwd(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = os.environ.copy()
            environment["PYTHONPATH"] = str(ROOT)
            result = subprocess.run(
                [sys.executable, "-m", "question_budget", "list"],
                cwd=directory,
                env=environment,
                capture_output=True,
                check=False,
                shell=False,
            )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.decode("utf-8"), "eight-causes\nnetwork\nrequirements\n")

    def test_a053_cli_builtin_and_explicit_path_default_to_text(self):
        code, stdout, stderr = invoke_cli(["rank", "network"])
        self.assertEqual(code, 0)
        self.assertIn("Fictional network troubleshooting", stdout)
        self.assertEqual(stderr, "")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.json"
            path.write_text(json.dumps(make_model()), encoding="utf-8")
            code, stdout, stderr = invoke_cli(["rank", str(path)])
        self.assertEqual((code, stderr), (0, ""))
        self.assertIn("Test model", stdout)

    def test_a054_cli_answers_budget_equal_api_report(self):
        arguments = [
            "rank",
            "eight-causes",
            "--budget",
            "03",
            "--answer",
            "single=no",
            "--answer",
            "half=left",
            "--format",
            "json",
        ]
        code, stdout, stderr = invoke_cli(arguments)
        expected = rank_questions(
            load_model(EXAMPLES / "eight-causes.json"),
            [("single", "no"), ("half", "left")],
            budget=3,
        )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(stdout), expected)
        self.assertEqual(stderr, "")

    def test_a055_invalid_cli_arguments_exit_two_without_stdout(self):
        cases = [
            ["unknown"],
            ["rank"],
            ["rank", "network", "--format", "xml"],
            ["rank", "network", "--budget", "+1"],
            ["rank", "network", "--budget", "١"],
            ["rank", "network", "--unknown"],
        ]
        for arguments in cases:
            code, stdout, stderr = invoke_cli(arguments)
            with self.subTest(arguments=arguments):
                self.assertEqual(code, 2)
                self.assertEqual(stdout, "")
                self.assertTrue(stderr)

    def test_a056_inconsistent_answer_and_invalid_model_have_no_traceback(self):
        model = make_model((1, 1), {"first": (0, 1), "second": (1, 0)})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.json"
            path.write_text(json.dumps(model), encoding="utf-8")
            code, stdout, stderr = invoke_cli(
                ["rank", str(path), "--answer", "first=o0", "--answer", "second=o0"]
            )
            self.assertEqual((code, stdout), (2, ""))
            self.assertNotIn("Traceback", stderr)
            path.write_text("{", encoding="utf-8")
            code, stdout, stderr = invoke_cli(["rank", str(path)])
        self.assertEqual((code, stdout), (2, ""))
        self.assertNotIn("Traceback", stderr)

    def test_a057_cli_help_and_valid_nonready_exit_codes(self):
        for arguments in (["--help"], ["list", "--help"], ["rank", "--help"]):
            code, stdout, stderr = invoke_cli(arguments)
            self.assertEqual(code, 0)
            self.assertTrue(stdout)
            self.assertEqual(stderr, "")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "constant.json"
            path.write_text(json.dumps(make_model((1, 1), {"constant": (0, 0)})))
            code, stdout, stderr = invoke_cli(["rank", str(path)])
        self.assertEqual(code, 0)
        self.assertIn("no-informative-question", stdout)
        self.assertEqual(stderr, "")

    def test_a058_json_preserves_unicode_schema_and_omits_machine_fields(self):
        model = make_model(labels=("原因甲", "原因乙"), question_maps={"q": (0, 1)})
        model["questions"][0]["prompt"] = "哪个原因？"
        text = render_json(rank_questions(model))
        self.assertIn("原因甲", text)
        self.assertIn("哪个原因？", text)
        parsed = json.loads(text)
        self.assertEqual(parsed["schema_version"], 1)
        self.assertNotIn("timestamp", parsed)
        self.assertNotIn("path", parsed)
        self.assertNotIn("environment", parsed)

    def test_a059_csv_quotes_and_defuses_formula_prompt(self):
        model = make_model((1, 1), {"q": (0, 1)})
        model["questions"][0]["prompt"] = '  +SUM(1, "2")'
        report = rank_questions(model)
        csv_text = render_csv(report)
        self.assertIn('"\'  +SUM(1, ""2"")"', csv_text)
        self.assertEqual(report["questions"][0]["prompt"], '  +SUM(1, "2")')
        self.assertEqual(json.loads(render_json(report))["questions"][0]["prompt"], '  +SUM(1, "2")')
        self.assertIn('  +SUM(1, "2")', render_text(report))

    def test_a060_csv_without_questions_is_header_only_lf(self):
        report = rank_questions(make_model())
        self.assertEqual(
            render_csv(report),
            "id,prompt,cost,expected_entropy,gain,score,eligible,reason\n",
        )
        self.assertNotIn("\r", render_csv(report))

    def test_a061_text_has_candidates_outcomes_status_and_disclaimer(self):
        report = rank_questions(load_model(EXAMPLES / "eight-causes.json"))
        text = render_text(report)
        self.assertIn("Status: ready", text)
        self.assertIn("single", text)
        self.assertIn("yes: probability", text)
        self.assertIn("[RECOMMENDED]", text)
        self.assertIn(
            "Conditional on the supplied deterministic model; greedy one-step ranking is not globally optimal.",
            text,
        )

    def test_a062_renderers_and_cli_use_utf8_lf_with_one_final_newline(self):
        model = make_model(labels=("原因", "原因二"), question_maps={"q": (0, 1)})
        report = rank_questions(model)
        for rendered in (render_text(report), render_json(report), render_csv(report)):
            self.assertTrue(rendered.endswith("\n"))
            self.assertFalse(rendered.endswith("\n\n"))
            self.assertNotIn("\r", rendered)
            rendered.encode("utf-8")
        code, stdout, _ = invoke_cli(["rank", "network", "--format", "json"])
        self.assertEqual(code, 0)
        self.assertTrue(stdout.endswith("\n"))
        self.assertNotIn("\r", stdout)

    def test_a063_untrusted_input_is_data_imports_are_silent_and_no_runtime_execution(self):
        model = make_model(labels=("__import__('os').system('x')", "ordinary"))
        report = rank_questions(model)
        self.assertEqual(report["hypotheses"][0]["label"], "__import__('os').system('x')")
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(ROOT)
        imported = subprocess.run(
            [sys.executable, "-c", "import question_budget"],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            check=False,
            shell=False,
        )
        self.assertEqual(imported.returncode, 0)
        self.assertEqual(imported.stdout, b"")
        self.assertEqual(imported.stderr, b"")
        forbidden_imports = {"subprocess", "socket", "urllib", "http", "requests"}
        for path in (ROOT / "question_budget").glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self.assertFalse(any(alias.name.split(".")[0] in forbidden_imports for alias in node.names))
                elif isinstance(node, ast.ImportFrom):
                    self.assertNotIn((node.module or "").split(".")[0], forbidden_imports)
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotIn(node.func.id, {"eval", "exec", "compile"})

    def test_a064_immutable_files_match_embedded_sha256(self):
        for relative_path, expected in IMMUTABLE_HASHES.items():
            actual = hashlib.sha256((ROOT / relative_path).read_bytes()).hexdigest()
            with self.subTest(path=relative_path):
                self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
