"""Count n-grams over the corpus and build config/taxonomy.json.

Edit the SEEDS below, not the JSON: each run regenerates taxonomy.json.

Pattern syntax (matched case-insensitively on whole words):
  "sell your data"      exact phrase
  "retain*"             "*" matches any word ending
  "sell ... data"       "..." allows up to GAP_WORDS words in between
  "<SHARE> ... <DATA>"  "<NAME>" is any entry of LEXICONS[NAME]
Weights: 3 = high signal on its own, 2 = clear signal, 1 = weak hint.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter

from src.paths import PROCESSED_DIR, REPORTS_DIR, SOURCES_FILE, TAXONOMY_FILE

GAP_WORDS = 8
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
                "at your own risk", "sole risk", "entire risk"],
            2: ["liable", "indemnification", "consequential damages", "punitive damages",
                "incidental ... damages", "no warrant*", "implied warrant*", "merchantability",
                "we do not guarantee", "not responsible for", "no liability", "no responsibility",
                "remain* liable", "cannot guarantee", "not guarantee", "should not rely",
                "not providing any representations", "no representation*", "not a party to",
                "recover ... legal fees",
                "fullest extent permitted"],
            1: ["liability", "warrant*", "damages", "maximum extent permitted"],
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

# Concepts that clauses are built from. Frames combine them in either order.
LEXICONS = {
    "SHARE": ["share", "shares", "shared", "sharing", "disclose*", "disclosing", "disclosure*",
              "sell", "sells", "sold", "selling", "sale", "rent", "transfer*", "provide",
              "provides", "provided", "give", "send", "sends", "sent", "pass", "passes",
              "passed", "passing", "exchange*"],
    "DATA": ["information", "data", "email address*", "content", "details", "activity"],
    "RECIPIENT": ["third part*", "partners", "advertis*", "affiliate*", "vendor*", "contractor*",
                  "subsidiar*", "service provider*", "processors", "companies", "organi?ations",
                  "law enforcement", "authorities", "government*", "other platforms", "buyer",
                  "acquirer", "successor"],
    "RECEIVE": ["collect", "collects", "access", "accesses", "receive", "receives", "obtain",
                "obtains", "use", "uses", "track", "tracks"],
    "PROVIDER": ["we", "company", "licensors", "suppliers", "affiliates", "distributors"],
    "NOT": ["not", "no", "never", "cannot", "can't", "won't", "don't", "doesn't", "aren't",
            "isn't", "neither", "nor"],
    "ANSWERABLE": ["liable", "responsible", "liability", "responsibility", "accountable",
                   "obligation*", "obligated"],
    "PROMISE": ["guarantee*", "warrant*", "promise*", "ensure", "represent", "representation*",
                "assurance*", "endorse*", "control", "vouch"],
    "HARM": ["loss", "losses", "damage*", "claim", "claims", "cost", "costs", "expenses",
             "liabilities", "fees", "charges", "risk*"],
    "BEAR": ["responsible for", "liable for", "bear", "pay", "reimburse", "cover", "compensate"],
    "CHARGE": ["charge", "charged", "charges", "bill", "billed", "billing", "debit", "deduct"],
    "PERIOD": ["monthly", "annual*", "yearly", "weekly", "recurring", "periodic*",
               "each month", "each year", "every month", "every year", "billing period",
               "billing cycle", "subscription*", "renewal*", "automatic*"],
    "MONEY_BACK": ["refund*", "credit*", "reimbursement*"],
    "KEEP": ["keep", "keeps", "kept", "retain*", "store", "stores", "stored", "preserve*",
             "maintain*", "hold"],
    "LASTING": ["as long as", "indefinitely", "after you", "even after", "even if", "longer",
                "period of time", "forever", "permanent*", "until we", "for up to"],
}

FRAMES: dict[str, dict[int, list[str]]] = {
    "data_sharing": {
        2: ["<SHARE> ... <DATA> ... <RECIPIENT>", "<SHARE> ... <RECIPIENT> ... <DATA>",
            "<SHARE> ... with ... <RECIPIENT>", "<DATA> ... <SHARE> ... <RECIPIENT>",
            "<RECIPIENT> ... may <RECEIVE> ... <DATA>", "<RECIPIENT> ... <RECEIVE> your",
            "advertis* ... on other", "cookies ... advertis*", "advertis* ... cookies",
            "targeted ... advertis*", "personalized ... advertis*", "tailored ... advertis*",
            "ad campaigns", "disclose* ... for a business purpose",
            "<DATA> ... to train ... models", "bankruptcy ... <DATA>", "acquisition ... <DATA>"],
    },
    "arbitration": {
        3: ["will arbitrate", "shall be arbitrated", "resolved ... through ... arbitration",
            "resolved ... by ... arbitrator", "settled by ... arbitration",
            "individual basis", "individual capacity", "no ... class action*",
            "not ... class action*", "waive* ... trial", "waive* ... court",
            "give up ... right", "instead of ... court", "rather than ... court",
            "arbitrator ... exclusive authority"],
        2: ["must be <SHARE> within", "claim ... within one year", "permanently barred",
            "forever barred", "waive* ... claim*", "release* ... from ... claim*",
            "only ... on an individual", "no judge"],
    },
    "auto_renewal": {
        3: ["renew* automatically", "automatically ... renew*", "nonrefundable",
            "<NOT> ... <MONEY_BACK> ... partial*", "will not be refunded"],
        2: ["<CHARGE> ... <PERIOD>", "<PERIOD> ... <CHARGE>", "you authorize ... <CHARGE>",
            "authoriz* us ... <CHARGE>", "<NOT> ... <MONEY_BACK>", "non-refundable ... fee*",
            "cancellation ... fee*", "late ... fee*", "trial ... <CHARGE>",
            "will be <CHARGE>", "change* ... fees", "increase* ... price*",
            "cancel* ... before ... renew*", "continue* ... <CHARGE>"],
    },
    "liability": {
        3: ["<PROVIDER> ... <NOT> ... <ANSWERABLE>", "<NOT> ... <ANSWERABLE> ... for",
            "<PROVIDER> ... <NOT> ... <PROMISE>", "without ... <ANSWERABLE>",
            "without ... <PROMISE> of", "liability ... limited", "limit* ... liability",
            "exclu* ... liability", "disclaim*", "sole remedy", "liability ... exceed",
            "release* ... from ... <HARM>"],
        2: ["<NOT> ... <PROMISE>", "you ... <BEAR> ... <HARM>", "you ... <BEAR> ... amount*",
            "<ANSWERABLE> for ... full amount", "at your ... risk", "rely ... own risk",
            "has no obligation", "have no obligation", "only liable", "not ... a party to",
            "defend ... harmless", "remove ... without notice"],
    },
    "data_retention": {
        2: ["<KEEP> ... <DATA> ... <LASTING>", "<KEEP> ... <LASTING>",
            "<LASTING> ... <KEEP>", "<DATA> ... <KEEP> ... <LASTING>",
            "<DATA> ... <LASTING> ... delet*", "may not ... be ... delet*",
            "not ... able to delete", "copies ... remain", "remain* ... after ... delet*",
            "delet* ... after ... terminat*", "content ... will be ... delet*"],
    },
}

# (category, factor, strongest weight it can override, regular expression)
SUPPRESSORS = [
    # Arbitration mechanics: who files what, where, and who pays.
    ("arbitration", 0.4, 2, r"\b(serve[sd]? (the|a) demand|demand for arbitration|hearing|tolled|"
     r"filing fees?|arbitration (rules|provider|fees?|award)|mediat\w+|bellwether|JAMS|AAA)\b"),
    # Wording that helps the user.
    ("arbitration", 0.25, 3, r"\b(may participate in (a )?[\w, -]*settlement|we will pay|"
     r"will pay the [\w' ]*fees?|waiver of certain [\w ]*costs|does not prevent you)\b"),
    ("arbitration", 0.3, 3, r"\b(opt[- ]?out of (this |the )?(agreement|arbitration)|"
     r"(attempt|try) to resolve [\w ]*informally)\b"),
    # Definitions, headings and pointers to other sections.
    ("arbitration", 0.4, 2, r"^(please read|read this|\W?[\w ]+\W? (means|has the meaning))"),
    ("liability", 0.3, 3, r"\b((do|does|will|shall) not apply|may not apply to you|"
     r"(do|does) not (limit|exclude|affect)|nothing in (these|this) [\w ]+ (limits|excludes)|"
     r"do not have to indemnify|we are responsible (to you|for))\b"),
    ("auto_renewal", 0.3, 2, r"\b(you (can|may) cancel|without (any )?(cost|charge)|free of charge|"
     r"(will not|won't) (be )?charge|no (additional )?fee|we will refund|in advance of)\b"),
    ("data_retention", 0.3, 2, r"\b(shortest possible|you (can|may) delete|"
     r"anonymous|on your (own )?device)\b"),
    ("data_sharing", 0.3, 2, r"\b(aggregated or de-?identified|standard contractual clauses|"
     r"(require|requires) [\w ,]+ to (follow|agree))\b"),
]

# A match containing this wording is dropped: the cost falls on the provider.
# (category, regular expression)
EXCLUSIONS = [
    ("liability", r"\b(we|the company)(\s+(will|shall)(\s+also)?|'ll)\s+(pay|bear|cover|reimburse)\b"),
    # A named company absorbing dispute fees, e.g. "Acme will pay the filing fees".
    ("liability", r"\b(?!(?:you|user|customer|subscriber|member|claimant|party)\b)[\w']+\s+"
     r"(will|shall)\s+(pay|bear|cover|reimburse)\b[\w' ]{0,30}?"
     r"\b(filing|arbitration|administrative|arbitrator'?s?)\s+(fees?|costs?)\b"),
]

# Clause-level negation, opt-outs and carve-outs (see Reversal in src/scorer.py).
REVERSAL = {
    "factor": NEGATION_FACTOR,
    # How many words may separate a cue from the match it reverses.
    "reach_words": 6,
    "clause_break": r"[;:]|\b(but|however|unless|except|although|yet|otherwise)\b",
    # An exception that brings the risk back.
    "reopener": r"\b(except|other than|apart from)\s+(to|with|for|when we|where we|our)\b",
    "leadin": r"\bnothing (in|within) (this|these)\b[\w' ,]{0,60}?\b(waive|require|limit|exclude|"
              r"affect|restrict|remove)s?\b",
    "reserved": r"\b(our|its|the company's) (rights?|ability|discretion)\b",
    "optout": r"\byou (may|can|are able to|are free to|have the right to)( also| always)? "
              r"(opt[- ]?out of|decline|refuse|reject)\b",
    "negators": ["not", "no", "never", "neither", "cannot", "can't", "won't", "don't",
                 "doesn't", "isn't", "aren't", "under no circumstances"],
    # Only these words may sit between a negator and the risk word.
    "fillers": ["be", "been", "being", "is", "are", "will", "would", "shall", "may", "do",
                "does", "we", "you", "and", "nor", "our", "partners", "affiliates",
                "circumstances", "ever", "directly", "knowingly", "currently", "otherwise",
                "automatically", "actually", "a", "an", "any", "the", "your", "this",
                "require", "requires", "required", "to", "need", "needed", "obligated",
                "binding", "mandatory", "individual", "additional", "hidden", "have", "has"],
    # "does not use <any length of list> to train ... models"
    "spans": {
        "data_sharing": r"\b(not|never) use[sd]?\b(?:(?!\b(but|however|unless|except)\b)[^.;]){0,300}?"
                        r"\bto train\b[^.;]{0,80}?\bmodels?\b",
    },
    "targets": {
        "data_sharing": r"sell|sold|selling|sale|shar|rent|disclos|transfer|pass|provid|use|train",
        "data_retention": r"retain|retention|keep|kept|stor|sav",
        "auto_renewal": r"renew|recurring|charg|bill|fee",
        "arbitration": r"arbitrat|waiv",
        # "not liable" is itself the risk; only these words can be reversed.
        "liability": r"disclaim|exclu|limit",
    },
}

NEGATORS = ["do not", "don't", "does not", "doesn't", "will not", "won't", "never", "not"]
# Only these categories are reassuring when negated; "will not be liable" is not.
NEGATABLE = {"data_sharing": ["sell", "share", "rent", "disclos", "use", "train", "passed",
                              "passing", "pass on"],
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
    """Sentences to mine. Test documents are left out so they stay unseen."""
    documents = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))["documents"]
    held_out = {d["id"] for d in documents if d.get("role") == "test"}
    sentences = []
    for path in sorted(PROCESSED_DIR.glob("*.json")):
        if path.stem in held_out:
            continue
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
        terms += [{"pattern": pattern, "weight": weight, "source": "frame"}
                  for weight, patterns in sorted(FRAMES[name].items(), reverse=True)
                  for pattern in patterns]
        listed = {term["pattern"] for term in terms}
        # Mined n-grams are hints only: weight 1 cannot flag a sentence alone.
        terms += [{"pattern": item["ngram"], "weight": 1, "source": "corpus_ngram",
                   "corpus_count": item["count"]}
                  for item in mine_terms(counts, name) if item["ngram"] not in listed]
        categories[name] = {"label": seed["label"], "terms": terms}
    return {"threshold": THRESHOLD, "gap_words": GAP_WORDS, "lexicons": LEXICONS,
            "suppressors": [{"category": c, "factor": f, "max_weight": w, "regex": r}
                            for c, f, w, r in SUPPRESSORS],
            "exclusions": [{"category": c, "regex": r} for c, r in EXCLUSIONS],
            "reversal": REVERSAL,
            "negation": {"factor": NEGATION_FACTOR, "negators": NEGATORS,
                         "unless": r"\b(but|however)\b", "verbs_by_category": NEGATABLE},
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
