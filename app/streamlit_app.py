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
    page_icon="◈",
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
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Clean deep neutral slate canvas */
    .stApp {
        background: #0f1117;
        color: #f1f5f9;
    }

    /* Refined minimal sidebar */
    section[data-testid="stSidebar"] {
        background: #13161f;
        border-right: 1px solid #1e2330;
    }

    /* Top workspace header */
    .clean-header {
        background: #151923;
        border: 1px solid #222838;
        border-radius: 14px;
        padding: 1.1rem 1.4rem;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .clean-header-left {
        display: flex;
        align-items: center;
        gap: 0.9rem;
    }
    .clean-logo {
        width: 40px;
        height: 40px;
        border-radius: 10px;
        background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        color: #ffffff;
        font-weight: 700;
        font-size: 1.1rem;
    }
    .clean-title {
        font-size: 1.18rem;
        font-weight: 600;
        color: #f8fafc;
        margin: 0;
        letter-spacing: -0.01em;
    }
    .clean-subtitle {
        font-size: 0.82rem;
        color: #94a3b8;
        margin: 0.15rem 0 0 0;
    }
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        font-size: 0.76rem;
        font-weight: 500;
        color: #cbd5e1;
        background: #1c2230;
        border: 1px solid #2a3245;
        padding: 0.32rem 0.75rem;
        border-radius: 999px;
    }
    .status-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #22c55e;
        display: inline-block;
    }

    /* Subtle metric cards */
    .metric-box {
        background: #151923;
        border: 1px solid #222838;
        border-radius: 12px;
        padding: 0.8rem 1rem;
    }
    .metric-name {
        font-size: 0.73rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
        font-weight: 600;
    }
    .metric-count {
        font-size: 1.25rem;
        font-weight: 600;
        color: #f8fafc;
        margin-top: 0.2rem;
        font-family: 'JetBrains Mono', monospace;
    }
    .metric-unit {
        font-size: 0.78rem;
        color: #64748b;
        font-weight: 400;
    }

    /* Clean chat message alignment without clutter */
    div[data-testid="stChatMessage"] {
        background: transparent !important;
        border: none !important;
        padding: 0.3rem 0 !important;
    }

    .msg-row-user {
        display: flex;
        justify-content: flex-end;
        width: 100%;
    }
    .msg-bubble-user {
        background: #2b3448;
        color: #f8fafc;
        padding: 0.72rem 1rem;
        border-radius: 16px 16px 4px 16px;
        max-width: 72%;
        border: 1px solid #38435c;
        font-size: 0.93rem;
        line-height: 1.5;
    }

    .msg-row-ai {
        display: flex;
        justify-content: flex-start;
        width: 100%;
    }
    .msg-bubble-ai {
        background: #161b26;
        color: #e2e8f0;
        padding: 0.8rem 1.05rem;
        border-radius: 16px 16px 16px 4px;
        max-width: 86%;
        border: 1px solid #242b3d;
        font-size: 0.93rem;
        line-height: 1.55;
    }
    .msg-header {
        font-size: 0.74rem;
        font-weight: 600;
        color: #818cf8;
        margin-bottom: 0.3rem;
    }
    .msg-time {
        text-align: right;
        font-size: 0.68rem;
        color: #64748b;
        margin-top: 0.3rem;
    }

    /* Subtle suggestion buttons */
    div.stButton > button {
        border-radius: 10px;
        border: 1px solid #252c3d;
        background: #161b26;
        color: #cbd5e1;
        font-size: 0.8rem;
        font-weight: 500;
        padding: 0.48rem 0.85rem;
        transition: all 0.15s ease;
    }
    div.stButton > button:hover {
        border-color: #6366f1;
        background: #1d2434;
        color: #ffffff;
    }

    /* Clean bottom message input bar */
    div[data-testid="stChatInput"] {
        background: #0f1117 !important;
        border-top: 1px solid #1e2330;
        padding-top: 0.6rem;
        padding-bottom: 0.7rem;
    }
    div[data-testid="stChatInput"] > div {
        background: #161b26 !important;
        border: 1px solid #2a3245 !important;
        border-radius: 14px !important;
        padding: 0.2rem 0.5rem !important;
    }
    div[data-testid="stChatInput"] > div:focus-within {
        border-color: #6366f1 !important;
    }
    div[data-testid="stChatInput"] textarea {
        color: #f1f5f9 !important;
        font-size: 0.93rem !important;
    }
    div[data-testid="stChatInput"] button {
        background: #4f46e5 !important;
        color: #ffffff !important;
        border-radius: 10px !important;
    }

    /* Subtle tool badge */
    .tool-tag {
        display: inline-block;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.71rem;
        color: #94a3b8;
        background: #1c2230;
        border: 1px solid #2a3245;
        border-radius: 6px;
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
    st.markdown("**Available Tables**")
    for tbl in tables:
        st.markdown(f"- `{tbl}` ({table_counts.get(tbl, 0)} rows)")

    st.markdown("---")
    if st.button("Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.rerun()

# Clean Header
st.markdown(
    """
    <div class="clean-header">
        <div class="clean-header-left">
            <div class="clean-logo">DB</div>
            <div>
                <p class="clean-title">MCP Database Assistant</p>
                <p class="clean-subtitle">Natural-language analytics over SQLite with read-only MCP execution</p>
            </div>
        </div>
        <div class="status-pill"><span class="status-dot"></span> Connected · INR (₹)</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Balanced Table Metric Row
metric_cols = st.columns(min(max(len(tables), 1), 5))
for idx, tbl in enumerate(tables[:5]):
    with metric_cols[idx]:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-name">{tbl.replace("_", " ")}</div>
                <div class="metric-count">{table_counts.get(tbl, 0)} <span class="metric-unit">rows</span></div>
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
        <div class="msg-row-user">
            <div class="msg-bubble-user">
                {text}
                <div class="msg-time">{ts}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_ai_bubble(text: str, ts: str) -> None:
    st.markdown(
        f"""
        <div class="msg-row-ai">
            <div class="msg-bubble-ai">
                <div class="msg-header">Assistant</div>
                {text}
                <div class="msg-time">{ts}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


for msg in st.session_state.messages:
    ts = msg.get("time", datetime.now().strftime("%I:%M %p"))
    if msg["role"] == "user":
        with st.chat_message("user", avatar="👤"):
            render_user_bubble(msg["content"], ts)
    else:
        with st.chat_message("assistant", avatar="◈"):
            render_ai_bubble(msg["content"], ts)
            if msg.get("records"):
                render_records_and_chart(msg["records"], chart_type)
            if msg.get("tools_used"):
                pills_html = "".join(
                    f'<span class="tool-tag">{t}</span>' for t in dict.fromkeys(msg["tools_used"])
                )
                st.markdown(pills_html, unsafe_allow_html=True)

typed_prompt = st.chat_input("Write a message. Follow.")
user_prompt = typed_prompt or st.session_state.pending_prompt
if st.session_state.pending_prompt:
    st.session_state.pending_prompt = None

if user_prompt:
    now_str = datetime.now().strftime("%I:%M %p")
    st.session_state.messages.append({"role": "user", "content": user_prompt, "time": now_str})
    with st.chat_message("user", avatar="👤"):
        render_user_bubble(user_prompt, now_str)

    with st.chat_message("assistant", avatar="◈"):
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
                    f'<span class="tool-tag">{t}</span>' for t in dict.fromkeys(result.tools_used)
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