"""Streamlit demo: streamlit run app.py"""
from __future__ import annotations

import copy
import html
import json

import streamlit as st

from src.clean import process
from src.paths import RAW_DIR, REPORTS_DIR, SOURCES_FILE, TAXONOMY_FILE
from src.scorer import ScoredSentence, Scorer

DISCLAIMER = ("This is an automated keyword/phrase flagging tool for informational exploration "
              "only—it does not constitute legal advice.")
COLORS = {"data_sharing": "#1d4ed8", "arbitration": "#7e22ce", "auto_renewal": "#a16207",
          "liability": "#b91c1c", "data_retention": "#0f766e"}
MAX_CHARACTERS = 500_000


@st.cache_resource
def load_scorer(_modified: float) -> Scorer:
    return Scorer()


def with_threshold(scorer: Scorer, threshold: float) -> Scorer:
    """Copy first: the cached scorer is shared between sessions."""
    adjusted = copy.copy(scorer)
    adjusted.threshold = threshold
    return adjusted


@st.cache_data
def sentences_for(text: str) -> list[str]:
    return process(text)


@st.cache_data
def sample_names() -> dict[str, str]:
    documents = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))["documents"]
    return {d["name"]: d["id"] for d in documents if (RAW_DIR / f"{d['id']}.html").exists()}


def safe(text: str) -> str:
    """Escape HTML and Streamlit markdown so policy text is shown literally."""
    escaped = html.escape(text)
    for character in "\\`*_[]$~":
        escaped = escaped.replace(character, f"&#{ord(character)};")
    return escaped


def badge(category: str, label: str) -> str:
    return (f'<span style="background:{COLORS[category]};color:#fff;border-radius:4px;'
            f'padding:1px 7px;margin-right:4px;font-size:0.75rem;white-space:nowrap">'
            f'{safe(label)}</span>')


def mark_terms(sentence: ScoredSentence) -> str:
    """Escape the sentence and underline the trigger phrases."""
    merged: list[list[int]] = []
    for start, end in sentence.spans:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    pieces, cursor = [], 0
    for start, end in merged:
        pieces.append(safe(sentence.text[cursor:start]))
        pieces.append(f"<strong><u>{safe(sentence.text[start:end])}</u></strong>")
        cursor = end
    pieces.append(safe(sentence.text[cursor:]))
    return "".join(pieces)


def show_summary(scorer: Scorer, scored: list[ScoredSentence]) -> None:
    top = scorer.summarize(scored)
    if not top:
        st.info("No sentence reached the threshold. That does not mean the document is risk-free.")
        return
    if len(top) < 5:
        st.caption(f"Only {len(top)} sentence(s) reached the threshold.")
    for rank, sentence in enumerate(top, 1):
        with st.container(border=True):
            badges = "".join(badge(c, scorer.labels[c]) for c in sentence.categories)
            st.markdown(f"<p><strong>{rank}.</strong> {badges} <small>score {sentence.score:g}"
                        f"</small></p><p>{mark_terms(sentence)}</p>", unsafe_allow_html=True)
            st.caption("Matched: " + safe(", ".join(sentence.matched_terms)),
                       unsafe_allow_html=True)


def show_full_text(scorer: Scorer, scored: list[ScoredSentence]) -> None:
    chosen = st.multiselect("Categories to highlight", list(scorer.labels),
                            default=list(scorer.labels), format_func=scorer.labels.get)
    only_flagged = st.checkbox("Show only highlighted sentences")
    blocks = []
    for sentence in scored:
        shown = [c for c in sentence.categories if c in chosen]
        if shown:
            color = COLORS[shown[0]]
            badges = "".join(badge(c, scorer.labels[c]) for c in shown)
            blocks.append(f'<p style="border-left:4px solid {color};background:{color}22;'
                          f'padding:6px 10px">{badges}<br>{mark_terms(sentence)}</p>')
        elif not only_flagged:
            blocks.append(f"<p>{safe(sentence.text)}</p>")
    st.caption("Text is shown sentence by sentence after cleaning; headings and fragments "
               "are removed.")
    with st.container(height=600):
        st.markdown("".join(blocks) or "<p>Nothing to show for this filter.</p>",
                    unsafe_allow_html=True)


def show_breakdown(scorer: Scorer, scored: list[ScoredSentence]) -> None:
    rows = scorer.breakdown(scored).values()
    st.dataframe([{"Category": r["label"], "Flagged sentences": r["flagged_sentences"],
                   "Total score": r["total_score"]} for r in rows],
                 hide_index=True, width="stretch")
    st.bar_chart([{"Category": r["label"], "Flagged sentences": r["flagged_sentences"]}
                  for r in rows], x="Category", y="Flagged sentences", horizontal=True)


def show_benchmark() -> None:
    metrics_file, report_file = REPORTS_DIR / "eval_metrics.json", REPORTS_DIR / "eval_report.md"
    if not metrics_file.exists() or not report_file.exists():
        st.warning("No evaluation report yet. Run `python -m src.evaluate`.")
        return
    data = json.loads(metrics_file.read_text(encoding="utf-8"))
    test, previous = data["current"]["test"], data["v4"]["test"]["overall"]
    st.markdown("**400 random sentences from documents never tuned on, at the default threshold**")
    for column, (name, key) in zip(st.columns(3), (("Recall", "recall"),
                                                   ("Precision", "precision"), ("F1", "f1"))):
        column.metric(name, f"{test['overall'][key]:.2f}",
                      delta=f"{test['overall'][key] - previous[key]:+.2f} vs previous rules")
    st.caption("These rules were written after the errors on this set had been read, so this "
               "is not an untouched test. The last untouched result, for the previous rules, was "
               f"recall {previous['recall']:.2f} and precision {previous['precision']:.2f}. Labels "
               "were not assigned or reviewed by a human or a lawyer. Expect the tool to miss a "
               "substantial share of risky clauses.")
    st.markdown("**Recall by category**")
    st.dataframe([{"Category": c["label"], "Flagged": c["flagged"], "Risky sentences": c["n"]}
                  for c in test["by_category"].values()], hide_index=True, width="stretch")
    st.markdown("**Results by threshold**")
    st.dataframe([{"Threshold": s["threshold"], "Recall": s["recall"], "Precision": s["precision"],
                   "F1": s["f1"]} for s in test["sweep"]], hide_index=True, width="stretch")
    with st.expander("Full evaluation report"):
        st.markdown(report_file.read_text(encoding="utf-8").replace("$", "\\$"))


def main() -> None:
    st.set_page_config(page_title="Policy Risk Flagger", page_icon="\U0001F6A9", layout="wide")
    st.title("Policy & Terms Risk Flagger")
    st.error(DISCLAIMER, icon="⚠️")
    if not TAXONOMY_FILE.exists():
        st.error("config/taxonomy.json is missing. Run `python run_pipeline.py` first.")
        return
    scorer = load_scorer(TAXONOMY_FILE.stat().st_mtime)
    samples = sample_names()

    with st.sidebar:
        st.header("Document")
        source = st.radio("Source", ["Sample policy", "Paste text"], index=0 if samples else 1)
        name = None
        if source == "Sample policy" and samples:
            name = st.selectbox("Sample", list(samples))
        threshold = st.select_slider(
            "Flag threshold", options=[1.0, 1.5, 2.0, 2.5, 3.0], value=scorer.threshold,
            help="Lower finds more risky clauses and raises more false alarms.")
        st.markdown(" ".join(badge(c, label) for c, label in scorer.labels.items()),
                    unsafe_allow_html=True)
    scorer = with_threshold(scorer, threshold)

    text = ""
    if source == "Paste text":
        text = st.text_area("Paste a privacy policy or terms of service", height=220,
                            max_chars=MAX_CHARACTERS)
        if not text.strip():
            st.info("Paste some text above to analyse it.")
    elif name:
        text = (RAW_DIR / f"{samples[name]}.html").read_text(encoding="utf-8")
        st.caption(f"{name}: a saved copy, which may be out of date.")
    else:
        st.warning("No samples found. Run `python -m src.collect`.")

    scored = scorer.score_all(sentences_for(text)) if text.strip() else []
    if text.strip() and not scored:
        st.warning("No complete sentences found. Paste at least one full sentence.")

    summary_tab, text_tab, breakdown_tab, benchmark_tab = st.tabs(
        ["Red flags", "Full text", "Score breakdown", "Benchmark"])
    with summary_tab:
        if scored:
            st.subheader("Top red flags")
            st.caption(f"{sum(s.is_risky for s in scored)} of {len(scored)} sentences flagged.")
            show_summary(scorer, scored)
    with text_tab:
        if scored:
            show_full_text(scorer, scored)
    with breakdown_tab:
        if scored:
            show_breakdown(scorer, scored)
    with benchmark_tab:
        show_benchmark()


if __name__ == "__main__":
    main()
