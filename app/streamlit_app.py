from datetime import datetime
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
    page_title="MCP Database Assistant",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Ensure database and tables exist on startup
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
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Midnight navy background inspired by reference UI */
    .stApp {
        background: radial-gradient(circle at 15% 12%, rgba(56, 189, 248, 0.14), transparent 36%),
                    radial-gradient(circle at 85% 18%, rgba(168, 85, 247, 0.16), transparent 38%),
                    linear-gradient(160deg, #0b0e1a 0%, #101528 55%, #0c0f1d 100%);
        color: #f1f5f9;
    }

    /* Glassy dark sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #11162a 0%, #0d1120 100%);
        border-right: 1px solid rgba(148, 163, 184, 0.14);
    }

    /* Top card with subtle diagonal sheen */
    .grad-header {
        background: linear-gradient(135deg, rgba(30, 41, 78, 0.82) 0%, rgba(17, 22, 42, 0.92) 65%, rgba(45, 27, 78, 0.65) 100%);
        border: 1px solid rgba(139, 92, 246, 0.28);
        border-radius: 20px;
        padding: 1.15rem 1.45rem;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: 0 14px 34px rgba(4, 7, 17, 0.55);
        backdrop-filter: blur(12px);
    }
    .grad-header-left {
        display: flex;
        align-items: center;
        gap: 0.95rem;
    }
    .grad-orb {
        width: 44px;
        height: 44px;
        border-radius: 50%;
        background: linear-gradient(135deg, #38bdf8 0%, #818cf8 50%, #c026d3 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        color: #ffffff;
        font-weight: 700;
        font-size: 0.95rem;
        box-shadow: 0 0 20px rgba(168, 85, 247, 0.35);
    }
    .grad-title {
        font-size: 1.2rem;
        font-weight: 700;
        color: #ffffff;
        margin: 0;
        letter-spacing: -0.01em;
    }
    .grad-sub {
        font-size: 0.82rem;
        color: #94a3b8;
        margin: 0.15rem 0 0 0;
    }
    .grad-pill {
        font-size: 0.76rem;
        font-weight: 600;
        color: #f8fafc;
        background: linear-gradient(90deg, rgba(56, 189, 248, 0.2), rgba(168, 85, 247, 0.28));
        border: 1px solid rgba(168, 85, 247, 0.45);
        padding: 0.35rem 0.85rem;
        border-radius: 999px;
    }

    /* Rounded metric cards */
    .grad-card {
        background: linear-gradient(145deg, rgba(25, 34, 64, 0.78), rgba(15, 20, 38, 0.9));
        border: 1px solid rgba(148, 163, 184, 0.15);
        border-radius: 18px;
        padding: 0.85rem 1.05rem;
        box-shadow: 0 10px 24px rgba(4, 7, 17, 0.4);
    }
    .grad-card-label {
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
        font-weight: 600;
    }
    .grad-card-val {
        font-size: 1.25rem;
        font-weight: 700;
        background: linear-gradient(90deg, #38bdf8 0%, #c084fc 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-top: 0.2rem;
        font-family: 'JetBrains Mono', monospace;
    }
    .grad-card-unit {
        font-size: 0.78rem;
        color: #64748b;
        -webkit-text-fill-color: #64748b;
        font-weight: 500;
    }

    /* Chat bubbles */
    div[data-testid="stChatMessage"] {
        background: transparent !important;
        border: none !important;
        padding: 0.3rem 0 !important;
    }
    .wa-row-user {
        display: flex;
        justify-content: flex-end;
        width: 100%;
    }
    .wa-bubble-user {
        background: linear-gradient(135deg, #2563eb 0%, #7c3aed 100%);
        color: #ffffff;
        padding: 0.75rem 1rem 0.5rem 1rem;
        border-radius: 18px 18px 4px 18px;
        max-width: 74%;
        box-shadow: 0 8px 22px rgba(124, 58, 237, 0.28);
        font-size: 0.94rem;
        line-height: 1.5;
    }
    .wa-row-ai {
        display: flex;
        justify-content: flex-start;
        width: 100%;
    }
    .wa-bubble-ai {
        background: linear-gradient(145deg, rgba(24, 32, 60, 0.92), rgba(15, 20, 38, 0.96));
        color: #e2e8f0;
        padding: 0.8rem 1.05rem 0.5rem 1.05rem;
        border-radius: 18px 18px 18px 4px;
        max-width: 86%;
        border: 1px solid rgba(139, 92, 246, 0.24);
        box-shadow: 0 8px 22px rgba(4, 7, 17, 0.45);
        font-size: 0.94rem;
        line-height: 1.55;
    }
    .wa-sender {
        font-size: 0.74rem;
        font-weight: 700;
        background: linear-gradient(90deg, #38bdf8, #c084fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.28rem;
    }
    .wa-meta {
        text-align: right;
        font-size: 0.68rem;
        color: rgba(226, 232, 240, 0.68);
        margin-top: 0.3rem;
    }
    .wa-ticks {
        color: #67e8f9;
        font-weight: 700;
        margin-left: 3px;
    }

    /* Suggestion buttons */
    div.stButton > button {
        border-radius: 14px;
        border: 1px solid rgba(139, 92, 246, 0.28);
        background: rgba(23, 31, 58, 0.82);
        color: #e2e8f0;
        font-size: 0.8rem;
        font-weight: 500;
        padding: 0.5rem 0.85rem;
        transition: all 0.16s ease;
    }
    div.stButton > button:hover {
        border-color: #a855f7;
        background: linear-gradient(90deg, rgba(56, 189, 248, 0.18), rgba(168, 85, 247, 0.24));
        color: #ffffff;
    }

    /* Bottom composer bar */
    div[data-testid="stChatInput"] {
        background: rgba(11, 14, 26, 0.92) !important;
        border-top: 1px solid rgba(148, 163, 184, 0.14);
        padding-top: 0.6rem;
        padding-bottom: 0.7rem;
    }
    div[data-testid="stChatInput"] > div {
        background: #171f3a !important;
        border: 1px solid rgba(139, 92, 246, 0.38) !important;
        border-radius: 16px !important;
        padding: 0.2rem 0.55rem !important;
    }
    div[data-testid="stChatInput"] textarea {
        color: #f8fafc !important;
        font-size: 0.94rem !important;
    }
    div[data-testid="stChatInput"] button {
        background: linear-gradient(135deg, #38bdf8 0%, #9333ea 100%) !important;
        color: #ffffff !important;
        border-radius: 12px !important;
    }

    .tool-pill {
        display: inline-block;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.71rem;
        color: #c084fc;
        background: rgba(168, 85, 247, 0.14);
        border: 1px solid rgba(168, 85, 247, 0.34);
        border-radius: 8px;
        padding: 0.15rem 0.5rem;
        margin-right: 0.35rem;
        margin-top: 0.4rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

tables, table_counts = get_db_overview()

with st.sidebar:
    st.markdown("### Workspace Settings")
    st.caption("MCP Read-Only SQLite Assistant")

    model_options = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
    default_model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    if default_model not in model_options:
        model_options.insert(0, default_model)

    selected_model = st.selectbox("Model", model_options, index=0)
    chart_type = st.selectbox("Chart Visualization", ["Auto", "Bar", "Line", "Area", "None"], index=0)

    st.markdown("---")
    if st.button("Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.rerun()

st.markdown(
    """
    <div class="grad-header">
        <div class="grad-header-left">
            <div class="grad-orb">AI</div>
            <div>
                <p class="grad-title">MCP Database Assistant</p>
                <p class="grad-sub">Natural-language analytics over SQLite with read-only MCP execution</p>
            </div>
        </div>
        <div class="grad-pill">● Connected · INR (₹)</div>
    </div>
    """,
    unsafe_allow_html=True,
)

metric_cols = st.columns(min(max(len(tables), 1), 5))
for idx, tbl in enumerate(tables[:5]):
    with metric_cols[idx]:
        st.markdown(
            f"""
            <div class="grad-card">
                <div class="grad-card-label">{tbl.replace("_", " ")}</div>
                <div class="grad-card-val">{table_counts.get(tbl, 0)} <span class="grad-card-unit">rows</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("<div style='height: 0.6rem;'></div>", unsafe_allow_html=True)

suggestions = [
    "Show all students with their teacher, sem_no, and fees_inr",
    "Show all employees working in the IT department",
    "Compare department payroll totals in INR",
    "Show products with low stock levels",
]

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None


@st.dialog("Query Preview")
def open_suggestion_popup(selected_suggestion: str) -> None:
    st.write(selected_suggestion)
    if st.button("Show all the impressions", key="btn_show_all_impressions", use_container_width=True):
        st.session_state.pending_prompt = selected_suggestion
        st.rerun()


pill_cols = st.columns(len(suggestions))
for idx, s_text in enumerate(suggestions):
    with pill_cols[idx]:
        if st.button(s_text, key=f"sug_{idx}", use_container_width=True):
            open_suggestion_popup(s_text)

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


def render_user_bubble(text: str, ts: str) -> None:
    st.markdown(
        f"""
        <div class="wa-row-user">
            <div class="wa-bubble-user">
                {text}
                <div class="wa-meta">{ts} <span class="wa-ticks">✓✓</span></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_ai_bubble(text: str, ts: str) -> None:
    st.markdown(
        f"""
        <div class="wa-row-ai">
            <div class="wa-bubble-ai">
                <div class="wa-sender">MCP AI Assistant</div>
                {text}
                <div class="wa-meta">{ts}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


for msg in st.session_state.messages:
    ts = msg.get("time", datetime.now().strftime("%I:%M %p"))
    if msg["role"] == "user":
        with st.chat_message("user", avatar="🧑"):
            render_user_bubble(msg["content"], ts)
    else:
        with st.chat_message("assistant", avatar="🤖"):
            render_ai_bubble(msg["content"], ts)
            if msg.get("records"):
                render_records_and_chart(msg["records"], chart_type)
            if msg.get("tools_used"):
                pills_html = "".join(
                    f'<span class="tool-pill">⚙ {t}</span>' for t in dict.fromkeys(msg["tools_used"])
                )
                st.markdown(pills_html, unsafe_allow_html=True)

typed_prompt = st.chat_input("Write a message. Follow.")
user_prompt = typed_prompt or st.session_state.pending_prompt
if st.session_state.pending_prompt:
    st.session_state.pending_prompt = None

if user_prompt:
    now_str = datetime.now().strftime("%I:%M %p")
    st.session_state.messages.append({"role": "user", "content": user_prompt, "time": now_str})
    with st.chat_message("user", avatar="🧑"):
        render_user_bubble(user_prompt, now_str)

    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("Running query..."):
            result = ask_database_assistant(
                user_question=user_prompt,
                chat_history=st.session_state.messages[:-1],
                model_name=selected_model,
            )

        reply_time = datetime.now().strftime("%I:%M %p")
        if result.error:
            st.error(result.error)
            st.session_state.messages.append(
                {"role": "assistant", "content": result.error, "time": reply_time}
            )
        else:
            render_ai_bubble(result.explanation, reply_time)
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
                    "time": reply_time,
                }
            )