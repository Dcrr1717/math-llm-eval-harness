# Math LLM Evaluation Harness

A small, reproducible harness to **evaluate large language models on mathematics
problems** and report their accuracy, cost, and latency. It runs a set of problems
through one or more models, grades the answers automatically (exact match, numeric
tolerance, and symbolic equivalence via SymPy), and produces a static HTML dashboard.

Built as a focused, auditable evaluation pipeline — the kind used to measure and
compare model performance on structured reasoning tasks.

## What it does

- **Datasets.** Standard benchmarks (**GSM8K**, **MATH**) plus a small **custom set**
  (`data/own/`) of algebra / geometry / applied problems, all mapped to one unified
  `Problem` schema.
- **Models.** Compares Claude models (Opus / Sonnet / Haiku, three generations, plus
  Fable 5.2) through the official Anthropic SDK. One client, exact token usage from
  each response, cost computed from configurable per-token prices, and a per-model
  thinking setting so every generation runs with thinking on.
- **Grading.** Extracts the final answer (`\boxed{...}`, `#### n`, "the answer is …",
  or the trailing number), normalizes it, and checks it three ways: exact string,
  numeric (float tolerance), and SymPy symbolic equivalence.
- **Reporting.** Aggregates accuracy by model and by topic, total cost, mean latency,
  and writes a self-contained `dashboard.html`.
- **Reproducible.** On-disk response cache, resumable runs, and every raw response
  (with its `stop_reason`) saved as JSONL. Sampling is not configurable: API version
  2026-10-21 rejects `temperature`/`top_p`/`top_k`, so repeat runs can differ.

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env            # put your ANTHROPIC_API_KEY in .env

# smoke test: 3 problems, cheapest model — verifies the pipeline end to end
python -m src.cli run --dataset own --limit 3 --models haiku

# full-ish run
python -m src.cli run --dataset gsm8k --limit 200 --models opus,sonnet,haiku
python -m src.cli run --dataset math  --limit 200 --models opus,sonnet,haiku
python -m src.cli run --dataset own --models opus,sonnet,haiku

# aggregate + dashboard
python -m src.cli report
python -m src.cli dashboard   # writes results/dashboard.html

# hardest MATH problems only (any subset of "Level 1" ... "Level 5")
MATH_LEVELS="Level 5" python -m src.cli run --dataset math --limit 200 --models opus,sonnet,haiku

# held-out private set (see data/PRIVATE_SET.md): room for long thinking, 3 answers each
python -m src.cli run --dataset private --models haiku --samples 3 --max-tokens 64000

# previous generations and the frontier model (aliases in config/models.yaml)
MATH_LEVELS="Level 5" python -m src.cli run --dataset math --limit 200 --models opus5,sonnet5,haiku45,fable52
python -m src.cli run --dataset private --models opus5,sonnet5,haiku45 --samples 1 --max-tokens 64000

# after a grader fix: re-grade every saved record offline, then compare generations
python -m src.cli regrade
python scripts/compare_generations.py --datasets private,math
```

## Results (2 Nov 2026)

200 GSM8K test problems, 200 MATH **Level 5** problems (all 7 subjects, interleaved)
and the 15-item custom set, each answered by the three models with adaptive thinking.

| Model | Accuracy (418 items) | Total cost | Cost per correct answer |
|---|---|---|---|
| Claude Opus 5.5 | 100.0% | $3.69 | $0.0088 |
| Claude Sonnet 5.5 | 99.5% | $1.47 | $0.0035 |
| Claude Haiku 5.5 | 97.6% | $0.13 | $0.0003 |

Raw responses are in `results/raw/`, the aggregate in `results/summary.json`, and the
dashboard in `results/dashboard.html`.

**What the run taught us about grading.** On MATH Level 5 the first grader marked 20
answers wrong; only 3 were real errors. The other 17 were false negatives: `\text{Friday}`
reduced to an empty string, shorthand LaTeX (`\frac{270}7`, `\frac \pi4`, `\sqrt6`),
solution lists in a different order, column vectors written as tuples, units and base
subscripts. At 2.8% the grader's error was larger than the gap between the models it was
measuring. The fixes are covered by regression tests (`tests/test_grading.py`), and
re-grading the cached responses flipped 18 verdicts to correct and none to incorrect.

Two caveats. Both benchmarks are public and close to saturated for current models, so
these numbers mostly separate cost, not capability; and contamination of public test
sets cannot be ruled out. A harder, private problem set is the natural next step.

## Results on the private held-out set (2 Nov 2026)

50 new problems that have never been published (see `data/PRIVATE_SET.md`), each
answered 3 times per model with adaptive thinking and `--max-tokens 64000` (no answer
was truncated). Every error below was checked by hand: all are real model mistakes,
mostly a wrong digit late in a long exact computation, none is a grading artefact.

| Model | Accuracy (150 answers) | 95% CI (Wilson) | Solved 3/3 | Majority of 3 | Cost | Cost per correct |
|---|---|---|---|---|---|---|
| Claude Opus 5.5 | 97.3% | 93.3-99.0% | 47/50 | 49/50 | $5.52 | $0.038 |
| Claude Sonnet 5.5 | 96.0% | 91.5-98.2% | 46/50 | 48/50 | $3.14 | $0.022 |
| Claude Haiku 5.5 | 96.0% | 91.5-98.2% | 44/50 | 50/50 | $0.33 | $0.002 |

What this shows:

- **Fresh problems do not change the picture.** The first 32 items (olympiad style)
  were solved 32/32 by Haiku on the first pass, and so were the 18 harder ones added
  afterwards. Hand-checkable computational mathematics at this level is saturated for
  all three models, contamination or not.
- **The three models are statistically indistinguishable here**; the intervals
  overlap almost completely. What separates them is cost: Haiku is about 16x cheaper
  per correct answer than Opus.
- **Errors are unreliability, not inability.** Every item was solved by every model in
  at least one of its three attempts (pass@3 = 50/50 for all). Haiku's errors are
  scattered single slips, so a majority vote over 3 Haiku answers scored 50/50 while
  costing under a fifth of a single Opus answer per problem.
- Haiku writes longer solutions (about 4,400 output tokens per answer, against about
  1,800 for Opus) and is still the cheapest by an order of magnitude.

Small-sample caveat: 50 items and 3 samples cannot resolve differences of one or two
points. Separating these models needs problems where they fail often, which means
research-level questions or graded proofs rather than exact final answers.

## Generation comparison (Nov vs Dec 2026)

On 10 Dec 2026 the same two hard sets were run, with the same prompts, caps and
grader, on the direct predecessors of the November models (Claude Haiku 4.5, Sonnet 5,
Opus 5) and on Claude Fable 5.2. Every saved record, November's included, was then
re-graded with the current grader (`python -m src.cli regrade`). Intervals are 95%
percentile bootstraps over problems (10,000 resamples); the paired column resamples
the same problems for both models. Full tables:
[`results/generation_comparison_2026-12-10.md`](results/generation_comparison_2026-12-10.md).

**MATH Level 5, 200 problems, one answer each, `max_tokens` 16000.**

| Model | Run | Accuracy | 95% CI | Cost | Cost per correct | Mean output tokens |
|---|---|---|---|---|---|---|
| Claude Haiku 4.5 | Dec | 93.5% | 90.0 to 96.5% | $4.00 | $0.0214 | 3,962 |
| Claude Haiku 5.5 | Nov | 98.5% | 96.5 to 100% | $0.10 | $0.0005 | 980 |
| Claude Sonnet 5 | Dec | 98.0% | 96.0 to 99.5% | $2.67 | $0.0136 | 1,293 |
| Claude Sonnet 5.5 | Nov | 100.0% | 100 to 100% | $1.06 | $0.0053 | 492 |
| Claude Opus 5 | Dec | 99.5% | 98.5 to 100% | $4.05 | $0.0203 | 769 |
| Claude Opus 5.5 | Nov | 100.0% | 100 to 100% | $2.79 | $0.0140 | 658 |
| Claude Fable 5.2 | Dec | 100.0% | 100 to 100% | $4.97 | $0.0249 | 581 |

Paired differences (successor minus predecessor): Haiku +5.0 pp (95% CI +1.5 to +9.0,
13 problems only the successor solves against 3 only the predecessor), Sonnet +2.0 pp
(+0.5 to +4.0; 4 against 0), Opus +0.5 pp (0.0 to +1.5; 1 against 0, not separated),
Fable 5.2 vs Opus 5.5 identical (200/200 each).

**Private held-out set, 50 problems, `max_tokens` 64000.** The November models have 3
answers per problem. For budget reasons the December models have 3 answers on the
first 15 problems and 1 on the other 35 (accuracy counts every answer; majority and
pass@k are per problem).

| Model | Run | Accuracy | 95% CI | Majority | Truncated at 64k | Cost | Cost per correct | Mean output tokens |
|---|---|---|---|---|---|---|---|---|
| Claude Haiku 4.5 | Dec | 53.2% | 38.8 to 67.1% | 48.0% | 8 of 79 | $14.87 | $0.354 | 37,615 |
| Claude Haiku 5.5 | Nov | 96.0% | 92.7 to 98.7% | 100.0% | 0 | $0.33 | $0.0023 | 4,387 |
| Claude Sonnet 5 | Dec | 93.8% | 87.8 to 98.7% | 92.0% | 2 of 80 | $9.11 | $0.122 | 11,366 |
| Claude Sonnet 5.5 | Nov | 96.0% | 91.3 to 99.3% | 96.0% | 0 | $3.14 | $0.0218 | 2,064 |
| Claude Opus 5 | Dec | 100.0% | 100 to 100% | 100.0% | 0 | $9.59 | $0.120 | 4,771 |
| Claude Opus 5.5 | Nov | 97.3% | 94.0 to 100% | 98.0% | 0 | $5.52 | $0.0378 | 1,815 |
| Claude Fable 5.2 | Dec | 100.0% | 100 to 100% | 100.0% | 0 | $3.63 | $0.0725 | 1,787 |

Paired differences: Haiku +42.8 pp (+29.0 to +57.4; 26 problems only Haiku 5.5
solves, none the other way), Sonnet +2.2 pp (-3.4 to +8.5, not separated), Opus
-2.7 pp (-6.0 to 0.0, not separated: Opus 5 solved all 80 answers, Opus 5.5 missed 4
of 150). Fable 5.2 (one answer on all 50 problems, run last) vs Opus 5.5: +2.7 pp
(0.0 to +6.0, not separated; the one problem Opus 5.5 missed by majority, Fable 5.2
solves); vs Opus 5: 0.0 pp on the same 50 problems, both 50 of 50.

What separates the generations, and what does not:

- **The Haiku generation is the one real jump.** Haiku 4.5 collapses on the private
  set (26 of 50 problems lost; 8 answers hit the 64k cap even with a 60k thinking
  budget) and is 5 points behind on MATH Level 5. Haiku 5.5 is also 150x cheaper per
  correct answer here, because Haiku 4.5 spends about 37k tokens per answer and costs
  10x more per token.
- **Sonnet 5 to 5.5 is a small, real gain on MATH Level 5** (interval excludes zero)
  **and not resolvable on the private set** with 50 problems. Sonnet 5 shows a
  specific failure mode: on 6 problems it answered with no visible reasoning at all
  (3 to 31 output tokens, adaptive thinking decided not to think) and was wrong each
  time; Sonnet 5.5 never did this.
- **Opus 5, Opus 5.5 and Fable 5.2 are indistinguishable on exact-answer sets at
  this level.** All three are at or near the ceiling; Opus 5 even scored 100% on the
  private set. What changed between Opus 5 and 5.5 is price ($5/$25 to $4/$20 per
  MTok) and output length (4.8k to 1.8k tokens per private answer), so the cost per
  correct answer fell by two thirds. Fable 5.2 buys nothing here: same 200/200 on
  MATH and 50/50 on the private set, at 1.8x the price of Opus 5.5 (its private
  answers are as short as Opus 5.5's, 1.8k tokens, so the cost per correct answer is
  about 2x). Separating these three needs harder material; the proof
  benchmark in `llm-math-proof-eval` does separate Opus 5 from Opus 5.5.
- **Grading matters at this resolution.** Three grader fixes were needed before the
  older models were compared fairly (restated names such as `\boxed{CE = 5/2}`,
  degree signs, markdown leaking into the box): 10 verdicts of the December models
  flipped to correct, none of the November ones. One known false negative remains
  (Haiku 4.5 wrote `{y : y >= 0}` for `[0, \infty)`); every other miss was checked by
  hand and is a real error or a truncation.
- **Caveats.** One answer instead of three on 35 of the 50 private problems for the
  December models; Haiku 4.5 ran with a fixed 60k thinking budget (it predates
  adaptive thinking), so its token use and cost are not what adaptive effort would
  give; both public sets are saturated for the top tier, so they measure cost, not
  capability, there.

The December runs cost $52.78 at list prices (MATH Level 5 $15.55, private set
$37.20 of which $10.20 are the second and third answers on the first 15 problems from
a 3-sample run stopped for budget, smoke test $0.03), computed from the API-reported
usage of every call.

## Layout

```
config/models.yaml      model ids, params, per-token pricing (VERIFY prices)
data/own/               custom problem set (JSONL)
data/PRIVATE_SET.md     held-out set: hash commitment and method (problems gitignored)
src/harness/datasets.py load GSM8K / MATH / own_es -> unified Problem
src/harness/models.py   Anthropic client wrapper + cost tracking
src/harness/grading.py  answer extraction + exact/numeric/symbolic checks
src/harness/runner.py   problems x models, concurrency, cache, resume
src/harness/report.py   aggregate raw results -> metrics
src/harness/regrade.py  re-grade saved records offline after a grader fix
src/harness/dashboard.py static HTML dashboard
src/cli.py              run / regrade / report / dashboard
scripts/compare_generations.py  bootstrap CIs and paired generation differences
results/generation_comparison_2026-12-10.{md,json}  Nov vs Dec 2026 comparison
tests/                  grading and model-config unit tests
```

## Cost control

- Thinking is on for every model and billed as output tokens. The Claude 5.x models
  think adaptively when the parameter is omitted (it cannot be disabled on Opus 5.5);
  Claude 4.6 to 4.8 get an explicit `{type: adaptive}`; the Claude 4.5 models get
  `{type: enabled, budget_tokens: max_tokens - 4000}` (see `thinking` in
  `config/models.yaml`). Each model runs at its default effort level.
- Transient API errors (429, 5xx, 529, connection drops) are retried with backoff,
  so a long sweep survives rate limits.
- `--limit N` caps problems per dataset; start small.
- Responses are cached by `(model, prompt, params)` hash, so re-runs are free.
- Every run prints a running cost estimate and stops if `--max-cost` is exceeded:
  queued calls are cancelled, and only calls already in flight (at most
  `--concurrency`) finish. Their responses are cached, so a re-run records them free.
  A capped run exits with status 2, so `&&` chains and `scripts/run_all.sh` stop.

## License

MIT — see `LICENSE`.
