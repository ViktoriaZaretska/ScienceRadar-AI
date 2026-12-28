"""Run with python server.py; an MCP client communicates over stdio."""
from mcp.server.fastmcp import FastMCP
from research import search_papers, analyze_trends, find_research_gaps

mcp = FastMCP("ScienceRadar AI")


@mcp.tool()
def paper_search(topic: str, limit: int = 10) -> dict:
    """Search OpenAlex for scientific works by research topic."""
    return search_papers(topic, limit)


@mcp.tool()
def topic_trends(topic: str, start_year: int = 2020, end_year: int = 2026) -> dict:
    """Count research papers by year for a topic, using OpenAlex."""
    return analyze_trends(topic, start_year, end_year)


@mcp.tool()
def candidate_research_gaps(topic: str, sample_size: int = 50) -> dict:
    """Find uncommon concepts in a limited paper sample; not proof of a gap."""
    return find_research_gaps(topic, sample_size)


if __name__ == "__main__":
    mcp.run(transport="stdio")
