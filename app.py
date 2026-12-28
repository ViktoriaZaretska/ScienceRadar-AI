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

UK = {
    "Supporting publications": "Публікації для перевірки",
    "Equal counts are possible; the chart reports actual frequencies. Topic assignment scores are not query relevance scores.": "Однакові частоти можливі: графік показує фактичні значення. Оцінка відповідності теми статті не є оцінкою релевантності пошуковому запиту.",
    "No recurring topics meet the threshold. Try a broader English query or a larger sample.": "Немає повторюваних тем, що відповідають порогу. Спробуй ширший англомовний запит або більшу вибірку.",
    "mean_assignment_score": "Середня оцінка відповідності теми статті",
    "share_percent": "Частка, %",
    "Settings changed. Run analysis again to refresh results.": "Параметри змінено. Запусти аналіз повторно, щоб оновити результати.",
    "Excluded singletons": "Відкинуто одиничних тем",
    "Works with qualifying topics": "Статей із відповідними темами",
    "Requested sample": "Запитана вибірка",
    "Recurring OpenAlex topics in a relevance-ranked sample; assignment score >= 0.5; at least two works": "Повторювані теми OpenAlex у вибірці за релевантністю; оцінка відповідності теми статті ≥ 0,5; щонайменше дві статті",
    "Workspace": "Робочий простір",
    "Overview": "Огляд",
    "Discover papers": "Пошук публікацій",
    "Trend explorer": "Аналіз трендів",
    "Candidate topics": "Потенційні напрями",
    "Groq copilot": "AI-асистент Groq",
    "Saved library": "Моя бібліотека",
    "RESEARCH INTELLIGENCE / 01": "НАУКОВА АНАЛІТИКА / 01",
    "**Research focus**": "**Тема дослідження**",
    "Shared topic": "Спільна тема",
    "AI in education": "ШІ в освіті",
    "Human–AI collaboration": "Взаємодія людини та ШІ",
    "AI & cybersecurity": "ШІ та кібербезпека",
    "CONNECTION SETTINGS": "НАЛАШТУВАННЯ ПІДКЛЮЧЕННЯ",
    "🟢 Groq key configured": "🟢 Ключ Groq налаштовано",
    "⚪ Groq key not configured": "⚪ Ключ Groq не налаштовано",
    "🟢 OpenAlex key configured": "🟢 Ключ OpenAlex налаштовано",
    "⚪ OpenAlex key not configured": "⚪ Ключ OpenAlex не налаштовано",
    "Key presence is not a connectivity test.": "Наявність ключа не підтверджує з'єднання.",
    "Saved papers and results stay in this browser session.": "Публікації та результати зберігаються протягом поточного сеансу.",
    "ACTIVE TOPIC  /  ": "АКТИВНА ТЕМА  /  ",
    "Research command center": "Центр наукової аналітики",
    "Last search matches": "Знайдено публікацій",
    "Saved papers": "Збережені статті",
    "Candidate concepts": "Перспективні концепції",
    "AI responses": "Відповіді ШІ",
    "Metrics reflect the last successful requests, which may concern different topics.": "Показники відображають останні успішні запити, які можуть стосуватися різних тем.",
    "Papers per scan": "Публікацій за один пошук",
    "Run research scan": "Запустити наукове сканування",
    "#### Publication pulse": "#### Динаміка публікацій",
    "Run a scan to see real publication counts. No demo numbers are displayed.": "Запусти сканування, щоб побачити реальні дані про публікації.",
    "#### Discovery feed": "#### Стрічка відкриттів",
    "Your latest discoveries will appear here.": "Тут з'являться твої останні знахідки.",
    "Recent research activity": "Остання дослідницька активність",
    "No activity yet. Choose a topic and run a scan.": "Активності ще немає. Обери тему та запусти сканування.",
    "Discover scientific literature": "Пошук наукової літератури",
    "Search OpenAlex and build your reading list.": "Шукай в OpenAlex та формуй список літератури.",
    "Maximum results": "Максимум результатів",
    "Search papers": "Знайти публікації",
    "Results for: ": "Результати для: ",
    "OpenAlex matches": "Результати OpenAlex",
    "Sort retrieved papers": "Сортування публікацій",
    "Relevance": "Релевантність",
    "Newest": "Найновіші",
    "Most cited": "Найцитованіші",
    "Only papers with DOI": "Лише публікації з DOI",
    "No matching papers in this result set.": "У цій вибірці немає відповідних публікацій.",
    "Explore publication trends": "Дослідження динаміки публікацій",
    "Publication years": "Роки публікацій",
    "Optional comparison topic": "Додаткова тема для порівняння",
    "e.g. Human AI collaboration": "Наприклад, Human AI collaboration",
    "Analyze trends": "Аналізувати тренди",
    "Publications in range": "Публікацій за період",
    "Peak year": "Піковий рік",
    "Latest year count": "Публікацій за останній рік",
    "Chart": "Тип графіка",
    "Line": "Лінійний",
    "Bar": "Стовпчиковий",
    "Current-year counts may be incomplete. Search matches are not a comprehensive literature census.": "Дані поточного року можуть бути неповними. Результати пошуку не охоплюють усю літературу.",
    "Explore underrepresented concepts": "Аналіз повторюваних наукових тем",
    "Low frequency in a sample is a hypothesis generator, not proof of a research gap.": "Низька частота у вибірці допомагає формувати гіпотези, але не доводить наявність наукової прогалини.",
    "Recent paper sample": "Розмір вибірки за релевантністю",
    "Explore concepts": "Дослідити концепції",
    "Sampled works": "Публікацій у вибірці",
    "No qualifying concepts returned by OpenAlex.": "OpenAlex не повернув відповідних концепцій.",
    "low-frequency OpenAlex concepts in a recent limited sample": "Малопоширені концепції OpenAlex в обмеженій вибірці нових публікацій",
    "Research copilot": "Науковий AI-асистент",
    "Ask in Ukrainian or English. Each question is processed independently; the session displays previous answers.": "Запитуй українською або англійською. Кожне питання обробляється окремо; попередні відповіді відображаються в історії.",
    "Add GROQ_API_KEY to your local .env file and restart.": "Додай GROQ_API_KEY до локального файлу .env і перезапусти застосунок.",
    "Find evidence": "Знайти джерела",
    "Find five papers with DOI about ": "Знайди п'ять публікацій з DOI на тему: ",
    "Analyze publication trends since 2020 for ": "Проаналізуй динаміку публікацій з 2020 року на тему: ",
    "Explore gaps": "Дослідити прогалини",
    "Suggest candidate research questions about ": "Запропонуй потенційні дослідницькі питання на тему: ",
    "Your question": "Твоє питання",
    "Ask Groq": "Запитати Groq",
    "Groq is analyzing your question…": "Groq аналізує твоє питання…",
    "Clear conversation": "Очистити розмову",
    "↓ Export conversation": "↓ Експорт розмови",
    "Your reading library": "Твоя бібліотека літератури",
    "Saved in the current session. Export before closing the app.": "Зберігається протягом поточного сеансу. Експортуй перед закриттям.",
    "Saved publications": "Збережені публікації",
    "Save papers from Discover papers to build your library.": "Зберігай статті з розділу пошуку, щоб наповнити бібліотеку.",
    "ScienceRadar AI · OpenAlex metadata · Groq tool calling · Verify sources independently.": "ScienceRadar AI · Метадані OpenAlex · Інструменти Groq · Перевіряй джерела самостійно.",
    "Check your topic, year range and API configuration.": "Перевір тему, діапазон років і налаштування API.",
    "Request failed. Check API credentials, network, model availability and rate limits.": "Помилка запиту. Перевір ключі API, мережу, доступність моделі та ліміти.",
    "Error type: ": "Тип помилки: ",
    "Scanning scientific data…": "Сканування наукових даних…",
    "↓ Export CSV": "↓ Експорт CSV",
    "Unknown year": "Рік невідомий",
    " citations": " цитувань",
    "Authors unavailable": "Автори невідомі",
    "Read source ↗": "Відкрити джерело ↗",
    "★ Saved": "★ Збережено",
    "☆ Save": "☆ Зберегти",
    "SCIENCE RADAR / DISCOVERY WORKSPACE": "SCIENCE RADAR / ПРОСТІР ВІДКРИТТІВ",
    "Find the signal.": "Знайди сигнал.",
    "Explore the science.": "Досліджуй науку.",
    "Discover research, visualize emerging topics and investigate evidence with your AI copilot.": "Знаходь дослідження, візуалізуй нові напрями та аналізуй джерела разом із ШІ.",
    "year": "Рік",
    "publications": "Публікації",
    "topic": "Тема",
    "concept": "Концепція",
    "paper_count_in_sample": "Публікацій у вибірці",
    "action": "Дія",
    "Papers": "Пошук публікацій",
    "Trends": "Аналіз трендів",
    "Gaps": "Перспективні теми",
    "Comparison_Result": "Порівняння тем",
    "Groq question": "Запит до Groq"
}

def tr(value):
    return UK.get(value, value) if s.get("language", "EN") == "UA" else value


def labels():
    return {key: tr(key) for key in ("year", "publications", "topic", "concept", "paper_count_in_sample")}



def set_topic(value):
    s.topic = value


def record(action, topic):
    s.activity = [{"action": action, "topic": topic}] + s.activity[:19]


def safe_error(exc):
    # Avoid exposing API keys embedded in HTTP exception URLs.
    if isinstance(exc, ValueError):
        st.error(tr("Check your topic, year range and API configuration."))
    else:
        st.error(tr("Request failed. Check API credentials, network, model availability and rate limits."))
    st.caption(tr("Error type: ") + type(exc).__name__)


def run_tool(key, fn, *args):
    try:
        with st.spinner(tr("Scanning scientific data…")):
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
    st.download_button(tr("↓ Export CSV"), pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),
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
            st.caption(" · ".join([str(p.get("year") or tr("Unknown year")),
                str(p.get("citations") or 0) + tr(" citations"),
                ", ".join(p.get("authors") or []) or tr("Authors unavailable")]))
            url = p.get("doi") or p.get("url") or p.get("openalex_id")
            if url and url.startswith(("https://", "http://")):
                st.link_button(tr("Read source ↗"), url)
        with actions:
            saved = paper_id(p) in s.library
            st.button(tr("★ Saved") if saved else tr("☆ Save"), key=f"{prefix}_{index}",
                      on_click=toggle_paper, args=(p,))


with st.sidebar:
    st.markdown("### 🛰️ ScienceRadar")
    st.caption(tr("RESEARCH INTELLIGENCE / 01"))
    st.radio("Language / Мова", ["EN", "UA"], format_func=lambda code: "English" if code == "EN" else "Українська", horizontal=True, key="language")
    page = st.radio(tr("Workspace"), ["Overview", "Discover papers", "Trend explorer",
                                   "Candidate topics", "Groq copilot", "Saved library"], format_func=tr, key="workspace_page")
    st.divider()
    st.markdown(tr("**Research focus**"))
    st.text_input(tr("Shared topic"), key="topic", label_visibility="collapsed")
    for label, topic in [(tr("AI in education"), DEFAULT),
                         (tr("Human–AI collaboration"), "Human AI collaboration"),
                         (tr("AI & cybersecurity"), "Artificial intelligence cybersecurity")]:
        st.button(label, key="preset_" + label, on_click=set_topic, args=(topic,), use_container_width=True)
    st.divider()
    st.caption(tr("CONNECTION SETTINGS"))
    st.write(tr("🟢 Groq key configured") if os.getenv("GROQ_API_KEY") else tr("⚪ Groq key not configured"))
    st.write(tr("🟢 OpenAlex key configured") if os.getenv("OPENALEX_API_KEY") else tr("⚪ OpenAlex key not configured"))
    st.caption(tr("Key presence is not a connectivity test."))
    st.caption(tr("Saved papers and results stay in this browser session."))

st.markdown(f"""
<div class="hero"><div><div class="eyebrow">{tr("SCIENCE RADAR / DISCOVERY WORKSPACE")}</div>
<h1>{tr("Find the signal.")}<br>{tr("Explore the science.")}</h1>
<p>{tr("Discover research, visualize emerging topics and investigate evidence with your AI copilot.")}</p>
</div><div class="radar" aria-hidden="true"></div></div>
""", unsafe_allow_html=True)
st.caption(tr("ACTIVE TOPIC  /  ") + s.topic)

if page == "Overview":
    st.subheader(tr("Research command center"))
    a,b,c,d = st.columns(4)
    a.metric(tr("Last search matches"), f"{s.papers['total_matches']:,}" if s.papers else "—")
    b.metric(tr("Saved papers"), len(s.library))
    c.metric(tr("Candidate concepts"), len(s.gaps["candidate_topics"]) if s.gaps else "—")
    d.metric(tr("AI responses"), sum(m["role"] == "assistant" for m in s.history))
    st.caption(tr("Metrics reflect the last successful requests, which may concern different topics."))
    limit = st.slider(tr("Papers per scan"), 5, 25, 10, key="scan_limit")
    if st.button(tr("Run research scan"), type="primary"):
        run_tool("papers", search_papers, s.topic, limit)
        run_tool("trends", analyze_trends, s.topic, YEAR-5, YEAR)
        run_tool("gaps", find_research_gaps, s.topic, 50)
    left,right = st.columns([3,2])
    with left:
        with st.container(border=True):
            st.markdown(tr("#### Publication pulse"))
            if s.trends:
                st.caption(s.trends["topic"])
                df = pd.DataFrame(s.trends["yearly"])
                fig = px.area(df,x="year",y="publications",labels=labels(),markers=True,color_discrete_sequence=["#2dd4bf"])
                st.plotly_chart(chart_style(fig),use_container_width=True)
            else:
                st.info(tr("Run a scan to see real publication counts. No demo numbers are displayed."))
    with right:
        with st.container(border=True):
            st.markdown(tr("#### Discovery feed"))
            if s.papers and s.papers["papers"]:
                st.caption(s.papers["topic"])
                for p in s.papers["papers"][:4]:
                    st.write(p["title"])
                    st.caption(str(p.get("year") or "—") + " · " + str(p.get("citations") or 0) + tr(" citations"))
            else:
                st.write(tr("Your latest discoveries will appear here."))
    with st.expander(tr("Recent research activity"), expanded=True):
        if s.activity:
            st.dataframe(pd.DataFrame(s.activity).assign(action=lambda df: df.action.map(tr)).rename(columns={"action":tr("action"),"topic":tr("topic")}),hide_index=True,use_container_width=True)
        else:
            st.caption(tr("No activity yet. Choose a topic and run a scan."))

elif page == "Discover papers":
    st.subheader(tr("Discover scientific literature"))
    left,right = st.columns([3,1])
    with left:
        st.write(tr("Search OpenAlex and build your reading list."))
    with right:
        limit = st.slider(tr("Maximum results"), 1, 25, 10, key="search_limit")
    if st.button(tr("Search papers"), type="primary"):
        run_tool("papers", search_papers, s.topic, limit)
    if s.papers:
        st.caption(tr("Results for: ") + s.papers["topic"])
        rows = s.papers["papers"]
        st.metric(tr("OpenAlex matches"), f"{s.papers['total_matches']:,}")
        sort = st.selectbox(tr("Sort retrieved papers"), ["Relevance", "Newest", "Most cited"], format_func=tr, key="paper_sort")
        only_doi = st.checkbox(tr("Only papers with DOI"), key="only_doi")
        rows = [p for p in rows if not only_doi or p.get("doi")]
        if sort == "Newest":
            rows.sort(key=lambda p: p.get("year") or 0, reverse=True)
        elif sort == "Most cited":
            rows.sort(key=lambda p: p.get("citations") or 0, reverse=True)
        st.caption(f"{len(rows)} " + ("публікацій · фільтри застосовано до отриманої вибірки" if s.language == "UA" else "displayed papers · filters apply to retrieved results"))
        if rows:
            csv_download(rows,"science-radar-papers.csv","papers_csv")
            for i,p in enumerate(rows):
                paper_card(p,"paper",i)
        else:
            st.info(tr("No matching papers in this result set."))

elif page == "Trend explorer":
    st.subheader(tr("Explore publication trends"))
    years = st.slider(tr("Publication years"), 1990, YEAR, (YEAR-5,YEAR), key="trend_years")
    comparison = st.text_input(tr("Optional comparison topic"), placeholder=tr("e.g. Human AI collaboration"), key="compare_topic")
    if st.button(tr("Analyze trends"), type="primary"):
        if run_tool("trends", analyze_trends, s.topic, *years):
            s.pop("comparison_result",None)
            if comparison.strip():
                run_tool("comparison_result", analyze_trends, comparison, *years)
    if s.trends:
        st.caption(tr("Results for: ") + s.trends["topic"])
        df = pd.DataFrame(s.trends["yearly"])
        a,b,c = st.columns(3)
        a.metric(tr("Publications in range"), f"{df.publications.sum():,}")
        b.metric(tr("Peak year"), str(df.loc[df.publications.idxmax(),"year"]) if df.publications.max() else "—")
        c.metric(tr("Latest year count"), f"{df.publications.iloc[-1]:,}")
        df["topic"] = s.trends["topic"]
        if s.get("comparison_result"):
            other = pd.DataFrame(s.comparison_result["yearly"])
            other["topic"] = s.comparison_result["topic"]
            df = pd.concat([df,other],ignore_index=True)
        mode = st.radio(tr("Chart"), ["Line", "Bar"], horizontal=True, format_func=tr, key="chart_mode")
        colors = ["#2dd4bf","#a78bfa"]
        fig = (px.line(df,x="year",y="publications",labels=labels(),color="topic",markers=True,color_discrete_sequence=colors)
               if mode == "Line" else px.bar(df,x="year",y="publications",labels=labels(),color="topic",barmode="group",color_discrete_sequence=colors))
        st.plotly_chart(chart_style(fig),use_container_width=True)
        st.caption(tr("Current-year counts may be incomplete. Search matches are not a comprehensive literature census."))
        csv_download(df.to_dict("records"),"science-radar-trends.csv","trend_csv")

elif page == "Candidate topics":
    st.subheader(tr("Explore underrepresented concepts"))
    st.info(tr("Low frequency in a sample is a hypothesis generator, not proof of a research gap."))
    sample = st.slider(tr("Recent paper sample"),10,100,50,key="sample_size")
    if st.button(tr("Explore concepts"),type="primary"):
        s.gaps = None
        run_tool("gaps",find_research_gaps,s.topic,sample)
    if s.gaps:
        result = s.gaps
        if result.get("requested_sample_size") != sample or result["topic"] != s.topic.strip():
            st.warning(tr("Settings changed. Run analysis again to refresh results."))
        st.caption(result["topic"] + " · " + tr(result["method"]))
        a,b,c,d = st.columns(4)
        a.metric(tr("Requested sample"),result.get("requested_sample_size","—"))
        b.metric(tr("Sampled works"),result["sample_size"])
        c.metric(tr("Works with qualifying topics"),result.get("annotated_works","—"))
        d.metric(tr("Excluded singletons"),result.get("excluded_singletons","—"))
        rows = result["candidate_topics"]
        if rows and "share_percent" in rows[0]:
            df = pd.DataFrame(rows).drop(columns=["examples"])
            fig = px.bar(df,x="paper_count_in_sample",y="concept",
                         labels={**labels(),"share_percent":tr("share_percent"),"mean_assignment_score":tr("mean_assignment_score")},
                         orientation="h",text="share_percent",
                         hover_data=["share_percent","mean_assignment_score"],
                         color_discrete_sequence=["#2dd4bf"])
            fig.update_traces(texttemplate="%{text:.1f}%")
            fig.update_xaxes(dtick=1,rangemode="tozero")
            fig.update_yaxes(autorange="reversed")
            fig = chart_style(fig)
            fig.update_layout(height=max(350,42*len(rows)+90))
            st.plotly_chart(fig,use_container_width=True)
            st.caption(tr("Equal counts are possible; the chart reports actual frequencies. Topic assignment scores are not query relevance scores."))
            st.dataframe(df.rename(columns={**labels(),"share_percent":tr("share_percent"),"mean_assignment_score":tr("mean_assignment_score")}),hide_index=True,use_container_width=True)
            csv_download(df.to_dict("records"),"science-radar-concepts.csv","gaps_csv")
            for row in rows:
                with st.expander(tr("Supporting publications") + " · " + row["concept"]):
                    for item in row["examples"]:
                        st.write(item["title"] or "—")
                        if item["url"] and item["url"].startswith(("https://","http://")):
                            st.markdown(item["url"])
        else:
            st.info(tr("No recurring topics meet the threshold. Try a broader English query or a larger sample."))

elif page == "Groq copilot":
    st.subheader(tr("Research copilot"))
    st.caption(tr("Ask in Ukrainian or English. Each question is processed independently; the session displays previous answers."))
    if not os.getenv("GROQ_API_KEY"):
        st.warning(tr("Add GROQ_API_KEY to your local .env file and restart."))
    a,b,c = st.columns(3)
    for col,label,prompt in [
        (a,tr("Find evidence"),tr("Find five papers with DOI about ")),
        (b,tr("Analyze trends"),tr("Analyze publication trends since 2020 for ")),
        (c,tr("Explore gaps"),tr("Suggest candidate research questions about "))]:
        with col:
            st.button(label,on_click=lambda p=prompt: s.update(prompt=p+s.topic),use_container_width=True)
    for m in s.history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    with st.form("copilot_form"):
        question = st.text_area(tr("Your question"),key="prompt")
        submitted = st.form_submit_button(tr("Ask Groq"),type="primary")
    if submitted and question.strip():
        try:
            with st.spinner(tr("Groq is analyzing your question…")):
                result = answer(question + ("\nВідповідай українською мовою." if s.language == "UA" else "\nRespond in English."))
            s.history.extend([{"role":"user","content":question},{"role":"assistant","content":result}])
            record("Groq question",s.topic)
            st.rerun()
        except Exception as exc:
            safe_error(exc)
    if st.button(tr("Clear conversation")):
        s.history = []
        st.rerun()
    if s.history:
        st.download_button(tr("↓ Export conversation"), "\n\n".join(m["role"]+": "+m["content"] for m in s.history),
                           file_name="science-radar-chat.txt")

else:
    st.subheader(tr("Your reading library"))
    st.caption(tr("Saved in the current session. Export before closing the app."))
    rows = list(s.library.values())
    st.metric(tr("Saved publications"),len(rows))
    if rows:
        csv_download(rows,"science-radar-library.csv","library_csv")
        for i,p in enumerate(rows):
            paper_card(p,"library",i)
    else:
        st.info(tr("Save papers from Discover papers to build your library."))

st.divider()
st.caption(tr("ScienceRadar AI · OpenAlex metadata · Groq tool calling · Verify sources independently."))
