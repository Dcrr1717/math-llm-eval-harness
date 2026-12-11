# Generation comparison (Nov vs Dec 2026)

Bootstrap: 10,000 resamples of problems, seed 20261210. Accuracy counts every answer (k samples per problem); majority and all-k are per problem. November rows are the 2 Nov 2026 runs of the Claude 5.5 models; December rows are the 10 Dec 2026 runs of their predecessors and of Claude Fable 5.2, with the same prompts, caps and grader (every record was re-graded with the current grader).

## Dataset `private`

| Model | Run | Problems x samples | Accuracy | 95% bootstrap CI | Majority of k | All k correct | pass@k | Cost | Cost per correct | Mean output tokens | Truncated |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 4.5 | Dec 2026 | 50 x 1-3 | 53.2% | 38.8% to 67.1% | 48.0% | 46.0% | 54.0% | $14.87 | $0.3540 | 37,615 | 8 |
| Claude Haiku 5.5 | Nov 2026 | 50 x 3 | 96.0% | 92.7% to 98.7% | 100.0% | 88.0% | 100.0% | $0.33 | $0.0023 | 4,387 | 0 |
| Claude Sonnet 5 | Dec 2026 | 50 x 1-3 | 93.8% | 87.8% to 98.7% | 92.0% | 90.0% | 92.0% | $9.11 | $0.1215 | 11,366 | 2 |
| Claude Sonnet 5.5 | Nov 2026 | 50 x 3 | 96.0% | 91.3% to 99.3% | 96.0% | 92.0% | 100.0% | $3.14 | $0.0218 | 2,064 | 0 |
| Claude Opus 5 | Dec 2026 | 50 x 1-3 | 100.0% | 100.0% to 100.0% | 100.0% | 100.0% | 100.0% | $9.59 | $0.1199 | 4,771 | 0 |
| Claude Opus 5.5 | Nov 2026 | 50 x 3 | 97.3% | 94.0% to 100.0% | 98.0% | 94.0% | 100.0% | $5.52 | $0.0378 | 1,815 | 0 |
| Claude Fable 5.2 | Dec 2026 | 50 x 1 | 100.0% | 100.0% to 100.0% | 100.0% | 100.0% | 100.0% | $3.63 | $0.0725 | 1,787 | 0 |

Paired comparison (same problems; the difference is successor minus predecessor, resampling problems):

| Predecessor | Successor | Common problems | Accuracy difference | 95% CI of difference | Problems only predecessor solves | Problems only successor solves | Separated? |
|---|---|---|---|---|---|---|---|
| Claude Haiku 4.5 | Claude Haiku 5.5 | 50 | +42.8 pp | +29.0 to +57.4 pp | 0 | 26 | yes |
| Claude Sonnet 5 | Claude Sonnet 5.5 | 50 | +2.2 pp | -3.4 to +8.5 pp | 1 | 3 | no |
| Claude Opus 5 | Claude Opus 5.5 | 50 | -2.7 pp | -6.0 to +0.0 pp | 1 | 0 | no |
| Claude Opus 5.5 | Claude Fable 5.2 | 50 | +2.7 pp | +0.0 to +6.0 pp | 0 | 1 | no |
| Claude Opus 5 | Claude Fable 5.2 | 50 | +0.0 pp | +0.0 to +0.0 pp | 0 | 0 | no |

## Dataset `math`

| Model | Run | Problems x samples | Accuracy | 95% bootstrap CI | Majority of k | All k correct | pass@k | Cost | Cost per correct | Mean output tokens | Truncated |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 4.5 | Dec 2026 | 200 x 1 | 93.5% | 90.0% to 97.0% | 93.5% | 93.5% | 93.5% | $4.00 | $0.0214 | 3,962 | 0 |
| Claude Haiku 5.5 | Nov 2026 | 200 x 1 | 98.5% | 96.5% to 100.0% | 98.5% | 98.5% | 98.5% | $0.10 | $0.0005 | 980 | 0 |
| Claude Sonnet 5 | Dec 2026 | 200 x 1 | 98.0% | 96.0% to 99.5% | 98.0% | 98.0% | 98.0% | $2.67 | $0.0136 | 1,293 | 0 |
| Claude Sonnet 5.5 | Nov 2026 | 200 x 1 | 100.0% | 100.0% to 100.0% | 100.0% | 100.0% | 100.0% | $1.06 | $0.0053 | 492 | 0 |
| Claude Opus 5 | Dec 2026 | 200 x 1 | 99.5% | 98.5% to 100.0% | 99.5% | 99.5% | 99.5% | $4.05 | $0.0203 | 769 | 0 |
| Claude Opus 5.5 | Nov 2026 | 200 x 1 | 100.0% | 100.0% to 100.0% | 100.0% | 100.0% | 100.0% | $2.79 | $0.0140 | 658 | 0 |
| Claude Fable 5.2 | Dec 2026 | 200 x 1 | 100.0% | 100.0% to 100.0% | 100.0% | 100.0% | 100.0% | $4.97 | $0.0249 | 581 | 0 |

Paired comparison (same problems; the difference is successor minus predecessor, resampling problems):

| Predecessor | Successor | Common problems | Accuracy difference | 95% CI of difference | Problems only predecessor solves | Problems only successor solves | Separated? |
|---|---|---|---|---|---|---|---|
| Claude Haiku 4.5 | Claude Haiku 5.5 | 200 | +5.0 pp | +1.5 to +9.0 pp | 3 | 13 | yes |
| Claude Sonnet 5 | Claude Sonnet 5.5 | 200 | +2.0 pp | +0.5 to +4.0 pp | 0 | 4 | yes |
| Claude Opus 5 | Claude Opus 5.5 | 200 | +0.5 pp | +0.0 to +1.5 pp | 0 | 1 | no |
| Claude Opus 5.5 | Claude Fable 5.2 | 200 | +0.0 pp | +0.0 to +0.0 pp | 0 | 0 | no |
| Claude Opus 5 | Claude Fable 5.2 | 200 | +0.5 pp | +0.0 to +1.5 pp | 0 | 1 | no |

