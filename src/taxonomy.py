"""Count n-grams over the corpus and build config/taxonomy.json.

Edit the SEEDS below, not the JSON: each run regenerates taxonomy.json.

Pattern syntax (matched case-insensitively on whole words):
  "sell your data"      exact phrase
  "retain*"             "*" matches any word ending
  "sell ... data"       "..." allows up to GAP_WORDS words in between
Weights: 3 = high signal on its own, 2 = clear signal, 1 = weak hint.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter

from src.paths import PROCESSED_DIR, REPORTS_DIR, TAXONOMY_FILE

GAP_WORDS = 6
# A sentence is flagged when its score reaches this value.
THRESHOLD = 2.0
# Score multiplier for negated matches such as "we do not sell".
NEGATION_FACTOR = 0.25
TOP_N = 60
MINED_PER_CATEGORY = 8

STOPWORDS = set("""a an and any are as at be been being but by can could do does for
from had has have if in into is it its may might must no nor not of on or our out
over shall should so such than that the their them then there these they this those
to under up upon us was we were what when where which who will with within would you
your yours we're you're including other others also more all some each may""".split())

SEEDS: dict[str, dict] = {
    "data_sharing": {
        "label": "Data sharing",
        "anchors": ["third part*", "advertis*", "affiliates", "partners", "share*", "sell*"],
        "terms": {
            3: ["sell ... personal information", "sell ... personal data", "sell ... your data",
                "sale of ... personal", "share* ... advertising partners",
                "share* ... with advertisers", "share* ... personal information ... third part*",
                "disclose* ... personal information ... third part*",
                "share* ... personal data ... third part*", "targeted advertising",
                "cross-context behavioral advertising", "interest-based advertising"],
            2: ["share* ... with third part*", "share* ... with ... affiliates",
                "disclose* ... to ... third part*", "share* ... with ... partners",
                "business partners", "engage third-party compan*", "to these companies",
                "merger ... acquisition", "sale of ... assets", "assign ... transfer",
                "advertising partners", "ad networks", "data brokers", "marketing partners",
                "personalized ads", "third-party advertisers", "share your information",
                "share your personal", "disclose your personal", "sold or shared",
                "targeted ads", "personalized advertising", "share* ... information about you",
                "disclose* ... information about you", "disclose* ... categories of personal information",
                "share* customer content"],
            1: ["third part*", "affiliates", "advertisers", "service providers", "disclose*"],
        },
    },
    "arbitration": {
        "label": "Arbitration & disputes",
        "anchors": ["arbitrat*", "class action", "jury", "disput*", "court"],
        "terms": {
            3: ["binding arbitration", "binding individual arbitration", "class action waiver",
                "waive* ... jury", "waive* ... class action", "waiver of ... jury",
                "agree to arbitrate", "resolved ... by ... arbitration",
                "only on an individual basis", "not ... as a plaintiff or class member",
                "jury trial", "judge or jury", "judge or a jury", "mandatory arbitration",
                "resolve* ... in arbitration", "determined by ... arbitration",
                "waive* ... to sue", "claim on behalf of"],
            2: ["class action", "class arbitration",
                "representative action", "small claims court", "individual capacity",
                "exclusive jurisdiction", "waive* ... right"],
            1: ["arbitration", "arbitrator", "dispute*", "claims", "governing law", "courts"],
        },
    },
    "auto_renewal": {
        "label": "Auto-renewal & billing",
        "anchors": ["subscri*", "renew*", "refund*", "cancel*", "charg*", "fees", "bill*"],
        "terms": {
            3: ["automatically renew*", "auto-renew*", "automatic renewal", "renews automatically",
                "non-refundable", "no refunds", "recurring charge*", "until you cancel",
                "unless you cancel", "will not ... refund*", "no ... refunds or credits",
                "continue ... until cancel*", "authoriz* ... to charge"],
            2: ["recurring", "cancel ... before", "before ... renew*",
                "charge your payment method", "free trial ... charge*", "price changes",
                "change ... price*", "billing cycle", "billing period", "early termination fee",
                "cancellation fee*"],
            1: ["renewal", "subscription*", "refund*", "cancel*", "fees", "payment method"],
        },
    },
    "liability": {
        "label": "Liability & warranties",
        "anchors": ["liab*", "warrant*", "damages", "indemnif*", "as is"],
        "terms": {
            3: ["as is", "as available", "disclaim* ... warrant*", "without warrant* of any kind",
                "limitation of liability", "shall not be liable", "will not be liable",
                "not be liable", "indemnify", "hold harmless", "aggregate liability",
                "at your own risk", "maximum extent permitted", "sole risk", "entire risk"],
            2: ["liable", "indemnification", "consequential damages", "punitive damages",
                "incidental ... damages", "no warrant*", "implied warrant*", "merchantability",
                "we do not guarantee", "not responsible for", "no liability", "no responsibility",
                "remain* liable", "cannot guarantee", "not guarantee", "should not rely",
                "not providing any representations", "no representation*", "not a party to",
                "recover ... legal fees",
                "fullest extent permitted"],
            1: ["liability", "warrant*", "damages"],
        },
    },
    "data_retention": {
        "label": "Data retention",
        "anchors": ["retain*", "retention", "delet*", "backup*", "terminat*", "keep*"],
        "terms": {
            3: ["retain ... indefinitely", "stored indefinitely", "retain* ... after ... terminat*",
                "retain* ... after ... delet*", "after ... account ... deleted ... retain*",
                "backup copies", "even after you delete", "even after ... terminat*",
                "as long as necessary", "perpetual ... license"],
            2: ["indefinitely", "retain* ... information", "retain* ... data",
                "retention period*", "as long as ... needed", "keep ... for as long as",
                "residual copies", "backup*", "survive ... termination", "irrevocable",
                "no longer needed", "will be deleted"],
            1: ["retain*", "retention", "delet*", "archiv*"],
        },
    },
}

NEGATORS = ["do not", "don't", "does not", "doesn't", "will not", "won't", "never", "not"]
# Only these categories are reassuring when negated; "will not be liable" is not.
NEGATABLE = {"data_sharing": ["sell", "share", "rent", "disclos"],
             "data_retention": ["retain", "keep", "store", "save"]}


def tokenize(sentence: str) -> list[str]:
    return re.findall(r"[a-z]+(?:['-][a-z]+)*", sentence.lower())


def count_ngrams(sentences: list[str]) -> dict[int, Counter]:
    counts = {n: Counter() for n in (1, 2, 3)}
    for sentence in sentences:
        tokens = tokenize(sentence)
        for n in counts:
            for i in range(len(tokens) - n + 1):
                gram = tokens[i:i + n]
                # Skip grams made only of filler, or starting or ending with it.
                if gram[0] in STOPWORDS or gram[-1] in STOPWORDS:
                    continue
                counts[n][" ".join(gram)] += 1
    return counts


def load_corpus() -> list[str]:
    sentences = []
    for path in sorted(PROCESSED_DIR.glob("*.json")):
        sentences += json.loads(path.read_text(encoding="utf-8"))["sentences"]
    return sentences


def mine_terms(counts: dict[int, Counter], category: str) -> list[dict]:
    """Frequent corpus bigrams and trigrams that contain a category anchor."""
    anchors = [re.compile(rf"\b{re.escape(a.rstrip('*'))}" + (r"\w*" if a.endswith("*") else r"\b"))
               for a in SEEDS[category]["anchors"]]
    found = []
    for n in (2, 3):
        for gram, count in counts[n].most_common():
            if count >= 5 and any(a.search(gram) for a in anchors):
                found.append({"ngram": gram, "count": count})
    found.sort(key=lambda item: (-item["count"], item["ngram"]))
    return found[:MINED_PER_CATEGORY]


def build_taxonomy(counts: dict[int, Counter]) -> dict:
    categories = {}
    for name, seed in SEEDS.items():
        terms = [{"pattern": pattern, "weight": weight, "source": "seed"}
                 for weight, patterns in sorted(seed["terms"].items(), reverse=True)
                 for pattern in patterns]
        listed = {term["pattern"] for term in terms}
        # Mined n-grams are hints only: weight 1 cannot flag a sentence alone.
        terms += [{"pattern": item["ngram"], "weight": 1, "source": "corpus_ngram",
                   "corpus_count": item["count"]}
                  for item in mine_terms(counts, name) if item["ngram"] not in listed]
        categories[name] = {"label": seed["label"], "terms": terms}
    return {"threshold": THRESHOLD, "gap_words": GAP_WORDS,
            "negation": {"factor": NEGATION_FACTOR, "negators": NEGATORS,
                         "verbs_by_category": NEGATABLE},
            "categories": categories}


def main() -> int:
    sentences = load_corpus()
    if not sentences:
        print("error: no processed sentences; run src.clean first", file=sys.stderr)
        return 1
    counts = count_ngrams(sentences)
    report = {"sentences": len(sentences)}
    for n, name in ((1, "unigrams"), (2, "bigrams"), (3, "trigrams")):
        report[name] = [{"ngram": g, "count": c} for g, c in counts[n].most_common(TOP_N)]
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "ngrams.json").write_text(json.dumps(report, indent=1), encoding="utf-8")

    taxonomy = build_taxonomy(counts)
    TAXONOMY_FILE.write_text(json.dumps(taxonomy, indent=1), encoding="utf-8")
    for name, category in taxonomy["categories"].items():
        mined = sum(t["source"] == "corpus_ngram" for t in category["terms"])
        print(f"  {name:<16} {len(category['terms']):>3} terms ({mined} from corpus n-grams)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
