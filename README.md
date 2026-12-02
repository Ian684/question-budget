<!-- banner:start -->
<p align="center"><img src="docs/images/banner.png" alt="question-budget" width="100%"></p>
<!-- banner:end -->

# Question Budget

Question Budget is a small, offline Python tool for choosing the next question
by expected information gain per unit cost. It replays observed answers against
a user-supplied table of mutually exclusive hypotheses and deterministic
answers. It uses only the Python 3.10+ standard library; there is no
installation step, network access, machine learning, or automatic diagnosis.

<!-- glance:start -->
## At a glance

![question-budget terminal demo](docs/images/demo.gif)

### Quick start

```sh
git clone https://github.com/Ian684/question-budget.git
cd question-budget
python -m question_budget rank examples/eight-causes.json
python -m question_budget rank examples/eight-causes.json --budget 3 --answer single=no --answer half=left
```

### Architecture

![question-budget architecture](docs/images/architecture.svg)

### Example results

![Ranking for `examples/eight-causes.json` before any answers.](docs/images/results.svg)

*Ranking for `examples/eight-causes.json` before any answers. Generated from the tool's own output on the bundled examples.*

<!-- glance:end -->

## Run it

From the repository root:

```console
python -m question_budget list
python -m question_budget rank examples/eight-causes.json
python -m question_budget rank examples/eight-causes.json --format json
python -m question_budget rank network --format csv
```

The bundled fictional models are `eight-causes`, `network`, and `requirements`.
They are available by ID from any working directory where this package is
importable. A model can also be supplied as a JSON file path. For example, to
record two answers within a total budget of 3 units:

```console
python -m question_budget rank examples/eight-causes.json \
  --budget 3 --answer single=no --answer half=left --format text
```

Each invocation is stateless: add answers in order and rerun. The budget is the
total session budget, so answered-question costs are subtracted before
determining which remaining questions are eligible. Text is the default output;
`--format json` and `--format csv` provide machine-readable alternatives.
Invalid arguments or model data exit with status 2 and a concise error on
stderr; valid reports, including non-ready statuses, exit with status 0.

## Model and ranking

The JSON input follows [`docs/SPEC.md`](docs/SPEC.md). A model supplies positive
integer prior weights for its hypotheses and one deterministic answer for every
hypothesis/question pair. For surviving hypotheses with weights `w_i`, the
current entropy is:

```text
H = -sum((w_i / W) * log2(w_i / W)), where W = sum(w_i)
```

Each unanswered question partitions the surviving hypotheses into answer
buckets. Its expected posterior entropy is the probability-weighted entropy of
those buckets, its information gain is current entropy minus expected
posterior entropy, and its score is information gain divided by cost. Questions
are ranked by score, then information gain, cost, and ID. A budget filters
recommendation eligibility but does not hide other candidate questions.

Weights are user-provided relative priors, not learned evidence or measured
diagnostic probabilities. This is a conditional calculation over the supplied
model: real observations can contradict it, correlations are represented only
by the hypothesis table, and a resolved status means one hypothesis remains
within that model. Greedy one-step ranking is not globally optimal question
planning. The examples are fictional and are not network diagnostics or
product research. If no question is informative, gather new evidence or revise
the model rather than inventing a question.

CSV is machine-oriented. To reduce spreadsheet formula-injection risk, prompts
whose first non-whitespace character is `=`, `+`, `-`, or `@` receive a leading
apostrophe in CSV only. JSON and text retain the original prompt; do not treat
CSV values as executable formulas.

## Python API

```python
from question_budget import load_model, rank_questions, render_json

model = load_model("examples/eight-causes.json")
report = rank_questions(model, history=[("single", "no")], budget=3)
print(render_json(report), end="")
```

The API also exports `validate_model`, `render_text`, and `render_csv`.
`docs/ACCEPTANCE.md` lists the test contract; run the suite with:

```console
python -m unittest discover -v
python -m compileall -q question_budget tests
```

## Development status

Version 0.1.0 is a development version. See [`CHANGELOG.md`](CHANGELOG.md) and
[`docs/IMPLEMENTATION_REPORT.md`](docs/IMPLEMENTATION_REPORT.md) for the
implementation and verification record.
