# Decisions

Choices made during an unattended build.

## Project and repository
- The project is its own folder and repository, `policy-risk-flagger`, on `main`.
- The GitHub repository is **private** because it contains other companies' policy text. To publish it: `gh repo edit --visibility public --accept-visibility-change-consequences`.
- No licence file was added; that is the owner's call.
- Python 3.14 rather than the newer 3.15, for better package wheel coverage.
- Four pinned dependencies. N-grams and sentence splitting use the standard library, so nothing is downloaded at runtime.

## Collection
- 17 candidate documents; 15 collected. Hulu was skipped because its robots.txt disallows both URLs. Reddit was skipped because one URL is disallowed and the other returned no readable text. Neither block was worked around.
- The User-Agent names the tool and contains no personal details.
- "Raw" copies are HTML with scripts, styles, media and most attributes removed, to keep the repository small.
- A failed re-download keeps the previous copy.

## Cleaning
- A sentence needs six words, and closing punctuation or at least 14 words. This drops headings and menu items, and also some short list items.

## Scoring
- A sentence is flagged if any single category reaches 2.0. The overall score (sum of categories) is used for ranking.
- The summary takes the best sentence of each flagged category first, then the highest scores, up to 7. It shows fewer than 5 rather than padding with unflagged text.
- Negation is only discounted for data sharing and retention; "we will not be liable" is a risk, not a reassurance.

## Evaluation history

| Step | What happened | Recall / precision |
|---|---|---|
| v1 | Taxonomy committed before any sentence was labelled | benchmark 0.40 / 0.80 |
| v2 | Patterns added after reading benchmark errors | benchmark 1.00 / 0.91, but 0.52 / 0.42 on a first random holdout |
| v3 | Fixed hyphenation ("nonrefundable") and quoted negation; bare "arbitration" or "arbitrator" became weak hints; added patterns from the first holdout, which then became the development set | development 0.95 / 0.91 |
| Final | A second random holdout, labelled after v3 was committed and before scoring | **0.55 / 0.65** |

- Nothing was changed after the final holdout was scored. Further tuning needs a new holdout to measure it.
- On the final holdout, v2 and v1 both had higher recall (0.65) and much lower precision (0.35) than v3. v3 was kept for its better F1, decided on development data before the holdout was drawn. Threshold 1.5 gives recall 0.70 and precision 0.36.
- The default threshold stayed at 2.0 and was not moved to suit holdout results. The app exposes it as a control.
- `config/taxonomy_v1.json` is kept so the baseline can be recomputed.
- The benchmark has 40 sentences: 20 risky across all five categories and 20 benign, including hard negatives.
- All labels are AI-written and unreviewed. Checking them by hand is the most useful next step, followed by a larger sample: about 20 risky sentences per set leaves wide uncertainty, and data retention barely appears in random samples.
