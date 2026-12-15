"""Download public privacy policies and terms of service into data/raw/.

Each document has one or more candidate URLs. A fetch is retried, validated
(so error pages and JavaScript-only shells are rejected) and, if every URL
fails, any previously saved copy is kept. robots.txt is honoured.

Documents marked "role": "test" are used only to sample the untouched test set.
Use --role test (or corpus) to download one group.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup, Comment

from src.clean import extract_text
from src.paths import RAW_DIR, REPORTS_DIR, SOURCES_FILE

USER_AGENT = "PolicyRiskFlagger/1.0 (research tool; fetches public policy pages)"
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}
TIMEOUT = 25
ATTEMPTS = 3
MIN_CHARS = 4000
MIN_DOCUMENTS = 10
LEGAL_WORDS = ("privacy", "terms", "agreement", "personal", "liability")

_robots_cache: dict[str, RobotFileParser | None] = {}


def allowed_by_robots(session: requests.Session, url: str) -> bool:
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    if origin not in _robots_cache:
        parser = None
        try:
            response = session.get(f"{origin}/robots.txt", timeout=TIMEOUT)
            if response.ok:
                parser = RobotFileParser()
                parser.parse(response.text.splitlines())
        except requests.RequestException:
            pass  # An unreachable robots.txt states no restriction.
        _robots_cache[origin] = parser
    parser = _robots_cache[origin]
    return parser is None or parser.can_fetch(USER_AGENT, url)


def shrink_html(html: str) -> str:
    """Drop scripts, styles and media so the saved raw copy stays small."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "img", "video",
                     "iframe", "link", "meta", "picture", "source"]):
        tag.decompose()
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()
    for tag in soup.find_all(True):
        keep = {k: v for k, v in tag.attrs.items() if k in ("id", "class", "role", "lang")}
        tag.attrs = keep
    lines = (line.strip() for line in str(soup).splitlines())
    return "\n".join(line for line in lines if line)


def validate(text: str) -> str | None:
    """Return why the text is unusable, or None if it looks like a policy."""
    if len(text) < MIN_CHARS:
        return f"only {len(text)} characters of text (JavaScript shell or error page)"
    lowered = text.lower()
    if sum(word in lowered for word in LEGAL_WORDS) < 2:
        return "does not read like a policy"
    if sum(lowered.count(w) for w in (" the ", " you ", " and ")) < 40:
        return "does not look like English prose"
    return None


def fetch(session: requests.Session, url: str) -> str:
    error = "unknown error"
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = session.get(url, timeout=TIMEOUT)
            if response.status_code == 200:
                if "charset" not in response.headers.get("content-type", "").lower():
                    response.encoding = "utf-8"
                return response.text
            error = f"HTTP {response.status_code}"
            if response.status_code < 500 and response.status_code != 429:
                break  # A refusal or missing page will not change on retry.
        except requests.RequestException as exc:
            error = type(exc).__name__
        if attempt < ATTEMPTS:
            time.sleep(2 * attempt)
    raise RuntimeError(error)


def collect_one(session: requests.Session, document: dict) -> dict:
    target = RAW_DIR / f"{document['id']}.html"
    errors = []
    for url in document["urls"]:
        if not allowed_by_robots(session, url):
            errors.append(f"{url}: disallowed by robots.txt")
            continue
        try:
            html = shrink_html(fetch(session, url))
        except RuntimeError as exc:
            errors.append(f"{url}: {exc}")
            continue
        text = extract_text(html)
        problem = validate(text)
        if problem:
            errors.append(f"{url}: {problem}")
            continue
        target.write_text(html, encoding="utf-8")
        return {"id": document["id"], "status": "fetched", "url": url,
                "characters": len(text), "errors": errors}
    status = "kept_previous_copy" if target.exists() else "failed"
    return {"id": document["id"], "status": status, "url": None, "errors": errors}


def main(role: str | None = None) -> int:
    documents = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))["documents"]
    chosen = [d for d in documents if role in (None, d.get("role", "corpus"))]
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update(HEADERS)

    results = []
    for document in chosen:
        result = collect_one(session, document)
        results.append(result)
        print(f"  {result['status']:<20} {document['id']}", flush=True)
        for error in result["errors"]:
            print(f"      - {error}")

    # A partial run keeps the earlier entries for the documents it skipped.
    log_file = REPORTS_DIR / "collection_log.json"
    if role and log_file.exists():
        fetched = {r["id"] for r in results}
        results = [r for r in json.loads(log_file.read_text(encoding="utf-8"))["results"]
                   if r["id"] not in fetched] + results

    available = sum(r["status"] != "failed" for r in results)
    log = {"collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "available_documents": available, "results": results}
    log_file.write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(f"{available} of {len(results)} documents available")
    if available < MIN_DOCUMENTS:
        print(f"error: fewer than {MIN_DOCUMENTS} documents", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download policy documents.")
    parser.add_argument("--role", choices=["corpus", "test"])
    sys.exit(main(parser.parse_args().role))
