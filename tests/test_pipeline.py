"""Smoke and behaviour tests. They use the committed data and need no network."""
import json

import pytest
from streamlit.testing.v1 import AppTest

from src.clean import process, split_sentences
from src.paths import (DEV_FILE, EVAL_FILE, HOLDOUT_FILE, PROCESSED_DIR, ROOT, TAXONOMY_FILE)
from src.scorer import Scorer

CATEGORIES = {"data_sharing", "arbitration", "auto_renewal", "liability", "data_retention"}


@pytest.fixture(scope="module")
def scorer():
    return Scorer()


def test_artifacts_are_populated():
    taxonomy = json.loads(TAXONOMY_FILE.read_text(encoding="utf-8"))
    assert set(taxonomy["categories"]) == CATEGORIES
    documents = list(PROCESSED_DIR.glob("*.json"))
    assert len(documents) >= 10
    for path in documents:
        assert json.loads(path.read_text(encoding="utf-8"))["sentences"], path.name


def test_labelled_sets_do_not_overlap():
    texts = [{i["text"] for i in json.loads(p.read_text(encoding="utf-8"))["sentences"]}
             for p in (HOLDOUT_FILE, DEV_FILE, EVAL_FILE)]
    assert len(set().union(*texts)) == sum(map(len, texts))


def test_cleaning_removes_boilerplate_and_keeps_abbreviations():
    html = ("<html><body><nav>Home Products Pricing and more links for you here.</nav>"
            "<main><h1>Terms</h1><p>We may share data with partners, e.g. advertisers in the "
            "U.S. and elsewhere. You can close your account at any time.</p></main></body></html>")
    assert process(html) == [
        "We may share data with partners, e.g. advertisers in the U.S. and elsewhere.",
        "You can close your account at any time."]


def test_hard_wrapped_paste_is_rejoined():
    assert split_sentences("Your subscription will automatically\nrenew until you cancel it.") == [
        "Your subscription will automatically renew until you cancel it."]


@pytest.mark.parametrize("sentence, category", [
    ("We may sell your personal information to data brokers.", "data_sharing"),
    ("You agree to binding arbitration and a class action waiver.", "arbitration"),
    ("Your plan will auto-renew and fees are nonrefundable.", "auto_renewal"),
    ('The service is provided "as is" without warranties of any kind.', "liability"),
    ("We retain your data indefinitely, even after you delete your account.", "data_retention"),
])
def test_each_category_is_detected(scorer, sentence, category):
    result = scorer.score(sentence)
    assert category in result.categories
    assert result.matched_terms


@pytest.mark.parametrize("sentence", [
    "We do not sell your personal information.",
    'We do not "sell" or "share" the personal information of minors.',
    "Please keep your password somewhere safe.",
])
def test_benign_sentences_are_not_flagged(scorer, sentence):
    assert not scorer.score(sentence).is_risky


def test_overlapping_phrases_count_once(scorer):
    assert scorer.score("binding arbitration").category_scores == {"arbitration": 3.0}


def test_summary_is_capped_and_covers_categories(scorer):
    document = json.loads((PROCESSED_DIR / "netflix_terms.json").read_text(encoding="utf-8"))
    scored = scorer.score_all(document["sentences"])
    top = scorer.summarize(scored)
    assert 5 <= len(top) <= 7
    flagged = {c for s in scored for c in s.categories}
    assert flagged <= {c for s in top for c in s.categories}


def run_app() -> AppTest:
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()


def test_app_renders_a_sample_policy():
    app = run_app()
    assert not app.exception
    assert "does not constitute legal advice" in app.error[0].value
    assert any("Matched:" in c.value for c in app.caption)
    assert [m.label for m in app.metric] == ["Recall", "Precision", "F1"]


def test_app_handles_pasted_text():
    app = run_app()
    app.sidebar.radio[0].set_value("Paste text").run()
    assert not app.exception and app.info
    app.text_area[0].input("<script>alert(1)</script> Your subscription will automatically "
                           "renew each month until you cancel it.").run()
    assert not app.exception
    assert any("automatically renew" in m.value for m in app.markdown)
    assert not any("<script>" in m.value for m in app.markdown)
