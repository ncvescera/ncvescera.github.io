"""Save the papers of a Google Scholar profile to _data/generated/publications.json.

The profile address comes from "google_scholar" in _config.yml.

Google Scholar has no official API, so this reads the public profile page once per
run (up to 100 papers). If Scholar refuses the request and the SERPAPI_KEY
environment variable is set, the same list is requested from SerpApi instead.
If everything fails, the saved list is left as it was and the script exits with 1.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import requests
import yaml
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "_data" / "generated" / "publications.json"
EXTRAS = ROOT / "_data" / "papers.yml"
SCHOLAR = "https://scholar.google.com"
USER_AGENT = "academic-website-sync/1.0 (personal homepage, about one request per week)"
TIMEOUT = 30


class FetchError(Exception):
    pass


def annotate(level, message):
    """Print a message that GitHub Actions also shows on the run's summary page."""
    print(f"::{level}::{message}" if os.getenv("GITHUB_ACTIONS") else f"{level}: {message}")


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def to_int(text):
    digits = re.sub(r"\D", "", str(text or ""))
    return int(digits) if digits else None


def read_scholar_id(config):
    value = str(config.get("google_scholar") or "").strip()
    if not value:
        return None
    match = re.search(r"[?&]user=([\w-]+)", value) or re.fullmatch(r"([\w-]+)", value)
    if not match:
        sys.exit(f'google_scholar in _config.yml has no "user=" part: {value}')
    return match.group(1)


def parse_profile(html):
    """Return the papers on a Scholar profile page, or raise if it is not one."""
    soup = BeautifulSoup(html, "html.parser")
    if not soup.select_one("#gsc_prf_in"):
        title = clean(soup.title.get_text()) if soup.title else "no title"
        raise FetchError(f'Google Scholar sent a different page ("{title}"), probably a robot check')

    papers = []
    for row in soup.select("tr.gsc_a_tr"):
        link = row.select_one("a.gsc_a_at")
        if not link:
            continue
        lines = row.select("div.gs_gray")
        for year_suffix in row.select("div.gs_gray .gs_oph"):
            year_suffix.decompose()  # the venue line repeats the year at its end
        citations = row.select_one("a.gsc_a_ac")
        year = row.select_one(".gsc_a_y")
        papers.append({
            "title": clean(link.get_text()),
            "authors": clean(lines[0].get_text()) if lines else "",
            "venue": clean(lines[1].get_text()) if len(lines) > 1 else "",
            "year": to_int(year.get_text()) if year else None,
            "citations": to_int(citations.get_text()) or 0 if citations else 0,
            "paper_id": re.search(r"citation_for_view=([^&]+)", link["href"]).group(1),
        })
    return papers


def fetch_from_scholar(scholar_id):
    # Scholar's robots.txt allows profile pages but not further pages of a profile
    # (cstart=), so this asks for one page of 100, the largest Scholar gives.
    params = {"user": scholar_id, "hl": "en", "oe": "utf8", "sortby": "pubdate", "pagesize": 100}
    try:
        response = requests.get(f"{SCHOLAR}/citations", params=params,
                                headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
    except requests.RequestException as error:
        raise FetchError(f"could not reach Google Scholar ({type(error).__name__})") from None
    if response.status_code == 404:
        raise FetchError(f"Google Scholar has no public profile with the ID {scholar_id}")
    if response.status_code != 200:
        raise FetchError(f"Google Scholar refused the request (HTTP {response.status_code})")
    response.encoding = "utf-8"
    papers = parse_profile(response.text)
    if len(papers) == 100:
        annotate("warning", "Only the 100 most recent papers are listed, the most Scholar gives in one page.")
    return papers


def fetch_from_serpapi(scholar_id, key):
    papers, start = [], 0
    while True:
        params = {"engine": "google_scholar_author", "author_id": scholar_id, "hl": "en",
                  "sort": "pubdate", "num": 100, "start": start, "api_key": key}
        try:
            response = requests.get("https://serpapi.com/search.json", params=params, timeout=90)
            data = response.json()
        except (requests.RequestException, ValueError) as error:
            # Only the type: the full message would contain the address, and so the key.
            raise FetchError(f"could not read SerpApi's answer ({type(error).__name__})") from None
        if response.status_code != 200 or data.get("error"):
            raise FetchError(f"SerpApi: {data.get('error', response.status_code)}")
        articles = data.get("articles", [])
        for article in articles:
            year = clean(article.get("year"))
            papers.append({
                "title": clean(article.get("title")),
                "authors": clean(article.get("authors")),
                "venue": re.sub(rf",\s*{re.escape(year)}$", "", clean(article.get("publication"))),
                "year": to_int(year),
                "citations": (article.get("cited_by") or {}).get("value") or 0,
                "paper_id": article["citation_id"],
            })
        if len(articles) < 100:
            return papers
        start += 100


def fetch(scholar_id):
    try:
        return fetch_from_scholar(scholar_id)
    except FetchError as error:
        key = os.getenv("SERPAPI_KEY")
        if not key:
            raise
        print(f"{error}. Trying SerpApi.")
        return fetch_from_serpapi(scholar_id, key)


def is_fresh(saved, scholar_id, days):
    if days is None or saved.get("scholar_id") != scholar_id or not saved.get("fetched"):
        return False
    age = dt.date.today() - dt.date.fromisoformat(saved["fetched"])
    return age.days < days


def check_extras(papers):
    """Warn about entries of _data/papers.yml that match no paper (usually a typo)."""
    extras = (yaml.safe_load(EXTRAS.read_text(encoding="utf-8")) if EXTRAS.exists() else None) or []
    titles = {paper["title"].lower() for paper in papers}
    for extra in extras:
        title = str(extra.get("title", "")).strip()
        if title.lower() not in titles:
            annotate("warning", f'_data/papers.yml: no paper has the title "{title}"')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--if-older-than", type=int, metavar="DAYS",
                        help="do nothing if the saved list is newer than this")
    args = parser.parse_args()

    config = yaml.safe_load((ROOT / "_config.yml").read_text(encoding="utf-8"))
    scholar_id = read_scholar_id(config)
    if not scholar_id:
        annotate("notice", "google_scholar is empty in _config.yml, so no papers were fetched.")
        return 0

    saved = json.loads(OUTPUT.read_text(encoding="utf-8")) if OUTPUT.exists() else {}
    if is_fresh(saved, scholar_id, args.if_older_than):
        print(f"The list from {saved['fetched']} is recent enough.")
        check_extras(saved["papers"])
        return 0

    try:
        papers = fetch(scholar_id)
        if not papers and saved.get("papers") and saved.get("scholar_id") == scholar_id:
            raise FetchError("the profile came back empty although papers were saved before")
    except FetchError as error:
        annotate("warning", f"Papers not updated: {error}. The site keeps the list from "
                            f"{saved.get('fetched') or 'before (empty)'}.")
        return 1

    for paper in papers:
        paper["url"] = (f"{SCHOLAR}/citations?view_op=view_citation&hl=en&user={scholar_id}"
                        f"&citation_for_view={paper.pop('paper_id')}")
    papers.sort(key=lambda paper: paper["year"] or 0, reverse=True)  # undated papers go last

    result = {"scholar_id": scholar_id, "fetched": dt.date.today().isoformat(), "papers": papers}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {len(papers)} papers.")
    check_extras(papers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
