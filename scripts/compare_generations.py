"""Generation comparison with bootstrap confidence intervals.

Reads results/raw/<dataset>.jsonl and, for every model, reports accuracy with a 95%
bootstrap interval (resampling problems, so repeated samples of one problem move
together), the majority-of-k and all-k-correct rates on repeated-sample sets, cost,
output length and truncations. Then, for each predecessor -> successor pair, a paired
bootstrap of the accuracy difference on the same problems, and the number of problems
where exactly one of the two is right (the McNemar discordant pairs).

Offline; no API calls.

    python scripts/compare_generations.py                       # private + math
    python scripts/compare_generations.py --datasets private    # one set
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "results" / "raw"
OUT_MD = ROOT / "results" / "generation_comparison_2026-12-10.md"
OUT_JSON = ROOT / "results" / "generation_comparison_2026-12-10.json"

LABELS = {
    "haiku45": "Claude Haiku 4.5", "haiku": "Claude Haiku 5.5",
    "sonnet46": "Claude Sonnet 4.6", "sonnet5": "Claude Sonnet 5", "sonnet": "Claude Sonnet 5.5",
    "opus48": "Claude Opus 4.8", "opus5": "Claude Opus 5", "opus": "Claude Opus 5.5",
    "fable52": "Claude Fable 5.2",
}
ORDER = ["haiku45", "haiku", "sonnet46", "sonnet5", "sonnet", "opus48", "opus5", "opus", "fable52"]
# predecessor -> successor, same tier
PAIRS = [("haiku45", "haiku"), ("sonnet46", "sonnet5"), ("sonnet5", "sonnet"),
         ("opus48", "opus5"), ("opus5", "opus"), ("opus", "fable52"), ("opus5", "fable52")]
B = 10_000
SEED = 20261210


def load(dataset: str) -> list[dict]:
    p = RAW_DIR / f"{dataset}.jsonl"
    if not p.exists():
        return []
    rows = []
    with open(p, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def per_problem(rows: list[dict]) -> dict[str, dict[str, list[bool]]]:
    """model -> uid -> [correct per sample]"""
    out: dict[str, dict[str, list[bool]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        out[r["model_alias"]][r["uid"]].append(bool(r["correct"]))
    return out


def acc_of(pp: dict[str, list[bool]], uids: list[str]) -> float:
    """accuracy over all answers of the chosen problems (a problem counts once per sample)"""
    n = c = 0
    for u in uids:
        xs = pp[u]
        n += len(xs)
        c += sum(xs)
    return c / n if n else 0.0


def bootstrap_ci(pp: dict[str, list[bool]], uids: list[str], rng: random.Random):
    k = len(uids)
    vals = []
    for _ in range(B):
        sample = [uids[rng.randrange(k)] for _ in range(k)]
        vals.append(acc_of(pp, sample))
    vals.sort()
    return vals[int(0.025 * B)], vals[int(0.975 * B) - 1]


def paired_bootstrap(pa, pb, uids: list[str], rng: random.Random):
    k = len(uids)
    diffs = []
    for _ in range(B):
        sample = [uids[rng.randrange(k)] for _ in range(k)]
        diffs.append(acc_of(pb, sample) - acc_of(pa, sample))
    diffs.sort()
    return diffs[int(0.025 * B)], diffs[int(0.975 * B) - 1]


def model_stats(rows: list[dict], alias: str, pp: dict[str, list[bool]]) -> dict:
    rs = [r for r in rows if r["model_alias"] == alias]
    uids = sorted(pp)
    answers = sum(len(pp[u]) for u in uids)
    k = max(len(pp[u]) for u in uids)
    k_min = min(len(pp[u]) for u in uids)
    k_label = str(k) if k == k_min else f"{k_min}-{k}"
    dates = sorted({str(r.get("ts", ""))[:10] or "2026-11-02" for r in rs})
    return {
        "alias": alias, "label": LABELS.get(alias, alias),
        "model_id": rs[0]["model_id"], "run_dates": dates,
        "problems": len(uids), "answers": answers, "samples": k, "samples_label": k_label,
        "accuracy": acc_of(pp, uids),
        "majority": sum(sum(pp[u]) * 2 > len(pp[u]) for u in uids) / len(uids),
        "all_correct": sum(all(pp[u]) for u in uids) / len(uids),
        "pass_at_k": sum(any(pp[u]) for u in uids) / len(uids),
        "cost_usd": sum(float(r["cost_usd"]) for r in rs),
        "cost_per_correct": (sum(float(r["cost_usd"]) for r in rs)
                             / max(1, sum(int(r["correct"]) for r in rs))),
        "mean_output_tokens": sum(int(r["output_tokens"]) for r in rs) / len(rs),
        "truncated": sum(r.get("stop_reason") == "max_tokens" for r in rs),
        "refusals": sum(r.get("stop_reason") == "refusal" for r in rs),
    }


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def compare(dataset: str, rng: random.Random) -> tuple[list[str], dict]:
    rows = load(dataset)
    if not rows:
        return [f"## {dataset}: no results", ""], {}
    pp_all = per_problem(rows)
    aliases = [a for a in ORDER if a in pp_all] + sorted(a for a in pp_all if a not in ORDER)
    stats = {}
    lines = [f"## Dataset `{dataset}`", "",
             "| Model | Run | Problems x samples | Accuracy | 95% bootstrap CI | "
             "Majority of k | All k correct | pass@k | Cost | Cost per correct | "
             "Mean output tokens | Truncated |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in aliases:
        st = model_stats(rows, a, pp_all[a])
        lo, hi = bootstrap_ci(pp_all[a], sorted(pp_all[a]), rng)
        st["ci95"] = [lo, hi]
        stats[a] = st
        run = "Nov 2026" if st["run_dates"] == ["2026-11-02"] else \
              ("Dec 2026" if all(d.startswith("2026-12") for d in st["run_dates"]) else "mixed")
        lines.append(
            f"| {st['label']} | {run} | {st['problems']} x {st['samples_label']} | {pct(st['accuracy'])} | "
            f"{pct(lo)} to {pct(hi)} | {pct(st['majority'])} | {pct(st['all_correct'])} | "
            f"{pct(st['pass_at_k'])} | ${st['cost_usd']:.2f} | ${st['cost_per_correct']:.4f} | "
            f"{st['mean_output_tokens']:,.0f} | {st['truncated']} |")

    pairs_out = []
    lines += ["", "Paired comparison (same problems; the difference is successor minus "
                  "predecessor, resampling problems):", "",
              "| Predecessor | Successor | Common problems | Accuracy difference | 95% CI of difference | "
              "Problems only predecessor solves | Problems only successor solves | Separated? |",
              "|---|---|---|---|---|---|---|---|"]
    for a, b in PAIRS:
        if a not in pp_all or b not in pp_all:
            continue
        uids = sorted(set(pp_all[a]) & set(pp_all[b]))
        if not uids:
            continue
        d = acc_of(pp_all[b], uids) - acc_of(pp_all[a], uids)
        lo, hi = paired_bootstrap(pp_all[a], pp_all[b], uids, rng)
        # discordant problems on the majority verdict
        maj = lambda xs: sum(xs) * 2 > len(xs)  # noqa: E731
        only_a = sum(maj(pp_all[a][u]) and not maj(pp_all[b][u]) for u in uids)
        only_b = sum(maj(pp_all[b][u]) and not maj(pp_all[a][u]) for u in uids)
        sep = "yes" if (lo > 0 or hi < 0) else "no"
        pairs_out.append({"predecessor": a, "successor": b, "problems": len(uids),
                          "diff": d, "ci95": [lo, hi], "only_predecessor": only_a,
                          "only_successor": only_b, "separated": sep == "yes"})
        lines.append(f"| {LABELS[a]} | {LABELS[b]} | {len(uids)} | {100 * d:+.1f} pp | "
                     f"{100 * lo:+.1f} to {100 * hi:+.1f} pp | {only_a} | {only_b} | {sep} |")
    lines.append("")
    return lines, {"models": stats, "pairs": pairs_out}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", default="private,math")
    a = ap.parse_args()
    rng = random.Random(SEED)
    md = ["# Generation comparison (Nov vs Dec 2026)", "",
          f"Bootstrap: {B:,} resamples of problems, seed {SEED}. Accuracy counts every "
          "answer (k samples per problem); majority and all-k are per problem. "
          "November rows are the 2 Nov 2026 runs of the Claude 5.5 models; December rows "
          "are the 10 Dec 2026 runs of their predecessors and of Claude Fable 5.2, with the "
          "same prompts, caps and grader (every record was re-graded with the current grader).",
          ""]
    out = {}
    for ds in a.datasets.split(","):
        lines, data = compare(ds.strip(), rng)
        md += lines
        out[ds.strip()] = data
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n".join(md))
    print(f"[compare] -> {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
