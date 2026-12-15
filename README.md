# Policy & Terms Risk Flagger

> **Disclaimer:** This is an automated keyword/phrase flagging tool for informational exploration only—it does not constitute legal advice.

Collects public privacy policies and terms of service, splits them into sentences, flags risky clauses with a weighted phrase taxonomy, and shows the results in a Streamlit app.

**Categories:** data sharing, arbitration and disputes, auto-renewal and billing, liability and warranties, data retention.

## Quick start

Developed on Windows with Python 3.14.

```powershell
git clone https://github.com/Naveed-Alboudwarej/policy-risk-flagger.git
cd policy-risk-flagger
py -3.14 -m venv .venv          # or: uv venv --python 3.14 .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt # with uv: uv pip install -r requirements.txt
streamlit run app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The repository includes the collected documents and built artifacts, so the app works as soon as it is installed.

## The app

- Pick a saved sample policy or paste your own text.
- **Red flags:** the top 5–7 sentences with category badges and the phrases that triggered them. Fewer appear if fewer sentences are flagged.
- **Full text:** flagged sentences highlighted, with a category filter.
- **Score breakdown:** flagged sentences and total score per category.
- **Benchmark:** recall and precision from the evaluation.
- **Flag threshold:** lower it to catch more, at the cost of more false alarms.

## Results

On 150 random sentences that no rule was tuned on:

| Threshold | Recall | Precision |
|---|---|---|
| 1.0 | 0.90 | 0.24 |
| 1.5 | 0.70 | 0.36 |
| **2.0 (default)** | **0.55** | **0.65** |
| 2.5 | 0.35 | 0.58 |

**At the default setting the tool misses almost half of the risky sentences.** Lower the threshold if missing a clause matters more to you than reading extra ones.

Scores on the sets used for tuning are much higher (recall 0.95 and 1.00) and should not be read as real-world performance. The first, untuned taxonomy scored 0.65 recall and 0.35 precision on the same holdout, and 0.40 and 0.80 on the 40-sentence benchmark. Full tables and every error are in [reports/eval_report.md](reports/eval_report.md).

## Pipeline

```powershell
python run_pipeline.py            # download, clean, build taxonomy, evaluate
python run_pipeline.py --offline  # same, using the saved copies
python -m pytest -q               # tests (no network needed)
```

| Step | Module | Output |
|---|---|---|
| Collect | `src/collect.py`, `config/sources.json` | `data/raw/*.html`, `reports/collection_log.json` |
| Clean | `src/clean.py` | `data/processed/*.json` |
| Taxonomy | `src/taxonomy.py` | `config/taxonomy.json`, `reports/ngrams.json` |
| Score | `src/scorer.py` | used by the app and evaluation |
| Evaluate | `src/evaluate.py` | `reports/eval_report.md`, `reports/eval_metrics.json` |

To change the rules, edit `SEEDS` in `src/taxonomy.py` (the JSON is regenerated), then rerun the pipeline. To add a document, add it to `config/sources.json`.

## How scoring works

Each category lists phrases with weights: 3 for high-signal wording, 2 for clear signals, 1 for weak hints. `...` allows a few words in between and `*` matches word endings. Overlapping matches count once, weak hints add at most 1.5, and reassurances such as "we do not sell" are down-weighted. A sentence is flagged when any category reaches the threshold.

The corpus n-grams are added to the taxonomy with weight 1 only. Most of the signal comes from hand-written patterns.

## Limitations

- Phrase matching does not understand meaning. It misses paraphrases and flags sentences that only mention a topic, including exemptions such as "these disclaimers do not apply to you".
- Sentences are judged one at a time, so clauses spread over several sentences or a list can be missed.
- English only, and aimed at US-style consumer terms.
- The evaluation labels were written by the same AI assistant that wrote the rules. No human or lawyer has checked them.
- Saved policies are snapshots and will go out of date.
- Policy text belongs to the respective companies. Check their terms before making this repository public or redistributing the data.

See [DECISIONS.md](DECISIONS.md) for design choices.
