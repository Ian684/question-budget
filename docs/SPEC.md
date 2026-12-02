# Question Budget v0.1.0 — normative specification

## Purpose
Rank the next question by expected reduction of uncertainty per unit cost. A user supplies mutually exclusive, exhaustive hypothetical causes with positive prior weights, questions, and a deterministic answer for every cause. After each observed answer, eliminate incompatible causes and renormalize weights. This is a conditional decision aid, not an AI diagnosis or a claim that real-world answers are deterministic. A high information gain does not prove a cause is true. Greedy one-step ranking is not globally optimal question planning. No LLM, network, GUI, machine learning, external packages, or automatic real-world diagnosis. Keep v0.1 small: CLI, reusable API, three report formats, three bundled models. Do not add noisy likelihood models, question generation, adaptive tree search, or a database.

## Input model
Strict JSON, UTF-8 (optional BOM), regular file <= 256 KiB; read no more than limit+1 bytes. Reject malformed/deep JSON, duplicate keys at every depth, NaN/Infinity, non-UTF8, unknown or missing keys, booleans in integer fields. Return a defensive copy. Top-level exact keys: `schema_version` (integer 1), `id`, `title`, `hypotheses`, `questions`.
IDs are case-sensitive ASCII `[a-z][a-z0-9-]{0,39}`. Display strings (title and label/prompt) are 1..160 Unicode codepoints, not whitespace-only, no ASCII controls (including DEL), no unpaired surrogates. Allow Chinese and punctuation. Hypotheses: list of 1..64 objects with exact keys `id,label,weight`; unique IDs, integer weight 1..10000. Weights are relative, not percentages. Questions: list of 0..100 objects with exact keys `id,prompt,cost,answers`; unique question IDs, cost integer 1..10000. `answers` is a JSON object mapping every hypothesis ID to exactly one answer ID (same ID grammar); no extra/missing hypotheses; 1..16 distinct answer IDs per question. Constant questions are valid but uninformative. No implicit defaults, path includes, interpolation or executable expressions. A hypothesis ID and question ID may coincide (separate namespaces).

## Public API
Package `question_budget/`: `config.py`, `engine.py`, `reports.py`, `cli.py`, `__init__.py`, `__main__.py` (subdivide only if useful). `config.validate_model(obj)->dict`, `config.load_model(path)->dict`; invalid content raises ValueError, I/O errors may propagate. `engine.rank_questions(model, history=(), budget=None)->dict` returns the report below; validates model/history/budget and never mutates inputs. History is a list or tuple of `(question_id, answer_id)` pairs (each pair a list or tuple of length 2); budget None or integer 0..1000000, reject bool. `reports.render_text(report)`, `render_json(report)`, `render_csv(report)` return strings. `cli.main(argv=None)->int`. Imports have no output, writes, network or simulations.

## Conditioning and budget
Start with all hypotheses, in input order. Replay history in supplied order. Each question may be answered at most once; unknown question/answer, malformed pair, repeated question (even same answer), or answer eliminating every remaining hypothesis raises ValueError. A globally known answer can still be inconsistent with previous answers: reject rather than silently restoring hypotheses. A constant question or zero-gain question may appear in history; charge its cost. Sum all answered costs as `spent`. Budget is total session budget, not additional balance. If spent exceeds budget reject history; remaining is budget-spent or null for unlimited. Do not require users to follow recommendations. All surviving hypotheses keep original integer weights; probability is weight / surviving total. No smoothing or zero-probability fabricated causes. Exactly one remaining hypothesis is `resolved` only within the supplied model; never claim real-world certainty.

## Information theory
For a set S of positive weights, W=sum(weights), p_i=w_i/W:
```
H(S) = -sum(p_i * log2(p_i))
```
For an unanswered question, partition surviving hypotheses into nonempty outcome buckets by its answer mapping. For each outcome a, W_a=sum(weights), P_a=W_a/W, H_a=H(bucket). Expected posterior entropy E=sum(P_a*H_a). Information gain I=H(S)-E; equivalently entropy of the outcome partition for deterministic questions. Score=I/cost. Compute using math.log2 and math.fsum with stable summation order (sort IDs for numerical computations; presentation order specified below). For a singleton or constant question, entropy/gain exactly zero where mathematically zero. Clamp only rounding noise in I to [0,H(S)]; if raw exceeds interval by >1e-10, raise internal error. No arbitrary epsilon for removing hypotheses. Define `rank_key(v)=round(v,12)`; `informative` iff rank_key(I)>0. Sort every unanswered question by descending rank_key(score), descending rank_key(I), ascending cost, ascending question ID. Never sort using six-decimal display strings. No random tie breaker. Recommendation is first eligible row in that ordering, not necessarily first row. Cost is an arbitrary consistent unit supplied by user, not money unless user interprets it that way.

## Exact report schema and order
All probability/entropy/gain/score fields are strings with exactly six decimal places, using Python `format(v,'.6f')`; normalize negative zero to `0.000000`. Never use rendered numbers in calculations. Numeric counts/weights/costs/budget are JSON integers. Object keys in order below; list orders specified. Null means unavailable (not zero). No timestamps, local paths, environment or machine identifiers.
```
{
  "schema_version":1, "model":"<id>", "title":"<title>",
  "budget":null, "spent":0, "remaining_budget":null,
  "history":[{"question":"<id>","answer":"<id>","cost":1}],
  "hypotheses":[{"id":"<id>","label":"<label>","weight":1,"probability":"0.125000"}],
  "entropy":"3.000000", "status":"ready", "recommendation":"<question-id>",
  "questions":[{
    "id":"<id>","prompt":"<prompt>","cost":1,
    "expected_entropy":"2.000000","gain":"1.000000","score":"1.000000",
    "eligible":true,"reason":"eligible",
    "outcomes":[{"answer":"<id>","weight":4,"probability":"0.500000","entropy":"2.000000","hypotheses":["<id>"]}]
  }]
}
```
History order is replay order. Hypotheses preserve input order; only surviving hypotheses included. All unanswered questions included, including uninformative and over-budget, sorted as above. Outcomes sorted lexicographically by answer ID, include only nonempty buckets; each `hypotheses` list preserves input order. `reason` precedence: `no-information` when not informative, otherwise `over-budget` if remaining budget is not null and cost > remaining, otherwise `eligible`. `eligible` true iff reason eligible. Status precedence: `resolved` if one survivor; else `ready` if any eligible; else `budget-exhausted` if any informative row (all too costly); else `no-informative-question`. Recommendation null unless ready. When resolved, still show remaining question rows (all zero gain). Sum outcome weights equals current total; display probabilities may sum to 0.999999 or 1.000001 due to rounding; never alter the last probability to force displayed sum.

## CLI
```
python -m question_budget list
python -m question_budget rank examples/eight-causes.json --format json
python -m question_budget rank examples/eight-causes.json --budget 3 --answer single=no
python -m question_budget rank examples/eight-causes.json --budget 3 --answer single=no --answer half=left --format text
python -m question_budget rank network --format csv
```
`list` prints exactly sorted bundled IDs one per line, no options except help. Bundled IDs: `eight-causes`, `network`, `requirements`; resolve from repository/package location independent of cwd. `rank MODEL` takes a bundled ID exactly or an explicit JSON path; bundled ID takes precedence. Optional `--budget` ASCII decimal integer (no sign, spaces, exponent, or non-ASCII digits; leading zero accepted), repeated `--answer question=answer` in order, `--format text|json|csv` default text. No interactive input, no hidden state: the user adds an answer and reruns to continue a session. No output file option; shell redirection is sufficient. Exit 0 for every valid report, including non-ready states; 2 for input/argument/I/O errors; helpful stderr, empty stdout, no traceback for invalid user data. Help exits 0. All CLI output UTF-8, LF, one final newline. Use bytes writes with sensible fallback for redirected in-memory streams in tests. `list` must work outside repo cwd if package import path is available. No runtime subprocess, shell, eval/exec, network, or writes.

## Output formats
JSON: exact schema above, `json.dumps(...,ensure_ascii=False,indent=2,allow_nan=False)` + LF. CSV: one row per unanswered question in report order, header exactly `id,prompt,cost,expected_entropy,gain,score,eligible,reason`, `eligible` lowercase true/false, UTF-8 RFC-style escaping, LF line terminator; header alone for zero questions. CSV is machine-oriented: prevent spreadsheet formula injection by prefixing an apostrophe only to prompt values whose first non-whitespace character is `=`, `+`, `-`, or `@` (display prompt in JSON/text unchanged). CSV disclaimer documented in README; no formulas evaluated. Text: human-readable model/title, status, budget/spent/balance, entropy (bits), history, all surviving hypothesis weights/probabilities, all question rows with gain, score, cost, reason and all nonempty outcomes with probabilities; recommended question clearly marked or no recommendation. Include literal disclaimer `Conditional on the supplied deterministic model; greedy one-step ranking is not globally optimal.` Do not mislabel probabilities as measured diagnosis. No ANSI escapes. All renderers pure, deterministic and return one terminal LF.

## Engineering bounds and non-goals
At most 64 hypotheses, 100 questions and 16 outcomes per question; rank without enumerating all possible answer sequences. Use a single partition per question, roughly O(Q*H + Q log Q) excluding bounded sort overhead; do not claim a benchmark without measuring it. Stable ranking and immutable model/history. No artificial line count target. Explicitly document that probabilities reflect user priors, not learned evidence; correlated answers are represented only through the hypothesis table; real observations may contradict the model. If all questions have zero information, recommend obtaining new evidence or revising model, not an invented question. Bundled examples are fictional, not actual network diagnostics or product research.
