import os
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.mcp_client_service import ask_database_assistant
from db.init_db import get_db_path, init_database

st.set_page_config(
    page_title="MCP AI Database Assistant",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Ensure database and tables (including students & teachers) are ready on startup
init_database()


def get_db_overview() -> tuple[list[str], dict[str, int]]:
    db_path = get_db_path()
    if not db_path.exists():
        init_database(db_path)
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name ASC"
        )
        tables = [row[0] for row in cur.fetchall()]
        counts: dict[str, int] = {}
        for tbl in tables:
            cur.execute(f'SELECT COUNT(*) FROM "{tbl}"')
            counts[tbl] = int(cur.fetchone()[0])
        return tables, counts
    finally:
        conn.close()


st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Deep obsidian gradient background */
    .stApp {
        background: radial-gradient(circle at 12% 10%, rgba(99, 102, 241, 0.16), transparent 36%),
                    radial-gradient(circle at 88% 15%, rgba(16, 185, 129, 0.12), transparent 34%),
                    linear-gradient(180deg, #090d16 0%, #0d1322 100%);
        color: #e2e8f0;
    }

    /* Glass sidebar */
    section[data-testid="stSidebar"] {
        background: rgba(13, 19, 34, 0.85);
        backdrop-filter: blur(14px);
        border-right: 1px solid rgba(148, 163, 184, 0.14);
    }

    /* Hero header card */
    .hero-banner {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.72), rgba(15, 23, 42, 0.88));
        border: 1px solid rgba(129, 140, 248, 0.28);
        border-radius: 18px;
        padding: 1.4rem 1.75rem;
        margin-bottom: 1.1rem;
        box-shadow: 0 14px 36px rgba(0, 0, 0, 0.38);
        backdrop-filter: blur(12px);
    }
    .hero-badge {
        display: inline-block;
        font-size: 0.74rem;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #34d399;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(52, 211, 153, 0.35);
        padding: 0.22rem 0.65rem;
        border-radius: 999px;
        margin-bottom: 0.55rem;
    }
    .hero-title {
        font-size: 1.95rem;
        font-weight: 800;
        margin: 0;
        background: linear-gradient(90deg, #f8fafc 0%, #a5b4fc 55%, #34d399 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.02em;
    }
    .hero-sub {
        color: #94a3b8;
        font-size: 0.93rem;
        margin-top: 0.35rem;
        margin-bottom: 0;
    }

    /* Stat cards */
    .stat-card {
        background: rgba(30, 41, 59, 0.52);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 14px;
        padding: 0.85rem 1rem;
        backdrop-filter: blur(10px);
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    .stat-card:hover {
        transform: translateY(-2px);
        border-color: rgba(129, 140, 248, 0.45);
    }
    .stat-label {
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94a3b8;
        font-weight: 600;
    }
    .stat-value {
        font-size: 1.35rem;
        font-weight: 700;
        color: #f8fafc;
        margin-top: 0.15rem;
        font-family: 'JetBrains Mono', monospace;
    }

    /* Chat messages */
    div[data-testid="stChatMessage"] {
        background: rgba(30, 41, 59, 0.48);
        border: 1px solid rgba(148, 163, 184, 0.14);
        border-radius: 16px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.75rem;
        backdrop-filter: blur(8px);
    }

    /* Quick prompt pills */
    div.stButton > button {
        border-radius: 999px;
        border: 1px solid rgba(129, 140, 248, 0.32);
        background: rgba(30, 41, 59, 0.68);
        color: #e2e8f0;
        font-size: 0.82rem;
        font-weight: 500;
        padding: 0.42rem 0.9rem;
        transition: all 0.18s ease;
    }
    div.stButton > button:hover {
        border-color: #818cf8;
        background: rgba(99, 102, 241, 0.22);
        color: #ffffff;
    }

    /* Tool tag badges */
    .tool-pill {
        display: inline-block;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        color: #a5b4fc;
        background: rgba(99, 102, 241, 0.14);
        border: 1px solid rgba(129, 140, 248, 0.3);
        border-radius: 6px;
        padding: 0.15rem 0.5rem;
        margin-right: 0.35rem;
        margin-top: 0.35rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

tables, table_counts = get_db_overview()

with st.sidebar:
    st.markdown("### ⚡ MCP DB Control Panel")
    st.caption("Read-only SQLite + Gemini MCP Engine")

    model_options = ["gemini-3.5-flash-lite", "gemini-2.5-pro", "gemini-2.5-flash"]
    default_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    if default_model not in model_options:
        model_options.insert(0, default_model)

    selected_model = st.selectbox("Gemini Model", model_options, index=0)
    chart_type = st.selectbox("Result Chart Type", ["Auto", "Bar", "Line", "Area", "None"], index=0)

    st.markdown("---")
    st.markdown("**Connected Tables**")
    for tbl in tables:
        st.markdown(f"- `{tbl}` · **{table_counts.get(tbl, 0)}** rows")

    st.markdown("---")
    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.rerun()

# Hero Banner
st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-badge">● Live MCP Read-Only Connection · INR (₹)</div>
        <h1 class="hero-title">MCP-Based AI Database Assistant</h1>
        <p class="hero-sub">Ask natural-language questions across employees, students, teachers, inventory, and sales with live SQLite tool execution.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Top Live Metric Strip
metric_cols = st.columns(min(max(len(tables), 1), 5))
for idx, tbl in enumerate(tables[:5]):
    with metric_cols[idx]:
        st.markdown(
            f"""
            <div class="stat-card">
                <div class="stat-label">{tbl.replace("_", " ")}</div>
                <div class="stat-value">{table_counts.get(tbl, 0)} rows</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("<div style='height: 0.65rem;'></div>", unsafe_allow_html=True)

# One-click sample query pills
quick_queries = [
    "Show all students with their teacher, sem_no, and fees_inr",
    "Show all employees working in the IT department",
    "Compare department payroll totals in INR",
    "Show products with low stock levels",
]
pill_cols = st.columns(len(quick_queries))
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

for idx, q_text in enumerate(quick_queries):
    with pill_cols[idx]:
        if st.button(q_text, key=f"pill_{idx}", use_container_width=True):
            st.session_state.pending_prompt = q_text

if "messages" not in st.session_state:
    st.session_state.messages = []


def render_records_and_chart(records: list[dict], selected_chart: str) -> None:
    if not records:
        return
    df = pd.DataFrame(records)
    st.dataframe(df, use_container_width=True, hide_index=True)

    if selected_chart == "None" or len(df) < 2:
        return
    num_cols = [c for c in df.select_dtypes(include="number").columns if not c.endswith("_id") and c != "sem_no"]
    cat_cols = [c for c in df.select_dtypes(exclude="number").columns if "email" not in c and "date" not in c]
    if not num_cols or not cat_cols:
        return

    chart_df = df[[cat_cols[0], num_cols[0]]].set_index(cat_cols[0])
    if selected_chart in ("Auto", "Bar"):
        st.bar_chart(chart_df, use_container_width=True)
    elif selected_chart == "Line":
        st.line_chart(chart_df, use_container_width=True)
    elif selected_chart == "Area":
        st.area_chart(chart_df, use_container_width=True)


# Render existing chat history
for msg in st.session_state.messages:
    avatar = "🧑" if msg["role"] == "user" else "🤖"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])
        if msg.get("records"):
            render_records_and_chart(msg["records"], chart_type)
        if msg.get("tools_used"):
            pills_html = "".join(f'<span class="tool-pill">⚙ {t}</span>' for t in dict.fromkeys(msg["tools_used"]))
            st.markdown(pills_html, unsafe_allow_html=True)

typed_prompt = st.chat_input("Ask anything about employees, students, teachers, inventory, or sales...")
user_prompt = typed_prompt or st.session_state.pending_prompt
if st.session_state.pending_prompt:
    st.session_state.pending_prompt = None

if user_prompt:
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(user_prompt)

    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("Querying SQLite via MCP tools..."):
            result = ask_database_assistant(
                user_question=user_prompt,
                chat_history=st.session_state.messages[:-1],
                model_name=selected_model,
            )

        if result.error:
            st.error(result.error)
            st.session_state.messages.append({"role": "assistant", "content": f"⚠️ {result.error}"})
        else:
            st.markdown(result.explanation)
            if result.records:
                render_records_and_chart(result.records, chart_type)
            if result.tools_used:
                pills_html = "".join(
                    f'<span class="tool-pill">⚙ {t}</span>' for t in dict.fromkeys(result.tools_used)
                )
                st.markdown(pills_html, unsafe_allow_html=True)
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": result.explanation,
                    "records": result.records,
                    "tools_used": result.tools_used,
                }
            )