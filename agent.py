"""Groq tool-calling agent using the same functions exposed by the MCP server.

This module does not itself implement an MCP client.
"""
from __future__ import annotations

import json
import os

from dotenv import load_dotenv
from groq import Groq

from research import search_papers, analyze_trends, find_research_gaps

load_dotenv()
FUNCTIONS = {
    "search_papers": search_papers,
    "analyze_trends": analyze_trends,
    "find_research_gaps": find_research_gaps,
}
SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_papers",
            "description": "Search real scientific papers through OpenAlex.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 25},
                },
                "required": ["topic"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_trends",
            "description": "Get yearly publication counts for a scientific topic.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "start_year": {"type": "integer"},
                    "end_year": {"type": "integer"},
                },
                "required": ["topic"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_research_gaps",
            "description": "Explore infrequent concepts; these do not establish true research gaps.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "sample_size": {"type": "integer", "minimum": 10, "maximum": 100},
                },
                "required": ["topic"],
            },
        },
    },
]

SYSTEM_PROMPT = (
    "You are ScienceRadar, an evidence-oriented science assistant. "
    "For factual paper claims, call tools and cite paper URLs/DOIs from results. "
    "Never invent citations or numerical findings. "
    "Research-gap candidates are hypotheses, not established gaps. "
    "Say when metadata is insufficient. Reply in the user's language."
)


def answer(question: str) -> str:
    """Answer a question using up to 4 rounds of read-only tool calls."""
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise ValueError("GROQ_API_KEY is missing; configure it in .env.")
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    client = Groq(api_key=key)
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    for _ in range(4):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=SCHEMAS,
            tool_choice="auto",
            temperature=0,
        )
        choice = response.choices[0].message
        calls = choice.tool_calls or []
        if not calls:
            return choice.content or "The model returned no answer."
        messages.append({
            "role": "assistant",
            "content": choice.content or "",
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {"name": call.function.name, "arguments": call.function.arguments},
                }
                for call in calls
            ],
        })
        for call in calls:
            name = call.function.name
            try:
                if name not in FUNCTIONS:
                    raise ValueError("Unknown tool requested")
                params = json.loads(call.function.arguments)
                if not isinstance(params, dict):
                    raise ValueError("Expected a JSON object")
                result = FUNCTIONS[name](**params)
            except (ValueError, TypeError, KeyError, RuntimeError, Exception) as exc:
                result = {"error": str(exc)}
            messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
    return "The assistant reached its tool-call limit. Please narrow the question."
