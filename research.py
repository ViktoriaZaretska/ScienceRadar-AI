"""Research metadata tools backed by the public OpenAlex API."""
from __future__ import annotations

import os
import re
from collections import Counter
from typing import Any

import requests

API_BASE = "https://api.openalex.org"
TIMEOUT = 20


def _topic(topic: str) -> str:
    clean = " ".join(str(topic).strip().split())
    if not (2 <= len(clean) <= 180):
        raise ValueError("Topic must contain 2–180 characters.")
    return clean


def _get(path: str, params: dict[str, Any]) -> dict[str, Any]:
    api_key = os.getenv("OPENALEX_API_KEY", "").strip()
    email = os.getenv("OPENALEX_EMAIL", "").strip()
    params = dict(params)
    if api_key:
        params["api_key"] = api_key
    if email:
        params["mailto"] = email
    response = requests.get(
        f"{API_BASE}/{path.lstrip('/')}",
        params=params,
        timeout=TIMEOUT,
        headers={"User-Agent": "ScienceRadar-AI/0.1 (research metadata client)"},
    )
    response.raise_for_status()
    return response.json()


def _paper_record(work: dict[str, Any]) -> dict[str, Any]:
    authors = [item.get("author", {}).get("display_name", "") for item in work.get("authorships", [])]
    return {
        "title": work.get("display_name") or "Untitled",
        "year": work.get("publication_year"),
        "doi": work.get("doi"),
        "url": work.get("primary_location", {}).get("landing_page_url")
            if work.get("primary_location") else None,
        "authors": [name for name in authors if name][:8],
        "citations": work.get("cited_by_count", 0),
        "openalex_id": work.get("id"),
    }


def search_papers(topic: str, limit: int = 10) -> dict[str, Any]:
    """Search OpenAlex works and return compact, citable metadata."""
    topic = _topic(topic)
    limit = max(1, min(int(limit), 25))
    data = _get("works", {
        "search": topic,
        "per-page": limit,
        "sort": "relevance_score:desc",
        "select": "id,display_name,publication_year,doi,authorships,cited_by_count,primary_location",
    })
    return {
        "topic": topic,
        "total_matches": data.get("meta", {}).get("count", 0),
        "papers": [_paper_record(w) for w in data.get("results", [])],
        "source": "OpenAlex",
    }


def analyze_trends(topic: str, start_year: int = 2020, end_year: int = 2026) -> dict[str, Any]:
    """Count OpenAlex search matches by publication year using API group_by."""
    topic = _topic(topic)
    start_year, end_year = int(start_year), int(end_year)
    if start_year < 1900 or end_year > 2100 or start_year > end_year or end_year - start_year > 30:
        raise ValueError("Year range must be ascending, between 1900 and 2100, and at most 30 years.")
    data = _get("works", {
        "search": topic,
        "filter": f"from_publication_date:{start_year}-01-01,to_publication_date:{end_year}-12-31",
        "group_by": "publication_year",
        "per-page": 1,
    })
    counts = {}
    for row in data.get("group_by", []):
        try:
            year = int(row.get("key"))
        except (TypeError, ValueError):
            continue
        if start_year <= year <= end_year:
            counts[year] = row.get("count", 0)
    yearly = [{"year": year, "publications": counts.get(year, 0)} for year in range(start_year, end_year + 1)]
    return {"topic": topic, "yearly": yearly, "source": "OpenAlex", "method": "search with publication_year grouping"}


def find_research_gaps(topic: str, sample_size: int = 50) -> dict[str, Any]:
    """Heuristic: find less frequent concepts within a finite sample of recent papers.

    These are *candidate areas to investigate*, not validated gaps.
    """
    topic = _topic(topic)
    sample_size = max(10, min(int(sample_size), 100))
    data = _get("works", {
        "search": topic,
        "per-page": sample_size,
        "sort": "publication_date:desc",
        "select": "id,display_name,concepts,publication_year",
    })
    works = data.get("results", [])
    counts: Counter[str] = Counter()
    for work in works:
        names = {c.get("display_name") for c in work.get("concepts", []) if c.get("display_name") and (c.get("score") or 0) >= 0.35}
        counts.update(names)
    ranked = sorted(counts.items(), key=lambda item: (item[1], item[0].casefold()))
    return {
        "topic": topic,
        "sample_size": len(works),
        "candidate_topics": [{"concept": name, "paper_count_in_sample": count} for name, count in ranked[:12]],
        "method": "low-frequency OpenAlex concepts in a recent limited sample",
        "warning": "This heuristic does not prove a research gap; review primary sources.",
        "source": "OpenAlex",
    }
