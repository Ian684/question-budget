# AGENTS.md — Question Budget v0.1.0

## Mission
Build a small, useful, offline question-prioritization tool: choose the next question by expected information gain per unit cost and replay sequential answers. Deliver working software, not a plan or a capability experiment. Python 3.10+ standard library only, unittest, no external dependencies. Approximately 1,200–2,200 lines including tests if justified, never a quota. No new features beyond the normative scope unless required for correctness.

## Authority and safe startup
If only the ZIP is present, safely extract root-level files within the cloud checkout; reject absolute paths, traversal and symlinks, do not overwrite unrelated files. If only AGENTS.md is provided, reconstruct embedded files exactly (UTF-8 LF one final newline). Check existing files against embedded versions; report conflicts, never silently weaken requirements. Record original SHA-256 values below. Read the full specification and acceptance list before implementing. No copying an existing implementation. Do not stop at planning.

## Development sequence
1. Inspect repository and current branch. Validate immutable fixture hashes. Read specification. Write config validation and tests.
2. Implement deterministic conditioning, weighted entropy, bucket formation, score ranking, budget and statuses. Hand-check the eight-cause fixture and weighted/contradictory examples. Keep the algorithm small; no global search.
3. Implement CLI and pure Text/JSON/CSV rendering. Verify sequential use, Unicode, CSV injection protection, clean errors and no hidden state.
4. Implement every A-ID as an actual unittest method, including independent oracle and generated cases. Never change original fixtures or tests simply to get a pass. Execute `python -m unittest discover -v`, `python -m compileall -q question_budget tests`, `git diff --check`. Verify golden JSON (data/order) and CSV (bytes) independently, all three examples, multi-answer, invalid input and budget cases. Fix defects in same branch; record actual commands, results, failures and corrections. No made-up test or performance claims.
5. Add `.github/workflows/ci.yml` on push and pull_request, `permissions: contents: read`, matrix Ubuntu/Windows/macOS x Python 3.10/3.13, fail-fast false, supported stable checkout/setup-python actions, unittest and compileall. No secrets, third-party dependencies, release automation or self-hosted runner. Add .gitattributes for LF and .gitignore for caches. Confirm actual CI when observable, never claim success without logs; if approval blocked, report it and keep same PR.
6. Complete README with examples, formula and model boundaries, standard unmodified MIT LICENSE (proposed Copyright (c) 2026 Ian684, owner confirms by merge), CHANGELOG.md v0.1.0 development version, docs/IMPLEMENTATION_REPORT.md mapping A001-A064 to methods, fixture hashes, actual results and CI links. Keep normative files and original examples intact. Remove only redundant starter ZIP, no generated reports/caches. Prefer product README over duplicated starter instructions; START_HERE may be retained.
7. Metadata and branch cleanup: automatically configure description `An offline, dependency-free tool for ranking the next question by information gain per unit cost.` and topics `information-theory`, `entropy`, `decision-support`, `troubleshooting`, `diagnostics`, `question-ranking`, `python`, `cli`, `zero-dependencies`, `greedy-algorithms`. Do not imply learned AI in README. Preserve existing relevant topics, verify final list and description. Enable GitHub Automatically delete head branches if existing permissions allow. Delete obsolete project-specific branches only after verifying fully merged into main, not protected/default and not used by open PR. Never delete own active/unmerged branch, main or unrelated branches. Prefer GitHub auto-deletion after owner merges. If access denied, record exact operation/error and manual alternative; no extra tokens, permissions or PRs for metadata. Do not assert metadata set by agent when already present.
8. Final review: verify all required CI jobs on implementation revision before requesting review when possible; record observed run IDs and results once, link live Actions. Treat report as historical snapshot, do not repeatedly edit to record newer runs or create another PR/directly edit main solely for post-merge CI. Owner merges after review; verify merged state/cleanup only if observable. Final PR summary lists scope, actual tests and CI, metadata, limitations, blockers and manual steps.

## Non-negotiable workflow
Exactly ONE working branch and ONE PR for all development/fixes/documentation. No direct push to main, self-merge, issues, tags, releases or unnecessary branches. Work only in this selected GitHub-hosted repository, never local computer, other repositories, credentials/secrets, external accounts or extra tokens. Existing GitHub metadata permissions only. No runtime network, eval/exec, subprocess, shell, dynamic code or writes; tests can use subprocess with sys.executable and shell=False. No dependency install beyond CI Python setup. Do not claim empirical validation, causal diagnosis, global optimality, or novelty. No artificial code inflation. Report limitations and errors honestly.

## Required final structure
`question_budget/`, `tests/`, `examples/`, `docs/SPEC.md`, `docs/ACCEPTANCE.md`, `docs/IMPLEMENTATION_REPORT.md`, `AGENTS.md`, `README.md`, `LICENSE`, `CHANGELOG.md`, `.github/copilot-instructions.md`, `.github/workflows/ci.yml`, `.gitignore`, `.gitattributes`.

## Immutable input SHA-256 (UTF-8 LF)
- `docs/SPEC.md`: `e4e52fd5846ccc21282fcabc035b3f472237ee8b210212ecb0a858483e22275c`
- `examples/eight-causes.json`: `a9ae0a22e7aa5d0b574bd90f5b1a0020710758de8464869ff022f5b3122ce8da`
- `examples/network.json`: `b4834c88f592f7fd8385d5d208f6569b49a85f225a84f889ff2bca5e512a457d`
- `examples/requirements.json`: `4fc166fe5158847723a8fff7b3b95199a261d97a479a547a070d749033199bcf`
- `examples/expected.json`: `bfb041c335480aa93e5250984331afeecc0643f021a8cb2cba4150bea776de89`
- `examples/expected.csv`: `909febf73f242b15ac047f7b64562caaebd871afc83dfd3bc6875fe38a8099e1`
- `docs/ACCEPTANCE.md`: `3e6864b7f7cf4c723b93e9bb6fa6ed2adf84e5a1d202cefff60c943109052dc1`

## Embedded files
The following exact files are included for single-file startup. Reconstruct only missing files from the text between fences; one terminal LF. Keep original normative documents and examples unchanged.

### File: `docs/SPEC.md`

~~~~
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
~~~~


### File: `examples/eight-causes.json`

~~~~
{
  "schema_version": 1,
  "id": "eight-causes",
  "title": "Eight equally likely causes",
  "hypotheses": [
    {
      "id": "h1",
      "label": "Cause 1",
      "weight": 1
    },
    {
      "id": "h2",
      "label": "Cause 2",
      "weight": 1
    },
    {
      "id": "h3",
      "label": "Cause 3",
      "weight": 1
    },
    {
      "id": "h4",
      "label": "Cause 4",
      "weight": 1
    },
    {
      "id": "h5",
      "label": "Cause 5",
      "weight": 1
    },
    {
      "id": "h6",
      "label": "Cause 6",
      "weight": 1
    },
    {
      "id": "h7",
      "label": "Cause 7",
      "weight": 1
    },
    {
      "id": "h8",
      "label": "Cause 8",
      "weight": 1
    }
  ],
  "questions": [
    {
      "id": "half",
      "prompt": "Is the cause in the left half?",
      "cost": 2,
      "answers": {
        "h1": "left",
        "h2": "left",
        "h3": "left",
        "h4": "left",
        "h5": "right",
        "h6": "right",
        "h7": "right",
        "h8": "right"
      }
    },
    {
      "id": "single",
      "prompt": "Is cause 1 present?",
      "cost": 1,
      "answers": {
        "h1": "yes",
        "h2": "no",
        "h3": "no",
        "h4": "no",
        "h5": "no",
        "h6": "no",
        "h7": "no",
        "h8": "no"
      }
    },
    {
      "id": "identify",
      "prompt": "Which exact cause?",
      "cost": 8,
      "answers": {
        "h1": "h1",
        "h2": "h2",
        "h3": "h3",
        "h4": "h4",
        "h5": "h5",
        "h6": "h6",
        "h7": "h7",
        "h8": "h8"
      }
    },
    {
      "id": "constant",
      "prompt": "Does the system exist?",
      "cost": 1,
      "answers": {
        "h1": "yes",
        "h2": "yes",
        "h3": "yes",
        "h4": "yes",
        "h5": "yes",
        "h6": "yes",
        "h7": "yes",
        "h8": "yes"
      }
    }
  ]
}
~~~~


### File: `examples/network.json`

~~~~
{
  "schema_version": 1,
  "id": "network",
  "title": "Fictional network troubleshooting",
  "hypotheses": [
    {
      "id": "dns",
      "label": "DNS configuration",
      "weight": 4
    },
    {
      "id": "link",
      "label": "Disconnected link",
      "weight": 3
    },
    {
      "id": "route",
      "label": "Routing configuration",
      "weight": 2
    },
    {
      "id": "service",
      "label": "Service unavailable",
      "weight": 1
    }
  ],
  "questions": [
    {
      "id": "link-test",
      "prompt": "Does the local link appear up?",
      "cost": 1,
      "answers": {
        "dns": "yes",
        "link": "no",
        "route": "yes",
        "service": "yes"
      }
    },
    {
      "id": "name-test",
      "prompt": "Does name resolution succeed?",
      "cost": 1,
      "answers": {
        "dns": "no",
        "link": "no",
        "route": "yes",
        "service": "yes"
      }
    },
    {
      "id": "route-test",
      "prompt": "Does the route test succeed?",
      "cost": 2,
      "answers": {
        "dns": "yes",
        "link": "no",
        "route": "no",
        "service": "yes"
      }
    },
    {
      "id": "full-check",
      "prompt": "Which cause does the full synthetic check identify?",
      "cost": 6,
      "answers": {
        "dns": "dns",
        "link": "link",
        "route": "route",
        "service": "service"
      }
    }
  ]
}
~~~~


### File: `examples/requirements.json`

~~~~
{
  "schema_version": 1,
  "id": "requirements",
  "title": "Fictional requirements interview",
  "hypotheses": [
    {
      "id": "speed",
      "label": "Fast response",
      "weight": 3
    },
    {
      "id": "privacy",
      "label": "Local-only data",
      "weight": 3
    },
    {
      "id": "price",
      "label": "Low operating cost",
      "weight": 2
    },
    {
      "id": "access",
      "label": "Accessible interface",
      "weight": 2
    }
  ],
  "questions": [
    {
      "id": "offline",
      "prompt": "Is local-only operation essential?",
      "cost": 1,
      "answers": {
        "speed": "no",
        "privacy": "yes",
        "price": "no",
        "access": "no"
      }
    },
    {
      "id": "priority",
      "prompt": "Which broad area matters most?",
      "cost": 2,
      "answers": {
        "speed": "performance",
        "privacy": "constraints",
        "price": "constraints",
        "access": "experience"
      }
    },
    {
      "id": "cost",
      "prompt": "Is low operating cost the primary goal?",
      "cost": 1,
      "answers": {
        "speed": "no",
        "privacy": "no",
        "price": "yes",
        "access": "no"
      }
    },
    {
      "id": "direct",
      "prompt": "Which single priority wins?",
      "cost": 4,
      "answers": {
        "speed": "speed",
        "privacy": "privacy",
        "price": "price",
        "access": "access"
      }
    }
  ]
}
~~~~


### File: `examples/expected.json`

~~~~
{
  "schema_version": 1,
  "model": "eight-causes",
  "title": "Eight equally likely causes",
  "budget": null,
  "spent": 0,
  "remaining_budget": null,
  "history": [],
  "hypotheses": [
    {
      "id": "h1",
      "label": "Cause 1",
      "weight": 1,
      "probability": "0.125000"
    },
    {
      "id": "h2",
      "label": "Cause 2",
      "weight": 1,
      "probability": "0.125000"
    },
    {
      "id": "h3",
      "label": "Cause 3",
      "weight": 1,
      "probability": "0.125000"
    },
    {
      "id": "h4",
      "label": "Cause 4",
      "weight": 1,
      "probability": "0.125000"
    },
    {
      "id": "h5",
      "label": "Cause 5",
      "weight": 1,
      "probability": "0.125000"
    },
    {
      "id": "h6",
      "label": "Cause 6",
      "weight": 1,
      "probability": "0.125000"
    },
    {
      "id": "h7",
      "label": "Cause 7",
      "weight": 1,
      "probability": "0.125000"
    },
    {
      "id": "h8",
      "label": "Cause 8",
      "weight": 1,
      "probability": "0.125000"
    }
  ],
  "entropy": "3.000000",
  "status": "ready",
  "recommendation": "single",
  "questions": [
    {
      "id": "single",
      "prompt": "Is cause 1 present?",
      "cost": 1,
      "expected_entropy": "2.456436",
      "gain": "0.543564",
      "score": "0.543564",
      "eligible": true,
      "reason": "eligible",
      "outcomes": [
        {
          "answer": "no",
          "weight": 7,
          "probability": "0.875000",
          "entropy": "2.807355",
          "hypotheses": [
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "h7",
            "h8"
          ]
        },
        {
          "answer": "yes",
          "weight": 1,
          "probability": "0.125000",
          "entropy": "0.000000",
          "hypotheses": [
            "h1"
          ]
        }
      ]
    },
    {
      "id": "half",
      "prompt": "Is the cause in the left half?",
      "cost": 2,
      "expected_entropy": "2.000000",
      "gain": "1.000000",
      "score": "0.500000",
      "eligible": true,
      "reason": "eligible",
      "outcomes": [
        {
          "answer": "left",
          "weight": 4,
          "probability": "0.500000",
          "entropy": "2.000000",
          "hypotheses": [
            "h1",
            "h2",
            "h3",
            "h4"
          ]
        },
        {
          "answer": "right",
          "weight": 4,
          "probability": "0.500000",
          "entropy": "2.000000",
          "hypotheses": [
            "h5",
            "h6",
            "h7",
            "h8"
          ]
        }
      ]
    },
    {
      "id": "identify",
      "prompt": "Which exact cause?",
      "cost": 8,
      "expected_entropy": "0.000000",
      "gain": "3.000000",
      "score": "0.375000",
      "eligible": true,
      "reason": "eligible",
      "outcomes": [
        {
          "answer": "h1",
          "weight": 1,
          "probability": "0.125000",
          "entropy": "0.000000",
          "hypotheses": [
            "h1"
          ]
        },
        {
          "answer": "h2",
          "weight": 1,
          "probability": "0.125000",
          "entropy": "0.000000",
          "hypotheses": [
            "h2"
          ]
        },
        {
          "answer": "h3",
          "weight": 1,
          "probability": "0.125000",
          "entropy": "0.000000",
          "hypotheses": [
            "h3"
          ]
        },
        {
          "answer": "h4",
          "weight": 1,
          "probability": "0.125000",
          "entropy": "0.000000",
          "hypotheses": [
            "h4"
          ]
        },
        {
          "answer": "h5",
          "weight": 1,
          "probability": "0.125000",
          "entropy": "0.000000",
          "hypotheses": [
            "h5"
          ]
        },
        {
          "answer": "h6",
          "weight": 1,
          "probability": "0.125000",
          "entropy": "0.000000",
          "hypotheses": [
            "h6"
          ]
        },
        {
          "answer": "h7",
          "weight": 1,
          "probability": "0.125000",
          "entropy": "0.000000",
          "hypotheses": [
            "h7"
          ]
        },
        {
          "answer": "h8",
          "weight": 1,
          "probability": "0.125000",
          "entropy": "0.000000",
          "hypotheses": [
            "h8"
          ]
        }
      ]
    },
    {
      "id": "constant",
      "prompt": "Does the system exist?",
      "cost": 1,
      "expected_entropy": "3.000000",
      "gain": "0.000000",
      "score": "0.000000",
      "eligible": false,
      "reason": "no-information",
      "outcomes": [
        {
          "answer": "yes",
          "weight": 8,
          "probability": "1.000000",
          "entropy": "3.000000",
          "hypotheses": [
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "h7",
            "h8"
          ]
        }
      ]
    }
  ]
}
~~~~


### File: `examples/expected.csv`

~~~~
id,prompt,cost,expected_entropy,gain,score,eligible,reason
single,Is cause 1 present?,1,2.456436,0.543564,0.543564,true,eligible
half,Is the cause in the left half?,2,2.000000,1.000000,0.500000,true,eligible
identify,Which exact cause?,8,0.000000,3.000000,0.375000,true,eligible
constant,Does the system exist?,1,3.000000,0.000000,0.000000,false,no-information
~~~~


### File: `docs/ACCEPTANCE.md`

~~~~
# Acceptance — 64 mandatory named tests

One actual unittest method per ID (e.g. test_a001_...). Subtests encouraged for variants; no skipped/expectedFailure tests, no tautological checks, no fixture edits. Additional discovered defects need tests. Test public APIs and CLI. Independent oracle tests must not call production entropy or ranking helpers to calculate expected values. Compare float math within 1e-10 internally or six-decimal strings within 1e-6; exact golden JSON and CSV checks still mandatory. Use fixed seeds, no time-based or network assertions.
- A001: Load all three original models, preserve fields and defensive copy.
- A002: Reject non-object top-level, missing/extra keys and wrong schema version including bool.
- A003: Reject malformed JSON, invalid UTF-8, NaN/Infinity.
- A004: Accept UTF-8 BOM and Chinese labels.
- A005: Reject duplicate keys at root and nested answer maps.
- A006: Reject invalid IDs, uppercase, empty, non-ASCII, overlength.
- A007: Reject empty, whitespace-only, oversized, control/surrogate labels.
- A008: Reject empty hypotheses, >64 hypotheses, duplicate hypothesis IDs.
- A009: Reject weight 0, negative, >10000, bool, float, string and null.
- A010: Accept exactly 64 hypotheses and 100 questions; reject 101 questions.
- A011: Accept zero questions and constant questions.
- A012: Reject duplicate question IDs and invalid cost including bool.
- A013: Reject missing/extra question keys and incomplete/extra answer mapping.
- A014: Reject invalid answer IDs and >16 distinct answers.
- A015: Reject oversized files, directory and deep JSON cleanly.
- A016: Entropy for 8 equal hypotheses exactly 3 bits at display precision.
- A017: Entropy for singleton exactly zero; resolved status.
- A018: Entropy for unequal weights 1 and 3 matches independent binary entropy.
- A019: Equal-weight half split gain 1 and expected entropy 2.
- A020: Singleton split gain 0.543564, score same at cost 1.
- A021: Full identification gain 3, score 0.375000 at cost 8.
- A022: Constant question zero gain, no-information, not eligible.
- A023: Cost changes ranking: single before half despite lower raw gain.
- A024: Outcome probabilities/weights and hypotheses lists correct; outcomes sorted by ID.
- A025: Question ordering independent of input question order.
- A026: Exact score tie broken by larger gain (construct equivalent score using 1-bit/cost1 and 2-bit/cost2).
- A027: Identical gain and cost tie broken by ID.
- A028: Weighted partitions use weights not counts.
- A029: Compare original golden JSON as exact parsed data and exact key/list order.
- A030: Compare original golden CSV as exact UTF-8 bytes.
- A031: Answer single=yes yields h1 only, spent 1, entropy zero, resolved.
- A032: Answer single=no leaves seven, each probability 0.142857, entropy 2.807355.
- A033: Two sequential answers single=no,half=left leave h2,h3,h4; spent 3.
- A034: Renormalize unequal weights after a valid answer.
- A035: History answered questions are excluded and original order is preserved.
- A036: Reject unknown question, unknown answer, repeated question, contradictory answer.
- A037: Reject malformed history pairs and non-string fields.
- A038: Allow manually answered constant question and charge it.
- A039: Budget zero yields budget-exhausted if informative questions exist.
- A040: Budget exactly equals cost makes question eligible.
- A041: Over-budget question remains in report but cannot be recommended (construct higher-scoring expensive row).
- A042: Reject spent > total budget and negative/bool/float/oversized budget.
- A043: Unlimited budget uses null budget and balance; spent still tracked.
- A044: All constant or no questions with multiple hypotheses: no-informative-question.
- A045: Resolved takes precedence over exhausted budget; no recommendation.
- A046: At least 150 seeded generated models: compare gains with independent outcome entropy formula.
- A047: Generated cases: posterior and bucket weights conserve mass, nonnegative entropy and gain <= prior entropy.
- A048: Generated cases: random history with a designated true model hypothesis never eliminates it.
- A049: All three built-ins rank and condition without hard-coded result tables.
- A050: Repeated calls and renderers deterministic, no model/history/report mutation.
- A051: All formatted probability/entropy values have six places and canonical zero.
- A052: CLI list sorted, works outside repository cwd with import path configured.
- A053: CLI rank supports built-in ID and explicit model path, default text.
- A054: CLI repeated --answer and --budget yield same report as API.
- A055: CLI invalid options/format/missing model/invalid decimal budget exit 2, no stdout.
- A056: CLI inconsistent answer and malformed model exit 2, no traceback.
- A057: CLI help exits 0; valid non-ready results exit 0.
- A058: JSON contains Unicode, correct schema and no machine-specific fields.
- A059: CSV quotes commas/quotes and defuses formula-like prompt prefixes; JSON/text preserve original.
- A060: CSV no remaining questions emits header only, no CRLF.
- A061: Text includes all candidates, outcomes, status, recommendation and exact disclaimer.
- A062: All renderers and CLI UTF-8 LF one terminal newline across OS.
- A063: Untrusted strings treated as data; imports silent; no runtime writes/network/shell.
- A064: Original normative docs and all original example files match embedded SHA-256 values.
~~~~


### File: `README.md`

~~~~
# Question Budget (starter)

An offline tool to rank the next question by expected information gain per unit cost. This repository is a task package, not the finished implementation. Read AGENTS.md and docs/SPEC.md first. The examples are fictional and immutable. The completed README must describe installation-free CLI use, sequential answers, priors, cost, limitations, and examples.
~~~~


### File: `START_HERE.md`

~~~~
# Start here

If only question-budget-copilot-task.zip is checked in, safely extract its root-level contents inside this repository; do not overwrite unrelated files. Then read AGENTS.md fully. Alternatively the standalone AGENTS.md contains all normative files. Implement everything in one working branch and one PR. Run all required tests and CI, use existing permissions for Topics and branch cleanup, and report actual results. No auto-merge, release or tag. The owner merges after review.
~~~~


### File: `.github/copilot-instructions.md`

~~~~
Read root AGENTS.md completely; it contains the normative contract and embedded fixtures. Implement Question Budget with standard-library Python and one PR/branch only. Do not weaken acceptance tests or change fixtures. Verify CI honestly. Configure metadata and merged-branch cleanup only under existing permissions. Never modify main directly, other repositories, credentials, or local computer. No releases, tags or self-merge.
~~~~
