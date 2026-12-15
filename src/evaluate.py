"""Benchmark the scorer and write reports/eval_report.md and eval_metrics.json.

Labelled sets:
  test       400 random sentences from documents first downloaded after the v4
             rules were committed. Untouched when v4 was scored; its errors have
             been read since, so later rules are not measured on unseen text.
  holdout    150 random sentences; the untouched set for v3, audited and then used
             for tuning.
  dev        150 random sentences used for tuning.
  benchmark  40 balanced, hand-picked sentences used for tuning.

Taxonomies:
  v1         frozen before any sentence was labelled.
  v3         before the concept frames.
  v4         the last rules scored on the test set while it was untouched.
  current    config/taxonomy.json (v5, clause-level negation and carve-outs).

A sentence is predicted risky when any category reaches the threshold. A true
positive counts as correctly categorised when its labelled category is among
those predicted.
"""
from __future__ import annotations

import json
import math
import sys

from src.paths import (DEV_FILE, EVAL_FILE, HOLDOUT_FILE, REPORTS_DIR, TAXONOMY_FILE,
                       TAXONOMY_V1_FILE, TAXONOMY_V3_FILE, TAXONOMY_V4_FILE, TEST_FILE)
from src.scorer import Scorer

SWEEP = [1.0, 1.5, 2.0, 2.5, 3.0]
TARGET_RECALL = 0.80
# name, description, file, used to tune the current rules?
SETS = [("test", "Test (400 random, documents never tuned on)", TEST_FILE, "No"),
        ("holdout", "Former holdout (150 random)", HOLDOUT_FILE, "Yes"),
        ("dev", "Development (150 random)", DEV_FILE, "Yes"),
        ("benchmark", "Benchmark (40 picked)", EVAL_FILE, "Yes")]
VERSIONS = [("v1", "v1, first rules", TAXONOMY_V1_FILE),
            ("v3", "v3, before concept frames", TAXONOMY_V3_FILE),
            ("v4", "v4, before negation handling", TAXONOMY_V4_FILE),
            ("current", "v5, current", TAXONOMY_FILE)]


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


def wilson(successes: int, total: int) -> list[float]:
    """95% confidence interval for a proportion."""
    if not total:
        return [0.0, 1.0]
    z, p = 1.96, successes / total
    denominator = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return [round(max(0.0, centre - margin), 3), round(min(1.0, centre + margin), 3)]


def metrics(rows: list[dict]) -> dict:
    tp = sum(r["is_risky"] and r["predicted"] for r in rows)
    fp = sum(not r["is_risky"] and r["predicted"] for r in rows)
    fn = sum(r["is_risky"] and not r["predicted"] for r in rows)
    tn = len(rows) - tp - fp - fn
    recall = tp / (tp + fn) if tp + fn else 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "n": len(rows),
            "recall": round(recall, 3), "precision": round(precision, 3), "f1": round(f1, 3),
            "recall_ci": wilson(tp, tp + fn), "precision_ci": wilson(tp, tp + fp)}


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
    return {"overall": metrics(rows),
            "without_ambiguous": metrics([r for r in rows if "audit" not in r]),
            "by_category": by_category(scorer, rows), "sweep": sweep, "rows": rows}


def evaluate() -> dict:
    items = {name: load_items(path) for name, _, path, _ in SETS}
    scorers = {version: Scorer(path=path) for version, _, path in VERSIONS}
    result = {"threshold": scorers["current"].threshold}
    for version, scorer in scorers.items():
        result[version] = {name: evaluate_set(scorer, data) for name, data in items.items()}
    return result


def _errors(rows: list[dict]) -> list[str]:
    if not rows:
        return ["None.", ""]
    lines = []
    for r in rows:
        flags = "".join(f", {a['flag']}" for a in r.get("audit", []))
        lines += [f"**#{r['id']} · {r['document']}** (score {r['score']}, "
                  f"labelled: {r['category'] or 'benign'}{flags})",
                  f"> {r['text']}",
                  f"- Matched: {', '.join(r['matched']) or 'nothing at or above threshold'}",
                  f"- Category scores: {r['category_scores'] or 'none'}", ""]
    return lines


def _category_table(result: dict, name: str) -> list[str]:
    lines = ["| Category | Sentences | Flagged by v4 | Flagged by current | Current recall | "
             "With the right category |", "|---|---|---|---|---|---|"]
    old, new = result["v4"][name]["by_category"], result["current"][name]["by_category"]
    for key, c in new.items():
        recall = f"{c['flagged'] / c['n']:.2f}" if c["n"] else "n/a"
        lines.append(f"| {c['label']} | {c['n']} | {old[key]['flagged']} | {c['flagged']} | "
                     f"{recall} | {c['right_category']} |")
    return lines


def _sweep_table(result: dict, name: str) -> list[str]:
    lines = ["| Threshold | v4 recall | v4 precision | Current recall | Current precision | "
             "Current F1 | FP | FN |", "|---|---|---|---|---|---|---|---|"]
    for old, new in zip(result["v4"][name]["sweep"], result["current"][name]["sweep"]):
        marker = " (operating)" if new["threshold"] == result["threshold"] else ""
        lines.append(f"| {new['threshold']}{marker} | {old['recall']:.3f} | {old['precision']:.3f} "
                     f"| {new['recall']:.3f} | {new['precision']:.3f} | {new['f1']:.3f} "
                     f"| {new['fp']} | {new['fn']} |")
    return lines


def _set_section(result: dict, name: str, title: str) -> list[str]:
    data = result["current"][name]
    m, rows = data["overall"], data["rows"]
    lines = [f"## {title}", "", "### Confusion matrix (current)", "",
             "| | Predicted risky | Predicted benign |", "|---|---|---|",
             f"| **Labelled risky** | {m['tp']} (TP) | {m['fn']} (FN) |",
             f"| **Labelled benign** | {m['fp']} (FP) | {m['tn']} (TN) |", "",
             "### Recall by category", ""]
    lines += _category_table(result, name)
    lines += ["", "### Thresholds, before and after tuning", ""]
    lines += _sweep_table(result, name)
    lines += ["", "### False negatives (risky, missed)", ""]
    lines += _errors([r for r in rows if r["is_risky"] and not r["predicted"]])
    lines += ["### False positives (benign, flagged)", ""]
    lines += _errors([r for r in rows if not r["is_risky"] and r["predicted"]])
    return lines


def render_report(result: dict) -> str:
    test, now = result["v4"]["test"], result["current"]["test"]["overall"]
    m, clear = test["overall"], test["without_ambiguous"]
    met = "met" if m["recall"] >= TARGET_RECALL else "**not met**"
    lines = [
        "# Evaluation report", "",
        "Labels were not assigned or reviewed by a human or a lawyer, and were produced by the "
        "same process that wrote the rules. Treat the figures as indicative.", "",
        f"**Headline, the last untouched measurement (v4 rules): recall {m['recall']:.2f} "
        f"(95% interval {m['recall_ci'][0]:.2f}-{m['recall_ci'][1]:.2f}), "
        f"precision {m['precision']:.2f} "
        f"({m['precision_ci'][0]:.2f}-{m['precision_ci'][1]:.2f}), F1 {m['f1']:.2f}** "
        f"at threshold {result['threshold']}. The recall target of {TARGET_RECALL:.2f} is {met}.", "",
        f"Leaving out sentences marked ambiguous: recall {clear['recall']:.2f}, precision "
        f"{clear['precision']:.2f} ({clear['n']} sentences).", "",
        f"The current rules (v5) score recall {now['recall']:.2f} and precision "
        f"{now['precision']:.2f} on the same sentences. **That is not an untouched result:** v5 "
        "was written after the errors on this set had been read. Measuring v5 properly needs a "
        "new test set.", "",
        "## Before and after tuning", "",
        "| Set | Used to tune current rules? | Rules | Recall | Precision | F1 |",
        "|---|---|---|---|---|---|",
    ]
    for name, label, _, tuned in SETS:
        for version, description, _ in VERSIONS:
            row = result[version][name]["overall"]
            lines.append(f"| {label} | {tuned} | {description} | {row['recall']:.3f} | "
                         f"{row['precision']:.3f} | {row['f1']:.3f} |")
    lines += [
        "",
        "- **Only the v1, v3 and v4 test rows were measured on unseen text.** The current test "
        "row is close to it but not untouched, and the other sets were used to fit rules.",
        "- The benchmark is half risky, far above the rate in real documents, which flatters its "
        "precision.",
        "",
        "## Operating threshold", "",
        f"The operating threshold is {result['threshold']}. It was chosen on the development sets "
        "before the test set was scored and was not moved afterwards. The app's threshold control "
        "gives access to the other rows below.", "",
        "## Changes after the test set was scored", "",
        "After v4 was scored: \"passed to\" is read as data sharing and a provider paying filing "
        "fees is no longer a cost to the user (neither changed any figure); then v5 replaced the "
        "sentence-wide negation discount with clause-level handling of negation, opt-outs, "
        "protective lead-ins and exceptions. v5 was designed on hand-written sentences and the "
        "three tuning sets. One fix followed its test run, from a hand-written sentence: "
        "\"nothing limits our right to ...\" no longer counts as a protection for the user.", "",
        "## Label audit", "",
        "The 150 former holdout sentences were re-checked before the latest tuning, without "
        "looking at predictions. No label was changed, so scores on that set were the same before "
        "and after the audit. Ambiguous items and sentence fragments are flagged in "
        "`data/holdout_sentences.json`; ambiguous test sentences are flagged in "
        "`data/test_sentences.json`.", "",
    ]
    lines += _set_section(result, "test", "Test set (current rules, not untouched)")
    for name, label, _, _ in SETS[1:]:
        lines += _set_section(result, name, f"{label}, in-sample")
    return "\n".join(lines)


def main() -> int:
    needed = [path for _, _, path, _ in SETS] + [path for _, _, path in VERSIONS]
    missing = [str(p) for p in needed if not p.exists()]
    if missing:
        print("error: missing " + ", ".join(missing), file=sys.stderr)
        return 1
    result = evaluate()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "eval_report.md").write_text(render_report(result), encoding="utf-8")
    summary = {"threshold": result["threshold"]}
    for version, _, _ in VERSIONS:
        summary[version] = {name: {k: v for k, v in data.items() if k != "rows"}
                            for name, data in result[version].items()}
    (REPORTS_DIR / "eval_metrics.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    for name, _, _, _ in SETS:
        for version, _, _ in VERSIONS:
            m = result[version][name]["overall"]
            print(f"  {name:<10} {version:<8} recall {m['recall']:.3f}  precision "
                  f"{m['precision']:.3f}  F1 {m['f1']:.3f}  "
                  f"(TP {m['tp']}, FP {m['fp']}, FN {m['fn']}, TN {m['tn']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
