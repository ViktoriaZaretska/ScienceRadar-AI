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
    ai = {"display_name": "AI", "score": 0.9}
    edu = {"display_name": "Education", "score": 0.7}
    noise = {"display_name": "Noise", "score": 0.9}
    weak = {"display_name": "Weak", "score": 0.2}
    def fake_get(path, params):
        assert params["sort"] == "relevance_score:desc"
        return {"results": [
            {"topics": [ai, edu, edu, noise, weak]},
            {"topics": [ai, edu, weak]},
            {"topics": [ai]},
            {"topics": []},
        ]}
    monkeypatch.setattr(research, "_get", fake_get)
    result = research.find_research_gaps("education science", 10)
    assert result["requested_sample_size"] == 10
    assert result["sample_size"] == 4
    assert result["annotated_works"] == 3
    assert result["excluded_singletons"] == 1
    assert [r["concept"] for r in result["candidate_topics"]] == ["Education", "AI"]
    assert result["candidate_topics"][0]["paper_count_in_sample"] == 2
    assert result["candidate_topics"][0]["share_percent"] == 50.0
    assert "does not prove" in result["warning"]


def test_no_recurring_topics(monkeypatch):
    monkeypatch.setattr(research, "_get", lambda path, params: {"results": [
        {"topics": [{"display_name": "Only once", "score": 0.9}]}
    ]})
    assert research.find_research_gaps("test topic", 10)["candidate_topics"] == []


def test_invalid_topic():
    with pytest.raises(ValueError):
        research.search_papers(" ")
