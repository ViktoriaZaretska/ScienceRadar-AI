"""Streamlit UI for ScienceRadar AI."""
from __future__ import annotations

import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from agent import answer
from research import search_papers, analyze_trends, find_research_gaps

load_dotenv()
st.set_page_config(page_title="ScienceRadar AI", page_icon="🔬", layout="wide")
st.title("🔬 ScienceRadar AI")
st.caption("Scientific discovery assistant · Groq + MCP tools + OpenAlex metadata")
tab_search, tab_trends, tab_gaps, tab_agent = st.tabs(
    ["🔎 Papers", "📈 Trends", "💡 Candidate topics", "🤖 Groq assistant"]
)

with tab_search:
    topic = st.text_input("Research topic", "Artificial intelligence in education", key="paper_topic")
    limit = st.slider("Maximum papers", 1, 25, 10)
    if st.button("Search papers"):
        try:
            with st.spinner("Searching OpenAlex..."):
                data = search_papers(topic, limit)
            st.metric("OpenAlex matches", f"{data['total_matches']:,}")
            if data["papers"]:
                st.dataframe(pd.DataFrame(data["papers"]), use_container_width=True)
            else:
                st.info("No papers returned.")
        except Exception as exc:
            st.error(f"OpenAlex request failed: {exc}")

with tab_trends:
    topic2 = st.text_input("Topic for trend analysis", "Artificial intelligence in education")
    left, right = st.columns(2)
    with left:
        start = st.number_input("From year", 1900, 2100, 2020)
    with right:
        end = st.number_input("To year", 1900, 2100, 2026)
    if st.button("Analyze trends"):
        try:
            with st.spinner("Fetching annual counts..."):
                result = analyze_trends(topic2, start, end)
            frame = pd.DataFrame(result["yearly"]).set_index("year")
            st.line_chart(frame)
            st.dataframe(frame, use_container_width=True)
        except Exception as exc:
            st.error(f"Trend analysis failed: {exc}")

with tab_gaps:
    topic3 = st.text_input("Topic for keyword exploration", "Artificial intelligence in education")
    sample = st.slider("Recent paper sample size", 10, 100, 50)
    if st.button("Explore candidate topics"):
        try:
            with st.spinner("Analyzing sample concepts..."):
                data = find_research_gaps(topic3, sample)
            st.warning(data["warning"])
            st.caption(f"Sampled {data['sample_size']} works · {data['method']}")
            st.dataframe(pd.DataFrame(data["candidate_topics"]), use_container_width=True)
        except Exception as exc:
            st.error(f"Concept analysis failed: {exc}")

with tab_agent:
    if not os.getenv("GROQ_API_KEY"):
        st.info("Add GROQ_API_KEY to your local .env to use the AI assistant.")
    q = st.text_area("Ask in Ukrainian or English", "Find recent papers about AI in education and cite sources.")
    if st.button("Ask Groq"):
        try:
            with st.spinner("Consulting the Groq model and research tools..."):
                st.markdown(answer(q))
        except Exception as exc:
            st.error(f"Assistant request failed: {exc}")

st.caption("Metadata is not a literature review. Always verify publications and investigate candidate gaps independently.")
