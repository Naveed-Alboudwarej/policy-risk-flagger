"""Benchmark the scorer on the labelled sentences and write reports/eval_report.md.

A sentence is predicted risky when any category reaches the threshold. Labels
carry one "true category"; a true positive counts as correctly categorised when
that category is among those predicted.
"""
from __future__ import annotations

import json
import sys

from src.paths import EVAL_FILE, REPORTS_DIR, TAXONOMY_FILE
from src.scorer import Scorer

SWEEP = [1.0, 1.5, 2.0, 2.5, 3.0]
# First run of the frozen v1 taxonomy, before any change informed by the labels.
BASELINE_FILE = REPORTS_DIR / "eval_baseline.json"


def predict(scorer: Scorer, items: list[dict]) -> list[dict]:
    rows = []
    for item in items:
        scored = scorer.score(item["text"])
        rows.append({**item, "predicted": scored.is_risky, "predicted_categories": scored.categories,
                     "score": scored.score, "matched": scored.matched_terms,
                     "category_scores": scored.category_scores})
    return rows


def metrics(rows: list[dict]) -> dict:
    tp = sum(r["is_risky"] and r["predicted"] for r in rows)
    fp = sum(not r["is_risky"] and r["predicted"] for r in rows)
    fn = sum(r["is_risky"] and not r["predicted"] for r in rows)
    tn = len(rows) - tp - fp - fn
    recall = tp / (tp + fn) if tp + fn else 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "recall": round(recall, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def evaluate(scorer: Scorer | None = None) -> dict:
    scorer = scorer or Scorer()
    items = json.loads(EVAL_FILE.read_text(encoding="utf-8"))["sentences"]
    rows = predict(scorer, items)
    by_category = {}
    for name, label in scorer.labels.items():
        group = [r for r in rows if r["is_risky"] and r["category"] == name]
        by_category[name] = {
            "label": label, "n": len(group),
            "flagged": sum(r["predicted"] for r in group),
            "right_category": sum(name in r["predicted_categories"] for r in group)}
    threshold = scorer.threshold
    sweep = []
    for value in SWEEP:
        scorer.threshold = value
        sweep.append({"threshold": value, **metrics(predict(scorer, items))})
    scorer.threshold = threshold
    return {"threshold": threshold, "n": len(rows), "overall": metrics(rows),
            "by_category": by_category, "sweep": sweep, "rows": rows}


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _errors(rows: list[dict], empty: str) -> list[str]:
    if not rows:
        return [empty, ""]
    lines = []
    for r in rows:
        lines += [f"**#{r['id']} · {r['document']}** (score {r['score']}, "
                  f"true category: {r['category'] or 'none'})",
                  f"> {r['text']}",
                  f"- Label rationale: {r['rationale']}",
                  f"- Matched: {', '.join(r['matched']) or 'nothing at or above threshold'}",
                  f"- Category scores: {r['category_scores'] or 'none'}", ""]
    return lines


def render_report(result: dict, baseline: dict) -> str:
    m, rows = result["overall"], result["rows"]
    risky = sum(r["is_risky"] for r in rows)
    lines = [
        "# Evaluation report", "",
        "Labels were curated and written by an AI assistant, not verified by a human or lawyer. "
        "The set is small and these figures are indicative only.", "",
        f"**{result['n']} sentences** ({risky} risky, {result['n'] - risky} benign), "
        f"threshold **{result['threshold']}**.", "",
        "## Results", "",
        "| Run | Recall | Precision | F1 |", "|---|---|---|---|",
        f"| Baseline: taxonomy v1, frozen before labelling | {baseline['recall']:.3f} | "
        f"{baseline['precision']:.3f} | {baseline['f1']:.3f} |",
        f"| **Current** | **{m['recall']:.3f}** | **{m['precision']:.3f}** | **{m['f1']:.3f}** |", "",
        "The baseline is the more honest estimate of performance on new text. Any improvement over it "
        "comes from changes made after seeing errors on these same sentences (in-sample, optimistic).", "",
        "## Confusion matrix", "",
        "| | Predicted risky | Predicted benign |", "|---|---|---|",
        f"| **Actually risky** | {m['tp']} (TP) | {m['fn']} (FN) |",
        f"| **Actually benign** | {m['fp']} (FP) | {m['tn']} (TN) |", "",
        "## By category (risky sentences only)", "",
        "| Category | Sentences | Flagged | Flagged with the right category |", "|---|---|---|---|",
    ]
    lines += [f"| {_cell(c['label'])} | {c['n']} | {c['flagged']} | {c['right_category']} |"
              for c in result["by_category"].values()]
    lines += ["", "## Threshold sweep (recall vs precision)", "",
              "| Threshold | Recall | Precision | F1 | FP | FN |", "|---|---|---|---|---|---|"]
    lines += [f"| {s['threshold']} | {s['recall']:.3f} | {s['precision']:.3f} | {s['f1']:.3f} "
              f"| {s['fp']} | {s['fn']} |" for s in result["sweep"]]
    lines += ["", "A lower threshold lets single weak hints flag a sentence, which raises recall and costs "
              "precision. A higher one requires a high-signal phrase or several clear ones.", "",
              "## False negatives (risky, missed)", ""]
    lines += _errors([r for r in rows if r["is_risky"] and not r["predicted"]], "None.")
    lines += ["## False positives (benign, flagged)", ""]
    lines += _errors([r for r in rows if not r["is_risky"] and r["predicted"]], "None.")
    return "\n".join(lines)


def main() -> int:
    if not EVAL_FILE.exists() or not TAXONOMY_FILE.exists():
        print("error: need data/eval_sentences.json and config/taxonomy.json", file=sys.stderr)
        return 1
    result = evaluate()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    if not BASELINE_FILE.exists():
        BASELINE_FILE.write_text(json.dumps(result["overall"], indent=1), encoding="utf-8")
    baseline = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    (REPORTS_DIR / "eval_report.md").write_text(render_report(result, baseline), encoding="utf-8")
    summary = {k: result[k] for k in ("threshold", "n", "overall", "by_category", "sweep")}
    (REPORTS_DIR / "eval_metrics.json").write_text(
        json.dumps({**summary, "baseline": baseline}, indent=1), encoding="utf-8")
    m = result["overall"]
    print(f"  recall {m['recall']:.3f}  precision {m['precision']:.3f}  F1 {m['f1']:.3f}  "
          f"(TP {m['tp']}, FP {m['fp']}, FN {m['fn']}, TN {m['tn']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
