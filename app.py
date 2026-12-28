"""ScienceRadar AI — interactive research workspace."""
from __future__ import annotations

import os
from datetime import date
from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from agent import answer
from research import search_papers, analyze_trends, find_research_gaps

load_dotenv()
st.set_page_config(page_title="ScienceRadar AI", page_icon="🛰️", layout="wide")

st.markdown("""
<style>
.stApp {background: radial-gradient(ellipse at 85% 0%, #153249 0%, #0b1220 48%);}
[data-testid="stSidebar"] {border-right:1px solid #26384b;}
.block-container {max-width:1440px;padding-top:2.8rem;padding-bottom:3rem;}
h1,h2,h3 {letter-spacing:-.035em;}
[data-testid="stMetric"] {background:#142237;border:1px solid #294158;border-radius:16px;padding:16px;}
[data-testid="stMetricValue"] {color:#5eead4;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:16px;}
.stButton button,.stDownloadButton button {border-radius:10px;font-weight:600;}
.hero {position:relative;overflow:hidden;display:flex;align-items:center;justify-content:space-between;
gap:24px;padding:30px 34px;border:1px solid #285267;border-radius:22px;
background:linear-gradient(115deg,#13283e,#123c43 75%,#102b3a);margin-bottom:22px;}
.hero h1 {font-size:clamp(2rem,4vw,3.3rem);line-height:1.08;margin:12px 0;color:#f1f8ff;}
.hero p {color:#b6cedc;max-width:580px;margin:0;font-size:1rem;}
.eyebrow {color:#5eead4;font-size:.72rem;font-weight:700;letter-spacing:.2em;}
.radar {width:152px;height:152px;flex:none;position:relative;border:1px solid #5eead477;border-radius:50%;
background:repeating-radial-gradient(circle,transparent 0 23px,#5eead433 24px 25px),
linear-gradient(90deg,transparent 49.6%,#5eead444 50%,transparent 50.4%),
linear-gradient(0deg,transparent 49.6%,#5eead444 50%,transparent 50.4%);}
.radar:before {content:"";position:absolute;inset:0;border-radius:50%;
background:conic-gradient(from 0deg,transparent 0deg 285deg,#2dd4bf55 355deg,#5eead4 360deg);
animation:sweep 7s linear infinite;}
.radar:after {content:"";position:absolute;width:7px;height:7px;top:33%;left:68%;border-radius:50%;
background:#a7f3d0;box-shadow:0 0 12px #5eead4,-55px 44px 0 #2dd4bf,10px 62px 0 #5eead4;}
@keyframes sweep {to {transform:rotate(360deg);}}
@media(prefers-reduced-motion:reduce){.radar:before{animation:none;}}
@media(max-width:650px){.hero{padding:20px}.radar{display:none}}
</style>
""", unsafe_allow_html=True)

YEAR = date.today().year
DEFAULT = "Artificial intelligence in education"
for key, value in {
    "topic": DEFAULT, "papers": None, "trends": None, "gaps": None,
    "library": {}, "history": [], "activity": [], "prompt": "",
}.items():
    if key not in st.session_state:
        st.session_state[key] = value
s = st.session_state


def set_topic(value):
    s.topic = value


def record(action, topic):
    s.activity = [{"action": action, "topic": topic}] + s.activity[:19]


def safe_error(exc):
    # Avoid exposing API keys embedded in HTTP exception URLs.
    if isinstance(exc, ValueError):
        st.error("Check your topic, year range and API configuration.")
    else:
        st.error("Request failed. Check API credentials, network, model availability and rate limits.")
    st.caption("Error type: " + type(exc).__name__)


def run_tool(key, fn, *args):
    try:
        with st.spinner("Scanning scientific data…"):
            result = fn(*args)
        s[key] = result
        record(key.title(), args[0])
        return True
    except Exception as exc:
        safe_error(exc)
        return False


def paper_id(p):
    return p.get("openalex_id") or p.get("doi") or p["title"]


def toggle_paper(p):
    key = paper_id(p)
    if key in s.library:
        del s.library[key]
    else:
        s.library[key] = p


def csv_download(rows, filename, key):
    st.download_button("↓ Export CSV", pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),
                       file_name=filename, mime="text/csv", key=key)


def chart_style(fig):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font_color="#dbeafe",
                      margin=dict(l=12,r=12,t=20,b=12), height=350)
    fig.update_xaxes(gridcolor="#26384b")
    fig.update_yaxes(gridcolor="#26384b")
    return fig


def paper_card(p, prefix, index):
    with st.container(border=True):
        main, actions = st.columns([5, 1])
        with main:
            st.markdown("**" + str(p["title"]).replace("\n", " ") + "**")
            st.caption(" · ".join([str(p.get("year") or "Unknown year"),
                str(p.get("citations") or 0) + " citations",
                ", ".join(p.get("authors") or []) or "Authors unavailable"]))
            url = p.get("doi") or p.get("url") or p.get("openalex_id")
            if url and url.startswith(("https://", "http://")):
                st.link_button("Read source ↗", url)
        with actions:
            saved = paper_id(p) in s.library
            st.button("★ Saved" if saved else "☆ Save", key=f"{prefix}_{index}",
                      on_click=toggle_paper, args=(p,))


with st.sidebar:
    st.markdown("### 🛰️ ScienceRadar")
    st.caption("RESEARCH INTELLIGENCE / 01")
    page = st.radio("Workspace", ["Overview", "Discover papers", "Trend explorer",
                                   "Candidate topics", "Groq copilot", "Saved library"])
    st.divider()
    st.markdown("**Research focus**")
    st.text_input("Shared topic", key="topic", label_visibility="collapsed")
    for label, topic in [("AI in education", DEFAULT),
                         ("Human–AI collaboration", "Human AI collaboration"),
                         ("AI & cybersecurity", "Artificial intelligence cybersecurity")]:
        st.button(label, key="preset_" + label, on_click=set_topic, args=(topic,), use_container_width=True)
    st.divider()
    st.caption("CONNECTION SETTINGS")
    st.write("🟢 Groq key configured" if os.getenv("GROQ_API_KEY") else "⚪ Groq key not configured")
    st.write("🟢 OpenAlex key configured" if os.getenv("OPENALEX_API_KEY") else "⚪ OpenAlex key not configured")
    st.caption("Key presence is not a connectivity test.")
    st.caption("Saved papers and results stay in this browser session.")

st.markdown("""
<div class="hero"><div><div class="eyebrow">SCIENCE RADAR / DISCOVERY WORKSPACE</div>
<h1>Find the signal.<br>Explore the science.</h1>
<p>Discover research, visualize emerging topics and investigate evidence with your AI copilot.</p>
</div><div class="radar" aria-hidden="true"></div></div>
""", unsafe_allow_html=True)
st.caption("ACTIVE TOPIC  /  " + s.topic)

if page == "Overview":
    st.subheader("Research command center")
    a,b,c,d = st.columns(4)
    a.metric("Last search matches", f"{s.papers['total_matches']:,}" if s.papers else "—")
    b.metric("Saved papers", len(s.library))
    c.metric("Candidate concepts", len(s.gaps["candidate_topics"]) if s.gaps else "—")
    d.metric("AI responses", sum(m["role"] == "assistant" for m in s.history))
    st.caption("Metrics reflect the last successful requests, which may concern different topics.")
    limit = st.slider("Papers per scan", 5, 25, 10)
    if st.button("Run research scan", type="primary"):
        run_tool("papers", search_papers, s.topic, limit)
        run_tool("trends", analyze_trends, s.topic, YEAR-5, YEAR)
        run_tool("gaps", find_research_gaps, s.topic, 50)
    left,right = st.columns([3,2])
    with left:
        with st.container(border=True):
            st.markdown("#### Publication pulse")
            if s.trends:
                st.caption(s.trends["topic"])
                df = pd.DataFrame(s.trends["yearly"])
                fig = px.area(df,x="year",y="publications",markers=True,color_discrete_sequence=["#2dd4bf"])
                st.plotly_chart(chart_style(fig),use_container_width=True)
            else:
                st.info("Run a scan to see real publication counts. No demo numbers are displayed.")
    with right:
        with st.container(border=True):
            st.markdown("#### Discovery feed")
            if s.papers and s.papers["papers"]:
                st.caption(s.papers["topic"])
                for p in s.papers["papers"][:4]:
                    st.write(p["title"])
                    st.caption(str(p.get("year") or "—") + " · " + str(p.get("citations") or 0) + " citations")
            else:
                st.write("Your latest discoveries will appear here.")
    with st.expander("Recent research activity", expanded=True):
        if s.activity:
            st.dataframe(pd.DataFrame(s.activity),hide_index=True,use_container_width=True)
        else:
            st.caption("No activity yet. Choose a topic and run a scan.")

elif page == "Discover papers":
    st.subheader("Discover scientific literature")
    left,right = st.columns([3,1])
    with left:
        st.write("Search OpenAlex and build your reading list.")
    with right:
        limit = st.slider("Maximum results", 1, 25, 10)
    if st.button("Search papers", type="primary"):
        run_tool("papers", search_papers, s.topic, limit)
    if s.papers:
        st.caption("Results for: " + s.papers["topic"])
        rows = s.papers["papers"]
        st.metric("OpenAlex matches", f"{s.papers['total_matches']:,}")
        sort = st.selectbox("Sort retrieved papers", ["Relevance", "Newest", "Most cited"])
        only_doi = st.checkbox("Only papers with DOI")
        rows = [p for p in rows if not only_doi or p.get("doi")]
        if sort == "Newest":
            rows.sort(key=lambda p: p.get("year") or 0, reverse=True)
        elif sort == "Most cited":
            rows.sort(key=lambda p: p.get("citations") or 0, reverse=True)
        st.caption(f"{len(rows)} displayed papers · filters apply to retrieved results")
        if rows:
            csv_download(rows,"science-radar-papers.csv","papers_csv")
            for i,p in enumerate(rows):
                paper_card(p,"paper",i)
        else:
            st.info("No matching papers in this result set.")

elif page == "Trend explorer":
    st.subheader("Explore publication trends")
    years = st.slider("Publication years", 1990, YEAR, (YEAR-5,YEAR))
    comparison = st.text_input("Optional comparison topic", placeholder="e.g. Human AI collaboration")
    if st.button("Analyze trends", type="primary"):
        if run_tool("trends", analyze_trends, s.topic, *years):
            s.pop("comparison_result",None)
            if comparison.strip():
                run_tool("comparison_result", analyze_trends, comparison, *years)
    if s.trends:
        st.caption("Results for: " + s.trends["topic"])
        df = pd.DataFrame(s.trends["yearly"])
        a,b,c = st.columns(3)
        a.metric("Publications in range", f"{df.publications.sum():,}")
        b.metric("Peak year", str(df.loc[df.publications.idxmax(),"year"]) if df.publications.max() else "—")
        c.metric("Latest year count", f"{df.publications.iloc[-1]:,}")
        df["topic"] = s.trends["topic"]
        if s.get("comparison_result"):
            other = pd.DataFrame(s.comparison_result["yearly"])
            other["topic"] = s.comparison_result["topic"]
            df = pd.concat([df,other],ignore_index=True)
        mode = st.radio("Chart", ["Line", "Bar"], horizontal=True)
        colors = ["#2dd4bf","#a78bfa"]
        fig = (px.line(df,x="year",y="publications",color="topic",markers=True,color_discrete_sequence=colors)
               if mode == "Line" else px.bar(df,x="year",y="publications",color="topic",barmode="group",color_discrete_sequence=colors))
        st.plotly_chart(chart_style(fig),use_container_width=True)
        st.caption("Current-year counts may be incomplete. Search matches are not a comprehensive literature census.")
        csv_download(df.to_dict("records"),"science-radar-trends.csv","trend_csv")

elif page == "Candidate topics":
    st.subheader("Explore underrepresented concepts")
    st.info("Low frequency in a sample is a hypothesis generator, not proof of a research gap.")
    sample = st.slider("Recent paper sample",10,100,50)
    if st.button("Explore concepts",type="primary"):
        run_tool("gaps",find_research_gaps,s.topic,sample)
    if s.gaps:
        st.caption(s.gaps["topic"] + " · " + s.gaps["method"])
        st.metric("Sampled works",s.gaps["sample_size"])
        rows = s.gaps["candidate_topics"]
        if rows:
            df = pd.DataFrame(rows)
            fig = px.bar(df,x="paper_count_in_sample",y="concept",orientation="h",
                         color="paper_count_in_sample",color_continuous_scale=["#a78bfa","#2dd4bf"])
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(chart_style(fig),use_container_width=True)
            csv_download(rows,"science-radar-concepts.csv","gaps_csv")
        else:
            st.info("No qualifying concepts returned by OpenAlex.")

elif page == "Groq copilot":
    st.subheader("Research copilot")
    st.caption("Ask in Ukrainian or English. Each question is processed independently; the session displays previous answers.")
    if not os.getenv("GROQ_API_KEY"):
        st.warning("Add GROQ_API_KEY to your local .env file and restart.")
    a,b,c = st.columns(3)
    for col,label,prompt in [
        (a,"Find evidence","Find five papers with DOI about "),
        (b,"Analyze trends","Analyze publication trends since 2020 for "),
        (c,"Explore gaps","Suggest candidate research questions about ")]:
        with col:
            st.button(label,on_click=lambda p=prompt: s.update(prompt=p+s.topic),use_container_width=True)
    for m in s.history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    with st.form("copilot_form"):
        question = st.text_area("Your question",key="prompt")
        submitted = st.form_submit_button("Ask Groq",type="primary")
    if submitted and question.strip():
        try:
            with st.spinner("Groq is analyzing your question…"):
                result = answer(question)
            s.history.extend([{"role":"user","content":question},{"role":"assistant","content":result}])
            record("Groq question",s.topic)
            st.rerun()
        except Exception as exc:
            safe_error(exc)
    if st.button("Clear conversation"):
        s.history = []
        st.rerun()
    if s.history:
        st.download_button("↓ Export conversation", "\n\n".join(m["role"]+": "+m["content"] for m in s.history),
                           file_name="science-radar-chat.txt")

else:
    st.subheader("Your reading library")
    st.caption("Saved in the current session. Export before closing the app.")
    rows = list(s.library.values())
    st.metric("Saved publications",len(rows))
    if rows:
        csv_download(rows,"science-radar-library.csv","library_csv")
        for i,p in enumerate(rows):
            paper_card(p,"library",i)
    else:
        st.info("Save papers from Discover papers to build your library.")

st.divider()
st.caption("ScienceRadar AI · OpenAlex metadata · Groq tool calling · Verify sources independently.")
