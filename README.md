# Policy & Terms Risk Flagger

Nobody reads the terms of service. This little tool skims them for you and points at the sentences you might care about, sorted into five buckets:

- **data sharing**
- **arbitration and disputes**
- **auto-renewal and billing**
- **liability and warranties**
- **data retention**

It's plain phrase matching, not a lawyer, so treat a flag as "go read this bit" rather than a verdict.

Heads up: GitHub says this repo is about 96.3% HTML and 3.7% Python. That's because it includes saved copies of real policy pages. The Python is the actual tool. The built files are checked in too, so it works right after install.

## Setup

Built on Windows with Python 3.14.

```powershell
git clone https://github.com/Naveed-Alboudwarej/policy-risk-flagger.git
cd policy-risk-flagger
py -3.14 -m venv .venv          # or: uv venv --python 3.14 .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt # or: uv pip install -r requirements.txt
streamlit run app.py
```

On macOS or Linux, activate with `source .venv/bin/activate` instead.

## What you get in the app

Pick one of the saved policies or paste in your own text. Then:

- **Red flags:** the top 5–7 sentences, with their category and the words that set them off (fewer if not much got flagged).
- **Full text:** the whole thing with flagged sentences highlighted. You can filter by category.
- **Score breakdown:** how much each category turned up.
- **Benchmark:** how well the tool did when checked against labelled sentences.

There's also a threshold slider. Slide it down to catch more (and get more false alarms), or up to be pickier.

## Running the pipeline

```powershell
python run_pipeline.py            # download, clean, rebuild the rules, evaluate
python run_pipeline.py --offline  # same, using the saved copies
python -m pytest -q               # tests, no internet needed
```

The downloading lives in `src/collect.py`, cleanup in `src/clean.py`, the rules in `src/taxonomy.py`, scoring in `src/scorer.py` and the report card in `src/evaluate.py`. To change the rules, edit `src/taxonomy.py` (the JSON in `config/` gets regenerated). To add a policy, add it to `config/sources.json`.

## How scoring works

Each category has a list of phrases and word combos. Strong wording is worth 3 points, clear signals 2, weak hints 1. If any one category in a sentence reaches **2.0**, the sentence gets flagged.

It also tries not to panic over good news:

- "We do **not** sell your data" gets toned down.
- So do opt-outs ("you may opt out of arbitration") and protections ("nothing in these terms waives your right...").
- But "we don't sell it, **but** we share it" still gets flagged, and so does "we won't sell it **except to** our partners".
- "We are not liable" is never toned down. That one *is* the catch.

Boring procedural stuff and definitions get marked down too, and weak hints can't pile up into a flag on their own.

## So how good is it?

Okay, not great. The check used 400 random sentences from Pinterest, Snap, Atlassian, Steam and WhatsApp, documents that were kept away from rule-writing until v4 had been scored. 60 of those sentences were risky.

"Recall" is how many of the risky ones it caught. "Precision" is how many of its flags were right.

| Threshold | v3: recall / precision | v4: recall / precision | v5: recall / precision |
|---|---|---|---|
| 1.0 | 0.73 / 0.35 | 0.78 / 0.36 | 0.78 / 0.36 |
| 1.5 | 0.53 / 0.58 | 0.65 / 0.54 | 0.65 / 0.55 |
| **2.0 (default)** | 0.45 / 0.77 | 0.58 / 0.64 | **0.58 / 0.65** |
| 2.5 | 0.35 / 0.84 | 0.45 / 0.77 | 0.45 / 0.79 |

- **v3** was the earlier, more literal set of rules.
- **v4** learned to match ideas in different wording. Its numbers are the last fully fair test (recall is somewhere around 0.46 to 0.70, given the small sample).
- **v5** is what you're running now, with better handling of "not", opt-outs and exceptions. It was written after looking at v4's mistakes on these same sentences, so don't read its numbers as a fresh test. It's one false alarm better, and catches nothing new.

So at the default it misses about four in ten risky sentences, and about a third of its flags aren't really risky. The goal was 80% recall and it didn't get there.

Caught at 2.0, by category:

| Category | Caught |
|---|---|
| arbitration and disputes | 6 of 8 |
| auto-renewal and billing | 3 of 4 |
| liability and warranties | 14 of 19 |
| data sharing | 8 of 19 |
| data retention | 4 of 10 |

On the sentences used to tune the rules it scores 0.90 to 1.00 recall, which mostly shows it learned its homework. Also, no person has reviewed the labels, and they came from the same process that wrote the rules. The full details, including the misses, are in [reports/eval_report.md](reports/eval_report.md).

## Rough edges

- It matches words, it doesn't understand them. New phrasing slips through, and some harmless sentences get flagged just for mentioning a topic.
- It tends to miss data that other companies send *to* the service for ads, and retention phrased like "only as long as we need it".
- "You can opt out of the sale of your data" isn't flagged, even though the selling happens until you do.
- "Not" handling works best on straightforward sentences. Long, twisty ones can fool it.
- A company offering to pay your costs is only spotted in some wordings.
- It reads one sentence at a time, so anything spread across a list can get lost.
- English only, mostly tuned to US-style consumer terms.
- The saved policies are snapshots and will go stale.
- The policy text belongs to those companies, so check their terms before making this repo public or passing the data around.

Curious why it's built this way? See [DECISIONS.md](DECISIONS.md).
