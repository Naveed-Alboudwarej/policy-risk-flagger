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
- **Benchmark:** recall, precision and per-category recall on the 400-sentence test set.
- **Flag threshold:** lower it to catch more, at the cost of more false alarms.

## Results

The last untouched measurement is for the v4 rules, on 400 random sentences from six documents (Pinterest, Snap, Atlassian, Steam, WhatsApp) that were downloaded only after those rules were frozen. 60 of the sentences are risky.

| Threshold | v3: recall / precision | v4: recall / precision |
|---|---|---|
| 1.0 | 0.73 / 0.35 | 0.78 / 0.36 |
| 1.5 | 0.53 / 0.58 | 0.65 / 0.54 |
| **2.0 (default)** | 0.45 / 0.77 | **0.58 / 0.64** |
| 2.5 | 0.35 / 0.84 | 0.45 / 0.77 |

**The goal of 80% recall was not reached.** At the default setting the tool misses about four in ten risky sentences, and about a third of what it flags is not risky. The 95% interval for recall is roughly 0.46 to 0.70.

The current rules (v5) add negation and exception handling. On the same sentences they score 0.58 recall and 0.65 precision at 2.0: one false alarm fewer, nothing new caught. **That is not an untouched result**, because v5 was written after the errors on this set had been read.

Recall by category at 2.0: arbitration 6 of 8, liability 14 of 19, auto-renewal 3 of 4, data sharing 8 of 19, data retention 4 of 10. Data sharing and retention are the weakest.

On the sets used for tuning, the rules score 0.90 to 1.00 recall. Those figures show fit, not real-world performance. Full tables and every error are in [reports/eval_report.md](reports/eval_report.md).

Labels were not assigned or reviewed by a human or a lawyer, and were produced by the same process that wrote the rules.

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

To change the rules, edit `SEEDS`, `LEXICONS`, `FRAMES`, `SUPPRESSORS`, `EXCLUSIONS` or `REVERSAL` in `src/taxonomy.py` (the JSON is regenerated), then rerun the pipeline. To add a document, add it to `config/sources.json`.

## How scoring works

Each category lists patterns with weights: 3 for high-signal wording, 2 for clear signals, 1 for weak hints.

- **Phrases** such as "binding arbitration". `...` allows a few words in between and `*` matches word endings.
- **Concept frames** combine named word lists, for example `<SHARE> ... <DATA> ... <RECIPIENT>`.
- **Suppressors** lower the score for arbitration mechanics, exemptions, definitions and wording that helps the user. Each has a limit on how strong a match it can override.
- **Reversals** discount a match that is negated ("we do not sell"), that you can opt out of ("you may opt out of arbitration"), or that a lead-in protects you from ("nothing in these terms waives your right"). Each match is judged within its own clause, so "we do not sell it, but we share it" is still flagged. "Except to our affiliates" cancels the discount, as does wording that protects the company ("does not waive our right"). "Not liable" is a risk and is never discounted.

Overlapping matches count once and weak hints add at most 1.5. A sentence is flagged when any category reaches the threshold.

## Limitations

- Pattern matching does not understand meaning. It misses new wording and flags sentences that only mention a topic.
- Known gaps: data that third parties send to the company for advertising, and retention worded as "only as long as we need it". A company offering to pay your costs is recognised only when it says "we" or "the company", or when the costs are filing or arbitration fees.
- An opt-out lowers the score even though the practice applies until you act. "You can opt out of the sale of your data" is not flagged.
- Negation is recognised only in fairly direct wording. A long list or an unusual phrase between "not" and the verb can leave a harmless sentence flagged.
- Sentences are judged one at a time, so clauses spread over several sentences or a list can be missed.
- English only, and aimed at US-style consumer terms.
- The evaluation is small in some categories and unreviewed (see above).
- Saved policies are snapshots and will go out of date.
- Policy text belongs to the respective companies. Check their terms before making this repository public or redistributing the data.

See [DECISIONS.md](DECISIONS.md) for design choices.
