# Implementation report — Question Budget v0.1.0

## Delivered

The package implements strict bounded JSON input validation, weighted entropy,
deterministic outcome partitions, cost-aware greedy ranking, sequential answer
conditioning, contradiction and budget checks, and pure Text/JSON/CSV renderers.
The CLI supports the three bundled fictional models and explicit JSON paths.
No runtime dependencies or network, shell, dynamic execution, or hidden state
were added.

The normative specification, acceptance list, bundled model inputs, and golden
JSON/CSV files were not edited. Their original SHA-256 values match the values
recorded in `AGENTS.md`:

| Immutable file | SHA-256 |
| --- | --- |
| `docs/SPEC.md` | `e4e52fd5846ccc21282fcabc035b3f472237ee8b210212ecb0a858483e22275c` |
| `docs/ACCEPTANCE.md` | `3e6864b7f7cf4c723b93e9bb6fa6ed2adf84e5a1d202cefff60c943109052dc1` |
| `examples/eight-causes.json` | `a9ae0a22e7aa5d0b574bd90f5b1a0020710758de8464869ff022f5b3122ce8da` |
| `examples/network.json` | `b4834c88f592f7fd8385d5d208f6569b49a85f225a84f889ff2bca5e512a457d` |
| `examples/requirements.json` | `4fc166fe5158847723a8fff7b3b95199a261d97a479a547a070d749033199bcf` |
| `examples/expected.json` | `bfb041c335480aa93e5250984331afeecc0643f021a8cb2cba4150bea776de89` |
| `examples/expected.csv` | `909febf73f242b15ac047f7b64562caaebd871afc83dfd3bc6875fe38a8099e1` |

## Acceptance-test mapping

Each acceptance ID has one executable `unittest` method in
`tests/test_acceptance.py`.

| ID | Test method |
| --- | --- |
| A001 | `test_a001_load_models_and_defensive_copy` |
| A002 | `test_a002_reject_top_level_keys_and_schema_version` |
| A003 | `test_a003_reject_malformed_utf8_and_nonfinite_json` |
| A004 | `test_a004_accept_bom_and_chinese_labels` |
| A005 | `test_a005_reject_duplicate_keys_at_every_depth` |
| A006 | `test_a006_reject_invalid_ids` |
| A007 | `test_a007_reject_invalid_display_strings` |
| A008 | `test_a008_hypothesis_bounds_and_uniqueness` |
| A009 | `test_a009_reject_invalid_weights` |
| A010 | `test_a010_accept_maximum_model_size_and_reject_overflow` |
| A011 | `test_a011_accept_zero_and_constant_questions` |
| A012 | `test_a012_reject_duplicate_questions_and_invalid_costs` |
| A013 | `test_a013_reject_question_keys_and_answer_mapping_mismatch` |
| A014 | `test_a014_reject_invalid_and_excessive_answer_ids` |
| A015 | `test_a015_reject_oversized_directory_and_deep_json` |
| A016 | `test_a016_equal_eight_hypotheses_have_three_bits` |
| A017 | `test_a017_singleton_is_resolved_with_zero_entropy` |
| A018 | `test_a018_unequal_binary_entropy_matches_independent_formula` |
| A019 | `test_a019_equal_half_split_gain_and_expected_entropy` |
| A020 | `test_a020_singleton_split_gain_and_score` |
| A021 | `test_a021_full_identification_gain_and_score` |
| A022 | `test_a022_constant_question_is_uninformative` |
| A023 | `test_a023_cost_aware_order_uses_score` |
| A024 | `test_a024_outcome_weights_probabilities_and_order` |
| A025 | `test_a025_question_order_does_not_affect_ranking` |
| A026 | `test_a026_equal_score_prefers_larger_gain` |
| A027 | `test_a027_identical_gain_and_cost_tie_breaks_by_id` |
| A028 | `test_a028_weighted_partition_uses_weights_not_counts` |
| A029 | `test_a029_golden_json_matches_exact_ordered_data` |
| A030 | `test_a030_golden_csv_matches_exact_utf8_bytes` |
| A031 | `test_a031_answer_single_yes_resolves_hypothesis` |
| A032 | `test_a032_answer_single_no_conditions_seven_hypotheses` |
| A033 | `test_a033_replay_two_sequential_answers` |
| A034 | `test_a034_renormalize_unequal_weights` |
| A035 | `test_a035_exclude_answered_questions_and_keep_history_order` |
| A036 | `test_a036_reject_unknown_repeated_and_contradictory_answers` |
| A037 | `test_a037_reject_malformed_history_pairs_and_fields` |
| A038 | `test_a038_answer_constant_question_and_charge_cost` |
| A039 | `test_a039_zero_budget_exhausts_informative_questions` |
| A040 | `test_a040_exact_budget_cost_is_eligible` |
| A041 | `test_a041_over_budget_top_rank_does_not_become_recommendation` |
| A042 | `test_a042_reject_invalid_budget_and_spent_over_budget` |
| A043 | `test_a043_unlimited_budget_keeps_spent_and_null_balance` |
| A044 | `test_a044_no_questions_or_constant_questions_has_no_information` |
| A045 | `test_a045_resolved_precedes_budget_exhaustion` |
| A046 | `test_a046_generated_gains_match_independent_outcome_entropy_oracle` |
| A047 | `test_a047_generated_mass_entropy_and_gain_invariants` |
| A048 | `test_a048_generated_history_keeps_designated_hypothesis` |
| A049 | `test_a049_all_bundled_models_rank_and_condition` |
| A050 | `test_a050_repeated_calls_and_renderers_are_pure` |
| A051 | `test_a051_all_numeric_displays_have_six_places_and_canonical_zero` |
| A052 | `test_a052_cli_list_sorted_outside_repository_cwd` |
| A053 | `test_a053_cli_builtin_and_explicit_path_default_to_text` |
| A054 | `test_a054_cli_answers_budget_equal_api_report` |
| A055 | `test_a055_invalid_cli_arguments_exit_two_without_stdout` |
| A056 | `test_a056_inconsistent_answer_and_invalid_model_have_no_traceback` |
| A057 | `test_a057_cli_help_and_valid_nonready_exit_codes` |
| A058 | `test_a058_json_preserves_unicode_schema_and_omits_machine_fields` |
| A059 | `test_a059_csv_quotes_and_defuses_formula_prompt` |
| A060 | `test_a060_csv_without_questions_is_header_only_lf` |
| A061 | `test_a061_text_has_candidates_outcomes_status_and_disclaimer` |
| A062 | `test_a062_renderers_and_cli_use_utf8_lf_with_one_final_newline` |
| A063 | `test_a063_untrusted_input_is_data_imports_are_silent_and_no_runtime_execution` |
| A064 | `test_a064_immutable_files_match_embedded_sha256` |

A046 checks 180 seeded, independently generated models against a separate
outcome-entropy oracle; A047 and A048 add generated mass-conservation and
conditioning checks. All test cases use fixed seeds and no network or timing
assertions.

## Local verification

Observed on the implementation branch:

- `python -m unittest discover -v` — 64 tests passed.
- `python -m compileall -q question_budget tests` — passed.
- `git diff --check` — passed.
- CLI model listing — exactly `eight-causes`, `network`, `requirements` in
  sorted order.
- Golden JSON data/order and golden CSV bytes — matched via A029/A030.
- CLI CSV against `examples/expected.csv` — exact byte comparison passed.

## GitHub Actions

`.github/workflows/ci.yml` runs the unit suite and compile check on Ubuntu,
Windows, and macOS with Python 3.10 and 3.13 (six matrix jobs total). The
workflow runs on pushes and pull requests with read-only `contents` permission.

Actions run [46882072068](https://github.com/Ian684/question-budget/actions/runs/46882072068)
completed successfully on implementation commit
`f1817179803a0de655607caa0c5c3a9501d3ae0c`. All six jobs passed:

| Environment | Result |
| --- | --- |
| Ubuntu / Python 3.10 | [Pass](https://github.com/Ian684/question-budget/actions/runs/46882072068/job/143463461195) |
| Ubuntu / Python 3.13 | [Pass](https://github.com/Ian684/question-budget/actions/runs/46882072068/job/143463461324) |
| Windows / Python 3.10 | [Pass](https://github.com/Ian684/question-budget/actions/runs/46882072068/job/143463461311) |
| Windows / Python 3.13 | [Pass](https://github.com/Ian684/question-budget/actions/runs/46882072068/job/143463460882) |
| macOS / Python 3.10 | [Pass](https://github.com/Ian684/question-budget/actions/runs/46882072068/job/143463461193) |
| macOS / Python 3.13 | [Pass](https://github.com/Ian684/question-budget/actions/runs/46882072068/job/143463461267) |

Local results and these CI results are separate observations. A follow-up
report-only commit is also checked by the same PR workflow; its current status
is available in the [PR checks](https://github.com/Ian684/question-budget/pull/1/checks).

## Repository settings and limits

The repository description already matches the requested text; all ten
requested topics were already present. The GitHub setting to automatically
delete merged head branches was also already enabled. No topics or repository
settings needed changing. The active implementation branch is intentionally
not deleted; there are no obsolete project-specific branches to clean up.

This tool only computes over supplied priors and deterministic answer mappings.
It cannot establish real-world certainty, model noisy/correlated evidence not
encoded in the table, or find a globally optimal multi-step question plan.
