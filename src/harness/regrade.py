"""Re-grade every raw record from its saved `output_text` with the current grader.

Grader fixes must apply to old and new runs alike, or a fix would favour whichever
model ran last. This rewrites results/raw/*.jsonl in place (keeping a `.pre-regrade`
copy next to each file) and prints every verdict that changed. No API calls.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import grading

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "results" / "raw"


def regrade_file(path: Path, dry_run: bool = False) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    flips = []
    for r in rows:
        v = grading.grade(r.get("output_text", ""), r["answer_ref"])
        if bool(v.correct) != bool(r["correct"]) or v.extracted != r["answer_extracted"]:
            if bool(v.correct) != bool(r["correct"]):
                flips.append({"file": path.name, "uid": r["uid"], "model": r["model_id"],
                              "sample": r.get("sample", 0), "was": r["correct"],
                              "now": v.correct, "extracted": v.extracted,
                              "ref": r["answer_ref"]})
            r["correct"] = v.correct
            r["grade_method"] = v.method
            r["answer_extracted"] = v.extracted
    if not dry_run:
        backup = path.with_suffix(path.suffix + ".pre-regrade")
        if not backup.exists():
            shutil.copyfile(path, backup)
        with open(path, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return flips


def regrade_all(dry_run: bool = False) -> list[dict]:
    flips: list[dict] = []
    for p in sorted(RAW_DIR.glob("*.jsonl")):
        flips.extend(regrade_file(p, dry_run=dry_run))
    for fl in flips:
        arrow = "wrong -> correct" if fl["now"] else "correct -> wrong"
        print(f"[regrade] {fl['file']} {fl['uid']} {fl['model']} s{fl['sample']}: {arrow} "
              f"(extracted={fl['extracted']!r}, ref={fl['ref']!r})")
    print(f"[regrade] {len(flips)} verdict(s) changed{' (dry run)' if dry_run else ''}")
    return flips
