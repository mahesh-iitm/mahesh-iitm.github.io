#!/usr/bin/env python3
"""Fetch Prof. Mahesh V. Panchagnula's publications from OpenAlex and write publications.json.

Runs weekly from .github/workflows/publications.yml. Standard library only.
"""
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

AUTHOR_ID = "A5012495817"          # OpenAlex author id
ORCID = "0000-0003-2943-6900"
MAILTO = "mvp@iitm.ac.in"          # OpenAlex "polite pool"
OUT = Path(__file__).resolve().parent.parent / "publications.json"
KEEP_TYPES = {"article", "review", "book-chapter", "book", "preprint", "letter", "dissertation"}
API = "https://api.openalex.org"


def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": f"mvp-site (mailto:{MAILTO})"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # network hiccup: back off and retry
            if i == tries - 1:
                raise
            print(f"retry {i + 1}: {e}", file=sys.stderr)
            time.sleep(5 * (i + 1))


def norm(title):
    return re.sub(r"[^a-z0-9]", "", (title or "").lower())[:120]


def venue_kind(w):
    loc = w.get("primary_location") or {}
    src = loc.get("source") or {}
    stype = src.get("type") or ""
    if w.get("type") == "preprint" or stype == "repository":
        return "Preprint"
    if stype == "conference":
        return "Conference"
    if w.get("type") in ("book-chapter", "book"):
        return "Book"
    return "Journal"


def main():
    works, cursor = [], "*"
    while cursor:
        url = (f"{API}/works?filter=authorships.author.id:{AUTHOR_ID}"
               f"&per-page=200&cursor={cursor}&mailto={MAILTO}")
        page = get(url)
        works += page["results"]
        cursor = page["meta"].get("next_cursor")
        if not page["results"]:
            break

    author = get(f"{API}/authors/{AUTHOR_ID}?mailto={MAILTO}")

    best = {}
    for w in works:
        title = (w.get("title") or "").strip()
        if not title or w.get("is_retracted") or w.get("type") not in KEEP_TYPES:
            continue
        loc = w.get("primary_location") or {}
        src = loc.get("source") or {}
        authors = [a["author"]["display_name"] for a in w.get("authorships", [])]
        rec = {
            "title": re.sub(r"<[^>]+>", "", title),
            "year": w.get("publication_year"),
            "date": w.get("publication_date"),
            "authors": authors,
            "venue": src.get("display_name") or "",
            "kind": venue_kind(w),
            "doi": w.get("doi"),
            "url": w.get("doi") or loc.get("landing_page_url") or w.get("id"),
            "cited_by": w.get("cited_by_count", 0),
        }
        key = norm(rec["title"])
        old = best.get(key)
        # Prefer the published version over a preprint, then the more cited record.
        rank = lambda r: (r["kind"] != "Preprint", bool(r["doi"]), r["cited_by"])
        if old is None or rank(rec) > rank(old):
            if old:  # keep the citation count of the better-cited duplicate
                rec["cited_by"] = max(rec["cited_by"], old["cited_by"])
            best[key] = rec
        else:
            old["cited_by"] = max(old["cited_by"], rec["cited_by"])

    pubs = sorted(best.values(), key=lambda r: (r["date"] or "", r["title"]), reverse=True)
    if len(pubs) < 20:
        sys.exit(f"Only {len(pubs)} works found; refusing to overwrite {OUT.name}.")

    data = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "source": f"https://openalex.org/{AUTHOR_ID}",
        "orcid": f"https://orcid.org/{ORCID}",
        "total_citations": author.get("cited_by_count"),
        "h_index": (author.get("summary_stats") or {}).get("h_index"),
        "count": len(pubs),
        "publications": pubs,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {len(pubs)} publications to {OUT}")


if __name__ == "__main__":
    main()
