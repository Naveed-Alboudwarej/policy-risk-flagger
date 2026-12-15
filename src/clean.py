"""Turn raw policy HTML or pasted text into clean, standalone sentences."""
from __future__ import annotations

import json
import re
import sys
import unicodedata

from bs4 import BeautifulSoup

from src.paths import PROCESSED_DIR, RAW_DIR

MIN_WORDS = 6
# A line without closing punctuation is kept only if it is this long.
MIN_WORDS_UNPUNCTUATED = 14

BOILERPLATE_TAGS = ["script", "style", "noscript", "nav", "header", "footer",
                    "aside", "form", "button", "select", "svg", "iframe", "template"]
BOILERPLATE_HINT = re.compile(
    r"cookie|consent|breadcrumb|navbar|nav-|-nav\b|menu|sidebar|footer|skip-link|"
    r"language-?(picker|selector|switch)|toc\b|table-of-contents|share", re.I)
BLOCK_TAGS = ["p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6",
              "br", "tr", "td", "th", "table", "section", "article", "blockquote",
              "dt", "dd", "details", "summary", "main"]
ABBREVIATIONS = ["e.g.", "i.e.", "etc.", "U.S.", "U.K.", "E.U.", "Inc.", "Ltd.",
                 "Co.", "Corp.", "L.L.C.", "No.", "Sec.", "vs.", "v.", "Mr.",
                 "Ms.", "Dr.", "St.", "Cal.", "Civ.", "U.S.C.", "a.m.", "p.m."]
NOISE_LINE = re.compile(
    r"^(back to top|table of contents|skip to|sign (in|up)|log ?in|download|"
    r"last (updated|modified|revised)|effective( date)?\b|copyright|©|"
    r"was this (article|page) helpful|read more|learn more$)", re.I)
HTML_HINT = re.compile(r"<(!doctype|html|body|div|p|span|br|h[1-6]|li|a)\b[^>]*>", re.I)


def normalize(text: str) -> str:
    """Normalise unicode, quotes, dashes and spacing."""
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(str.maketrans({
        "‘": "'", "’": "'", "‛": "'", "“": '"', "”": '"',
        "–": "-", "—": " - ", "‑": "-", " ": " ",
        "​": "", "‎": "", "﻿": "", "­": "",
    }))
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\f\v]+", " ", text)
    return re.sub(r" ?\n ?", "\n", text).strip()


def _strip_boilerplate(soup: BeautifulSoup) -> None:
    for tag in soup(BOILERPLATE_TAGS):
        tag.decompose()
    total = len(soup.get_text()) or 1
    for tag in soup.find_all(["div", "section", "ul"]):
        if tag.decomposed:
            continue
        hint = " ".join([tag.get("id") or "", tag.get("role") or "", *(tag.get("class") or [])])
        # The size guard protects wrappers such as class="page-with-sidebar".
        if BOILERPLATE_HINT.search(hint) and len(tag.get_text()) < 0.3 * total:
            tag.decompose()


def extract_text(raw: str) -> str:
    """Return the readable policy text, one block element per line."""
    if not HTML_HINT.search(raw):
        return normalize(raw)
    soup = BeautifulSoup(raw, "html.parser")
    _strip_boilerplate(soup)
    body = soup.body or soup
    body_length = len(body.get_text(strip=True))
    candidates = soup.select("main, article, [role=main]")
    container = max(candidates, key=lambda t: len(t.get_text(strip=True)), default=body)
    if len(container.get_text(strip=True)) < 0.5 * body_length:
        container = body
    # Source line breaks inside a paragraph are just spaces in HTML.
    for string in list(container.find_all(string=True)):
        if "\n" in string:
            string.replace_with(re.sub(r"\s+", " ", string))
    for tag in container.find_all(BLOCK_TAGS):
        tag.insert(0, "\n")
        tag.append("\n")
    return normalize(re.sub(r"\n\s*\n+", "\n", container.get_text()))


def _rejoin_wrapped_lines(text: str) -> list[str]:
    """Undo hard wrapping, as found in text copied out of a PDF or email."""
    lines: list[str] = []
    for line in (part.strip() for part in text.split("\n")):
        if not line:
            lines.append("")
        elif lines and lines[-1] and not re.search(r"[.!?:;]$", lines[-1]) and line[0].islower():
            lines[-1] += " " + line
        else:
            lines.append(line)
    return [line for line in lines if line]


def _split_line(line: str) -> list[str]:
    for abbreviation in ABBREVIATIONS:
        line = re.sub(rf"(?<![\w.]){re.escape(abbreviation)}",
                      abbreviation.replace(".", "\x00"), line)
    parts = re.split(r"(?:(?<=[.!?])|(?<=[.!?][\"')\]]))\s+(?=[\"'(\[]?[A-Z0-9])", line)
    return [part.replace("\x00", ".").strip() for part in parts]


def _is_sentence(sentence: str) -> bool:
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", sentence)
    if len(words) < MIN_WORDS or NOISE_LINE.match(sentence):
        return False
    if re.search(r"[.!?][\"')\]]*$", sentence):
        return True
    return len(words) >= MIN_WORDS_UNPUNCTUATED


def split_sentences(text: str) -> list[str]:
    """Split cleaned text into unique sentences, dropping headings and fragments."""
    sentences, seen = [], set()
    for line in _rejoin_wrapped_lines(text):
        # Remove list markers and section numbers such as "12.3 " or "(a) ".
        line = re.sub(r"^(?:[•·●*\-]\s*|\(?[a-z0-9]{1,3}\)\s+|(?:\d+\.)+\d*\s+)", "", line)
        for sentence in _split_line(line):
            key = sentence.lower()
            if key not in seen and _is_sentence(sentence):
                seen.add(key)
                sentences.append(sentence)
    return sentences


def process(raw: str) -> list[str]:
    return split_sentences(extract_text(raw))


def main() -> int:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(RAW_DIR.glob("*.html"))
    total = 0
    for path in files:
        sentences = process(path.read_text(encoding="utf-8"))
        payload = {"id": path.stem, "sentences": sentences}
        (PROCESSED_DIR / f"{path.stem}.json").write_text(
            json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
        total += len(sentences)
        print(f"  {path.stem:<22} {len(sentences):>5} sentences")
    print(f"{total} sentences from {len(files)} documents")
    return 0 if total else 1


if __name__ == "__main__":
    sys.exit(main())
