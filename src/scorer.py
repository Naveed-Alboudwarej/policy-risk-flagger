"""Score sentences against the taxonomy and build a red-flag summary.

Within a category, overlapping matches count once (the heaviest wins), so
"binding arbitration" does not also score "arbitration". A sentence's overall
score is the sum of its category scores.

A taxonomy may also define:
  lexicons     named word lists, used in patterns as <NAME>
  suppressors  wording (procedure, exemptions, reassurances) that scales a
               category's score down unless a stronger phrase than the
               suppressor's max_weight matched
  exclusions   wording that shows a match does not apply (the provider paying
               a cost); such a match is dropped and other matches still count
  reversal     negators, protective lead-ins and opt-outs that turn a match
               around; judged match by match within its own clause, and used
               in place of the older sentence-wide "negation" discount
Older taxonomy files without these keys score exactly as they used to.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from src.paths import TAXONOMY_FILE


@dataclass
class ScoredSentence:
    index: int
    text: str
    score: float
    is_risky: bool
    category_scores: dict[str, float] = field(default_factory=dict)
    categories: list[str] = field(default_factory=list)
    matched_terms: list[str] = field(default_factory=list)
    spans: list[tuple[int, int]] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def compile_pattern(pattern: str, gap_words: int, lexicons: dict | None = None) -> re.Pattern:
    def word(token: str) -> str:
        if token.startswith("<") and token.endswith(">"):
            return "(?:" + "|".join(phrase(entry) for entry in lexicons[token[1:-1]]) + ")"
        # A hyphen is optional: "non-refundable" also matches "nonrefundable".
        stem = re.escape(token.rstrip("*")).replace(r"\-", "-?")
        return stem + (r"[\w'-]*" if token.endswith("*") else "")

    def phrase(words: str) -> str:
        return r"[\s-]+".join(word(t) for t in words.split())

    segments = [phrase(segment) for segment in pattern.split("...")]
    # The gap may contain words and commas but never ends a sentence.
    gap = rf"(?:[^\w.!?;]+[\w'-]+){{0,{gap_words}}}?[^\w.!?;]+"
    return re.compile(rf"(?<![\w-]){gap.join(segments)}(?![\w-])", re.I)


class Reversal:
    """Decides whether a matched phrase is negated, opted out of or carved out.

    A cue only reaches matches in its own clause, so "we do not sell it, but we
    share it" still flags the sharing. An exception that reopens the risk
    ("except to our affiliates") cancels a negation.
    """

    def __init__(self, config: dict):
        def one_of(words):
            return "|".join(sorted(map(re.escape, words), key=len, reverse=True))

        self.factor: float = config["factor"]
        self.reach: int = config["reach_words"]
        self.clause_break = re.compile(config["clause_break"], re.I)
        self.reopener = re.compile(config["reopener"], re.I)
        self.leadin = re.compile(config["leadin"], re.I)
        self.optout = re.compile(config["optout"], re.I)
        # "nothing limits OUR right to ..." protects the company, not the user.
        self.reserved = re.compile(config["reserved"], re.I)
        # Whole stretches a denial covers, however long the list inside them.
        self.spans = {name: re.compile(regex, re.I) for name, regex in config["spans"].items()}
        negator, filler = one_of(config["negators"]), one_of(config["fillers"])
        self.negations = {}
        for name, target in config["targets"].items():
            # negator, filler words only, the risk word, then any "or ..." list of them
            forward = (rf"\b(?:{negator})(?![\w'-])(?:[\s,]+(?:{filler}|{negator})(?![\w'-])){{0,6}}?"
                       rf"[\s,]+[\"']?(?:{target})[\w'-]*[\"']?"
                       rf"(?:(?:(?:\s+[\w'-]+){{0,3}}?\s*,?\s*\b(?:or|nor)\s+|\s*,\s*)"
                       rf"[\"']?(?:{target})[\w'-]*[\"']?)*")
            # "we share no personal information"
            backward = rf"\b(?:{target})[\w'-]*\s+no(?![\w'-])"
            self.negations[name] = re.compile(rf"{forward}|{backward}", re.I)

    def _same_clause(self, text: str, cue_end: int, start: int) -> bool:
        """True if the match starts shortly after the cue, with no break between."""
        between = text[cue_end:start]
        return (start >= cue_end and "," not in between and not self.clause_break.search(between)
                and len(between.split()) <= self.reach)

    def applies(self, category: str, text: str, start: int, end: int) -> bool:
        span = self.spans.get(category)
        if any(start < cue.end() and end > cue.start() for cue in (span.finditer(text) if span else ())):
            return True
        negation = self.negations.get(category)
        for cue in negation.finditer(text) if negation else ():
            overlaps = start < cue.end() and end > cue.start()
            if (overlaps or self._same_clause(text, cue.end(), start)) \
                    and not self.reopener.search(text, cue.end()) \
                    and not self.reserved.search(text[cue.start():end]):
                return True
        for cue in self.leadin.finditer(text):
            if ((start < cue.end() and end > cue.start()) or self._same_clause(text, cue.end(), start)) \
                    and not self.reserved.search(text[cue.start():end]):
                return True
        return any(self._same_clause(text, cue.end(), start)
                   or (cue.start() <= start < cue.end()) for cue in self.optout.finditer(text))


class Scorer:
    def __init__(self, taxonomy: dict | None = None, path: Path = TAXONOMY_FILE):
        taxonomy = taxonomy or json.loads(Path(path).read_text(encoding="utf-8"))
        self.threshold: float = taxonomy["threshold"]
        self.labels = {name: c["label"] for name, c in taxonomy["categories"].items()}
        gap = taxonomy["gap_words"]
        lexicons = taxonomy.get("lexicons")
        self.patterns = {
            name: [(compile_pattern(t["pattern"], gap, lexicons), t["pattern"], t["weight"])
                   for t in category["terms"]]
            for name, category in taxonomy["categories"].items()
        }
        negation = taxonomy["negation"]
        self.negation_factor = negation["factor"]
        negators = "|".join(map(re.escape, negation["negators"]))
        self.negations = {
            name: re.compile(rf"\b(?:{negators})\b(?:\s+[\w'-]+){{0,2}}?\s+[\"']?"
                             rf"(?:{'|'.join(map(re.escape, verbs))})", re.I)
            for name, verbs in negation["verbs_by_category"].items()
        }
        reversal = taxonomy.get("reversal")
        self.reversal = Reversal(reversal) if reversal else None
        # A contrast ("we don't sell it, but ...") cancels the reassurance.
        contrast = negation.get("unless")
        self.contrast = re.compile(contrast, re.I) if contrast else None
        self.suppressors = [(s["category"], re.compile(s["regex"], re.I), s["factor"],
                             s["max_weight"]) for s in taxonomy.get("suppressors", [])]
        self.exclusions: dict[str, list[re.Pattern]] = {}
        for rule in taxonomy.get("exclusions", []):
            self.exclusions.setdefault(rule["category"], []).append(re.compile(rule["regex"], re.I))

    def _score_category(self, name: str, text: str):
        matches = []
        for regex, pattern, weight in self.patterns[name]:
            for found in regex.finditer(text):
                if any(rule.search(found.group()) for rule in self.exclusions.get(name, [])):
                    continue
                matches.append((found.start(), found.end(), pattern, weight))
        matches.sort(key=lambda m: (-m[3], -(m[1] - m[0]), m[0]))
        chosen, seen_patterns = [], set()
        for start, end, pattern, weight in matches:
            overlaps = any(start < e and end > s for s, e, _, _ in chosen)
            if not overlaps and pattern not in seen_patterns:
                chosen.append((start, end, pattern, weight))
                seen_patterns.add(pattern)
        factors = [1.0] * len(chosen)
        if self.reversal:
            factors = [self.reversal.factor if self.reversal.applies(name, text, m[0], m[1]) else 1.0
                       for m in chosen]
            # Once something is reversed, leftover weak hints cannot carry the flag.
            if min(factors, default=1.0) < 1 and not any(
                    f == 1.0 and m[3] > 1 for f, m in zip(factors, chosen)):
                factors = [self.reversal.factor] * len(chosen)
        # Weak hints alone should not add up to a flag.
        strong = sum(f * m[3] for f, m in zip(factors, chosen) if m[3] > 1)
        weak = sum(f * m[3] for f, m in zip(factors, chosen) if m[3] <= 1)
        score = float(strong + min(weak, 1.5))
        negation = None if self.reversal else self.negations.get(name)
        if score and negation and negation.search(text):
            if not (self.contrast and self.contrast.search(text)):
                score *= self.negation_factor
        if score:
            strongest = max(m[3] for m in chosen)
            factors = [factor for category, regex, factor, max_weight in self.suppressors
                       if category == name and strongest <= max_weight and regex.search(text)]
            score *= min(factors, default=1.0)
        return score, chosen

    def score(self, text: str, index: int = 0) -> ScoredSentence:
        category_scores, terms, spans, matched = {}, [], [], {}
        for name in self.patterns:
            value, chosen = self._score_category(name, text)
            if value:
                category_scores[name] = round(value, 2)
                matched[name] = chosen
        flagged = [n for n, v in category_scores.items() if v >= self.threshold]
        flagged.sort(key=lambda n: -category_scores[n])
        for name in flagged:
            for start, end, _, _ in sorted(matched[name]):
                spans.append((start, end))
                if text[start:end].lower() not in terms:
                    terms.append(text[start:end].lower())
        return ScoredSentence(
            index=index, text=text, score=round(sum(category_scores.values()), 2),
            is_risky=bool(flagged), category_scores=category_scores,
            categories=flagged, matched_terms=terms, spans=sorted(spans))

    def score_all(self, sentences: list[str]) -> list[ScoredSentence]:
        return [self.score(text, i) for i, text in enumerate(sentences)]

    def summarize(self, scored: list[ScoredSentence], limit: int = 7) -> list[ScoredSentence]:
        """Top flagged sentences: the best of each category first, then by score.

        Returns fewer than five only when fewer sentences are flagged.
        """
        ranked = sorted((s for s in scored if s.is_risky), key=lambda s: (-s.score, s.index))
        picked: list[ScoredSentence] = []
        for name in self.patterns:
            best = next((s for s in ranked if name in s.categories and s not in picked), None)
            if best:
                picked.append(best)
        picked += [s for s in ranked if s not in picked]
        return sorted(picked[:limit], key=lambda s: (-s.score, s.index))

    def breakdown(self, scored: list[ScoredSentence]) -> dict[str, dict]:
        return {
            name: {
                "label": self.labels[name],
                "flagged_sentences": sum(name in s.categories for s in scored),
                "total_score": round(sum(s.category_scores.get(name, 0)
                                         for s in scored if name in s.categories), 2),
            }
            for name in self.patterns
        }
