# Evaluation report

Labels were curated and written by an AI assistant, not verified by a human or lawyer. The set is small and these figures are indicative only.

**40 sentences** (20 risky, 20 benign), threshold **2.0**.

## Results

| Run | Recall | Precision | F1 |
|---|---|---|---|
| Baseline: taxonomy v1, frozen before labelling | 0.400 | 0.800 | 0.533 |
| **Current** | **1.000** | **0.909** | **0.952** |

The baseline is the more honest estimate of performance on new text. Any improvement over it comes from changes made after seeing errors on these same sentences (in-sample, optimistic).

## Confusion matrix

| | Predicted risky | Predicted benign |
|---|---|---|
| **Actually risky** | 20 (TP) | 0 (FN) |
| **Actually benign** | 2 (FP) | 18 (TN) |

## By category (risky sentences only)

| Category | Sentences | Flagged | Flagged with the right category |
|---|---|---|---|
| Data sharing | 4 | 4 | 4 |
| Arbitration & disputes | 4 | 4 | 4 |
| Auto-renewal & billing | 4 | 4 | 4 |
| Liability & warranties | 5 | 5 | 5 |
| Data retention | 3 | 3 | 3 |

## Threshold sweep (recall vs precision)

| Threshold | Recall | Precision | F1 | FP | FN |
|---|---|---|---|---|---|
| 1.0 | 1.000 | 0.769 | 0.870 | 6 | 0 |
| 1.5 | 1.000 | 0.909 | 0.952 | 2 | 0 |
| 2.0 | 1.000 | 0.909 | 0.952 | 2 | 0 |
| 2.5 | 0.850 | 0.944 | 0.895 | 1 | 3 |
| 3.0 | 0.850 | 0.944 | 0.895 | 1 | 3 |

A lower threshold lets single weak hints flag a sentence, which raises recall and costs precision. A higher one requires a high-signal phrase or several clear ones.

## False negatives (risky, missed)

None.

## False positives (benign, flagged)

**#24 · netflix_terms** (score 3.0, true category: none)
> If you opt out of this Arbitration Agreement, all other parts of the Terms of Use will continue to apply to you.
- Label rationale: Describes the effect of opting out. Hard negative.
- Matched: arbitration agreement
- Category scores: {'arbitration': 3.0}

**#25 · zoom_terms** (score 2.0, true category: none)
> If you have a gross monthly income of less than 300% of the federal poverty guidelines, you may be entitled to a waiver of certain arbitration costs.
- Label rationale: Fee waiver that helps the user. Hard negative.
- Matched: arbitration
- Category scores: {'arbitration': 2.0}
