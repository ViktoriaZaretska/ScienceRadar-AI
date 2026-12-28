"""Offline unit tests; no Groq key or internet needed."""
import pytest
import research


def test_search_bounds_and_metadata(monkeypatch):
    def fake_get(path, params):
        assert path == "works"
        assert params["per-page"] == 25
        return {"meta": {"count": 1}, "results": [{"id": "https://openalex.org/W123", "display_name": "Example", "publication_year": 2024, "doi": None, "authorships": []}]}
    monkeypatch.setattr(research, "_get", fake_get)
    result = research.search_papers("machine learning", limit=200)
    assert result["total_matches"] == 1
    assert result["papers"][0]["title"] == "Example"


def test_trends_fill_missing_years(monkeypatch):
    monkeypatch.setattr(research, "_get", lambda path, params: {"group_by": [{"key": "2022", "count": 3}, {"key": "2024", "count": 8}]})
    data = research.analyze_trends("test topic", 2022, 2024)
    assert [r["publications"] for r in data["yearly"]] == [3, 0, 8]


def test_candidate_topics_are_qualified(monkeypatch):
    monkeypatch.setattr(research, "_get", lambda path, params: {"results": [
        {"concepts": [{"display_name": "AI", "score": 0.9}, {"display_name": "Education", "score": 0.7}]},
        {"concepts": [{"display_name": "AI", "score": 0.9}]},
    ]})
    result = research.find_research_gaps("education science", 10)
    assert result["candidate_topics"][0]["concept"] == "Education"
    assert "does not prove" in result["warning"]


def test_invalid_topic():
    with pytest.raises(ValueError):
        research.search_papers(" ")
