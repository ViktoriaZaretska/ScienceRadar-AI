# ScienceRadar AI

An MCP-powered scientific literature assistant using **Groq** for tool-calling and **OpenAlex** for research metadata. Built with Python, FastMCP, and Streamlit.

## Features (MVP)
- Search real scientific papers with links, publication years, and DOIs when available.
- Explore publication counts by year for a research topic.
- Highlight *candidate* underexplored areas from keyword frequency (not verified research gaps).
- Ask questions in Ukrainian or English using a Groq model that supports tool calling.
- Run the same tools as a standalone MCP server (stdio).

## Setup (Python 3.11+)

```powershell
git clone https://github.com/ViktoriaZaretska/ScienceRadar-AI.git
cd ScienceRadar-AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and add your **GROQ_API_KEY**. Never commit the key. Get a key from https://console.groq.com/keys .

Specify a **GROQ_MODEL** that currently supports tool use in your Groq account; model availability changes. Default provided in `.env.example` may need updating; see https://console.groq.com/docs/models and https://console.groq.com/docs/tool-use .

## Run
```powershell
streamlit run app.py
```

The app provides direct metadata search and topic trends even without a Groq key. The **AI assistant** tab needs a valid key and a model with tool-calling support.

To run the standalone MCP server:
```powershell
python server.py
```
It communicates over **stdio**, so it is meant to be launched by an MCP client rather than used interactively.

## Architecture
```text
Streamlit UI (app.py)
  |-- Research tools (OpenAlex HTTPS)
  \-- Groq agent (agent.py) -- function calling --> Research tools
MCP clients -- stdio --> FastMCP server (server.py) --> same Research tools
```
Groq function calling and the MCP server share the same Python implementations. The Streamlit agent uses Groq-native function calling rather than connecting to the MCP server itself. A future milestone is a true MCP-client adapter for the agent.

## Research accuracy
The OpenAlex results are bibliographic metadata, not evaluations of paper quality. Annual counts from filtered API requests are informative rather than exhaustive. Keyword frequencies are only a heuristic; a low count does **not** establish a scientific research gap. Verify findings by reading primary literature.

## Testing
```powershell
pytest -q
```

## Repository map
- `research.py` — safe, bounded OpenAlex metadata queries and analysis
- `server.py` — MCP tools backed by research.py
- `agent.py` — Groq chat/tool-calling loop
- `app.py` — Streamlit user interface
- `tests/` — deterministic offline tests

## API notes
OpenAlex is a third-party service. For dependable access and higher request limits, set `OPENALEX_API_KEY` when required by your plan; check https://docs.openalex.org/ . Provide a contact email via `OPENALEX_EMAIL` when applicable. Respect API rate limits.

## Roadmap
1. Wire the Groq agent through an MCP client, with end-to-end tests.
2. Crossref DOI verification.
3. Downloadable CSV and provenance-rich reports.
4. Scientifically validated research-gap scoring and benchmarks.
5. GitHub Actions CI and deployment documentation.

## Security
Environment variables are read from `.env` (excluded by `.gitignore`). Do not paste tokens in issues, commits, or screenshots. The agent can only call the explicitly declared read-only tools, never arbitrary Python code.
