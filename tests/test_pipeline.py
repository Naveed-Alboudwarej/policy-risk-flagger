"""Smoke and behaviour tests. They use the committed data and need no network."""
import json

import pytest
from streamlit.testing.v1 import AppTest

from src.clean import process, split_sentences
from src.evaluate import load_items, metrics, predict
from src.paths import (DEV_FILE, EVAL_FILE, HOLDOUT_FILE, PROCESSED_DIR, ROOT, SOURCES_FILE,
                       TAXONOMY_FILE, TAXONOMY_V1_FILE, TAXONOMY_V3_FILE,
                       TAXONOMY_V4_FILE, TEST_FILE)
from src.scorer import Scorer
from src.taxonomy import load_corpus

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
    texts = [{i["text"] for i in load_items(p)}
             for p in (TEST_FILE, HOLDOUT_FILE, DEV_FILE, EVAL_FILE)]
    assert len(set().union(*texts)) == sum(map(len, texts))


def test_test_documents_are_not_mined_or_reused():
    documents = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))["documents"]
    held_out = {d["id"] for d in documents if d.get("role") == "test"}
    items = load_items(TEST_FILE)
    assert {i["document"] for i in items} <= held_out
    assert not {i["text"] for i in items} & set(load_corpus())


@pytest.mark.parametrize("path, recall, precision", [
    (TAXONOMY_V1_FILE, 0.65, 0.351),
    (TAXONOMY_V3_FILE, 0.55, 0.647),
])
def test_earlier_rules_reproduce_their_scores(path, recall, precision):
    result = metrics(predict(Scorer(path=path), load_items(HOLDOUT_FILE)))
    assert (result["recall"], result["precision"]) == (recall, precision)


def test_untouched_result_still_reproduces():
    result = metrics(predict(Scorer(path=TAXONOMY_V4_FILE), load_items(TEST_FILE)))
    assert (result["recall"], result["precision"]) == (0.583, 0.636)


@pytest.mark.parametrize("sentence", [
    # negation
    "We don't, and will not, sell your information to third parties.",
    "Your personal data is not sold or shared with third parties.",
    "We share no personal information with advertisers.",
    "Under no circumstances do we sell your data.",
    "Neither we nor our partners sell your personal information.",
    "We never sell your data or share it with advertisers.",
    "We do not sell, rent, or share your personal information with third parties.",
    "Your subscription will not automatically renew.",
    "You will not be charged a cancellation fee.",
    "There are no recurring charges.",
    "You are not required to arbitrate disputes.",
    "These terms do not require binding arbitration.",
    "We will not use your messages, files, photos, calls, or any other content to train AI models.",
    # opt-outs
    "You may opt out of binding arbitration within 30 days.",
    "You can opt out of the sale of your personal information.",
    # protective carve-outs
    "Nothing in this agreement waives your right to a jury trial.",
    "Nothing in these terms limits our liability for fraud.",
    "We will not disclaim any warranty that cannot be disclaimed by law.",
    "This limitation of liability does not apply to consumers in the EU.",
])
def test_reversed_risks_are_not_flagged(scorer, sentence):
    assert not scorer.score(sentence).is_risky


@pytest.mark.parametrize("sentence", [
    "We do not sell your data, we share it with advertising partners instead.",
    "We will not sell your data except to our affiliates and advertising partners.",
    "We may share your information with partners who are not affiliated with us.",
    "You may not bring a class action.",
    "Nothing in these terms limits our right to sell your personal information to third parties.",
    "Nothing in this policy restricts our ability to share your data with advertisers.",
    "Our failure to act does not waive our right to compel arbitration.",
    "Unless you opt out, you agree to binding arbitration.",
    "You may opt out of marketing emails, but you agree to binding arbitration.",
    "You cannot opt out of the sharing of your information with our affiliates.",
    "If you do not cancel, your subscription will automatically renew.",
    "Fees are non-refundable and we will not refund any payment.",
    "We do not guarantee that the service will not be interrupted.",
    "We are not liable, except where the law does not allow this limitation.",
    "Except as required by law, we are not responsible for lost data.",
])
def test_look_alikes_are_still_flagged(scorer, sentence):
    assert scorer.score(sentence).is_risky


# Wording with no fixed phrase behind it, so only the concept frames can catch it.
@pytest.mark.parametrize("sentence, category", [
    ("Your contact details are sometimes sent to our marketing affiliates.", "data_sharing"),
    ("Any disagreement shall be settled by confidential arbitration.", "arbitration"),
    ("We will bill your card every month.", "auto_renewal"),
    ("The company is not in any way accountable for what happens next.", "liability"),
    ("We may hold on to these records and keep them for as long as we like.", "data_retention"),
])
def test_frames_catch_paraphrases(scorer, sentence, category):
    assert category in scorer.score(sentence).categories


@pytest.mark.parametrize("sentence", [
    "These limitations of liability do not apply to residents of Ruritania.",
    "If you start an arbitration, we will pay the administrator directly.",
    "You can cancel before the trial ends and you will not be charged.",
])
def test_suppressors_discount_favourable_wording(scorer, sentence):
    assert not scorer.score(sentence).is_risky


@pytest.mark.parametrize("sentence", [
    "Your contact details are sometimes passed to our marketing affiliates.",
    "Your information may be passed to third parties.",
    "The company passes your data to its advertising partners.",
])
def test_passed_to_is_data_sharing(scorer, sentence):
    assert "data_sharing" in scorer.score(sentence).categories


def test_never_passed_on_is_a_reassurance(scorer):
    assert not scorer.score("Your data is never passed to third parties.").is_risky


@pytest.mark.parametrize("sentence", [
    "If you start an arbitration, we will pay the filing fees.",
    "If you bring a claim, we'll pay the filing fees.",
    "If you start an arbitration, Acme will pay the filing fees.",
])
def test_provider_paying_fees_is_not_a_user_cost(scorer, sentence):
    assert "liability" not in scorer.score(sentence).categories


@pytest.mark.parametrize("sentence", [
    "You will pay the filing fees and our legal costs.",
    "We will pay the filing fees, but you must reimburse our losses and expenses.",
    "You agree that we will not be liable for any costs.",
])
def test_user_costs_are_still_flagged(scorer, sentence):
    assert "liability" in scorer.score(sentence).categories


def test_contrast_cancels_a_reassurance(scorer):
    reassurance = "We do not sell your personal information."
    contrast = "We do not sell your data, but we share it with advertising partners."
    assert not scorer.score(reassurance).is_risky
    assert scorer.score(contrast).is_risky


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
