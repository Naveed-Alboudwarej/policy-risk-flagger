"""Benchmark the scorer and write reports/eval_report.md and eval_metrics.json.

Three labelled sets are scored with two taxonomies:
  holdout    150 random sentences labelled after the rules were fixed; never tuned on.
  dev        150 random sentences used to tune the current rules.
  benchmark  40 balanced, hand-picked sentences; also used to tune.
  v1         the taxonomy frozen before any sentence was labelled.
  current    config/taxonomy.json.

A sentence is predicted risky when any category reaches the threshold. A true
positive counts as correctly categorised when its labelled category is among
those predicted.
"""
from __future__ import annotations

import json
import sys

from src.paths import (DEV_FILE, EVAL_FILE, DEV_FILE, HOLDOUT_FILE, REPORTS_DIR, TAXONOMY_FILE,
                       TAXONOMY_V1_FILE)
from src.scorer import Scorer

SWEEP = [1.0, 1.5, 2.0, 2.5, 3.0]


def load_items(path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["sentences"]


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
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "n": len(rows),
            "recall": round(recall, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def by_category(scorer: Scorer, rows: list[dict]) -> dict:
    table = {}
    for name, label in scorer.labels.items():
        group = [r for r in rows if r["is_risky"] and r["category"] == name]
        table[name] = {"label": label, "n": len(group),
                       "flagged": sum(r["predicted"] for r in group),
                       "right_category": sum(name in r["predicted_categories"] for r in group)}
    return table


def evaluate_set(scorer: Scorer, items: list[dict]) -> dict:
    rows = predict(scorer, items)
    threshold = scorer.threshold
    sweep = []
    for value in SWEEP:
        scorer.threshold = value
        sweep.append({"threshold": value, **metrics(predict(scorer, items))})
    scorer.threshold = threshold
    return {"overall": metrics(rows), "by_category": by_category(scorer, rows),
            "sweep": sweep, "rows": rows}


def evaluate() -> dict:
    current, first = Scorer(path=TAXONOMY_FILE), Scorer(path=TAXONOMY_V1_FILE)
    sets = {"holdout": load_items(HOLDOUT_FILE), "dev": load_items(DEV_FILE),
            "benchmark": load_items(EVAL_FILE)}
    return {"threshold": current.threshold,
            "current": {name: evaluate_set(current, items) for name, items in sets.items()},
            "v1": {name: evaluate_set(first, items) for name, items in sets.items()}}


def _errors(rows: list[dict]) -> list[str]:
    if not rows:
        return ["None.", ""]
    lines = []
    for r in rows:
        lines += [f"**#{r['id']} · {r['document']}** (score {r['score']}, "
                  f"labelled: {r['category'] or 'benign'})",
                  f"> {r['text']}",
                  f"- Matched: {', '.join(r['matched']) or 'nothing at or above threshold'}",
                  f"- Category scores: {r['category_scores'] or 'none'}", ""]
    return lines


def _set_section(title: str, result: dict) -> list[str]:
    m, rows = result["overall"], result["rows"]
    lines = [f"## {title}", "", "### Confusion matrix (current)", "",
             "| | Predicted risky | Predicted benign |", "|---|---|---|",
             f"| **Labelled risky** | {m['tp']} (TP) | {m['fn']} (FN) |",
             f"| **Labelled benign** | {m['fp']} (FP) | {m['tn']} (TN) |", "",
             "### By category (risky sentences only)", "",
             "| Category | Sentences | Flagged | With the right category |", "|---|---|---|---|"]
    lines += [f"| {c['label']} | {c['n']} | {c['flagged']} | {c['right_category']} |"
              for c in result["by_category"].values()]
    lines += ["", "### Threshold sweep (current)", "",
              "| Threshold | Recall | Precision | F1 | FP | FN |", "|---|---|---|---|---|---|"]
    lines += [f"| {s['threshold']} | {s['recall']:.3f} | {s['precision']:.3f} | {s['f1']:.3f} "
              f"| {s['fp']} | {s['fn']} |" for s in result["sweep"]]
    lines += ["", "### False negatives (risky, missed)", ""]
    lines += _errors([r for r in rows if r["is_risky"] and not r["predicted"]])
    lines += ["### False positives (benign, flagged)", ""]
    lines += _errors([r for r in rows if not r["is_risky"] and r["predicted"]])
    return lines


def render_report(result: dict) -> str:
    holdout = result["current"]["holdout"]["overall"]
    first = result["v1"]["holdout"]["overall"]
    lines = [
        "# Evaluation report", "",
        "All labels were written by an AI assistant that also wrote the rules. They have not been "
        "verified by a human or a lawyer. The sets are small (about 20 risky sentences each), so "
        "one sentence moves recall by about 0.05. Treat the figures as indicative.", "",
        f"**Headline, on unseen random sentences: recall {holdout['recall']:.2f}, "
        f"precision {holdout['precision']:.2f}, F1 {holdout['f1']:.2f}** "
        f"(threshold {result['threshold']}).", "",
        "## Summary", "",
        "| Set | Used to tune current rules? | Taxonomy | Recall | Precision | F1 |",
        "|---|---|---|---|---|---|",
    ]
    for name, label, tuned in (("holdout", "Holdout (150 random)", "No"),
                               ("dev", "Development (150 random)", "Yes"),
                               ("benchmark", "Benchmark (40 picked)", "Yes")):
        for version, description in (("v1", "v1, frozen"), ("current", "current")):
            m = result[version][name]["overall"]
            lines.append(f"| {label} | {tuned} | {description} | {m['recall']:.3f} | "
                         f"{m['precision']:.3f} | {m['f1']:.3f} |")
    lines += [
        "",
        "- **Only the holdout rows estimate performance on new text.** The high development and "
        "benchmark scores come from fitting rules to those sentences; the gap between them and the "
        "holdout is the size of that overfitting.",
        "- The benchmark is half risky, far above the rate in real documents, which also flatters "
        "its precision.",
        f"- On the holdout, v1 scores recall {first['recall']:.2f} and precision "
        f"{first['precision']:.2f}, against {holdout['recall']:.2f} and "
        f"{holdout['precision']:.2f} for the current rules.",
        "",
        "## Recall versus precision", "",
        "A missed clause is worse for the reader than an extra one to skim, so recall is the metric "
        "to watch. A lower threshold lets single clear hints or combinations of weak ones flag a "
        "sentence. The default threshold was chosen before the holdout was scored and was not moved "
        "to suit it. The app's sensitivity control lets a reader pick another point on the holdout "
        "sweep below.", "",
    ]
    lines += _set_section("Holdout set", result["current"]["holdout"])
    lines += _set_section("Development set (in-sample)", result["current"]["dev"])
    lines += _set_section("Benchmark set (in-sample)", result["current"]["benchmark"])
    return "\n".join(lines)


def main() -> int:
    needed = [EVAL_FILE, HOLDOUT_FILE, TAXONOMY_FILE, TAXONOMY_V1_FILE]
    missing = [str(p) for p in needed if not p.exists()]
    if missing:
        print("error: missing " + ", ".join(missing), file=sys.stderr)
        return 1
    result = evaluate()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "eval_report.md").write_text(render_report(result), encoding="utf-8")
    summary = {"threshold": result["threshold"]}
    for version in ("v1", "current"):
        summary[version] = {name: {k: v for k, v in data.items() if k != "rows"}
                            for name, data in result[version].items()}
    (REPORTS_DIR / "eval_metrics.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    for name in ("holdout", "dev", "benchmark"):
        for version in ("v1", "current"):
            m = result[version][name]["overall"]
            print(f"  {name:<10} {version}  recall {m['recall']:.3f}  precision {m['precision']:.3f}  "
                  f"F1 {m['f1']:.3f}  (TP {m['tp']}, FP {m['fp']}, FN {m['fn']}, TN {m['tn']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
