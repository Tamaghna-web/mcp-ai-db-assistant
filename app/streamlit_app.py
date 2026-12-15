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
    page_title="MCP AI Database Assistant",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Ensure database and tables (including students & teachers) exist on startup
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

    /* Subtle WhatsApp dark wallpaper pattern + obsidian gradient */
    .stApp {
        background-color: #0b141a;
        background-image:
            radial-gradient(rgba(37, 211, 102, 0.06) 1px, transparent 1px),
            radial-gradient(circle at 15% 10%, rgba(16, 185, 129, 0.12), transparent 38%),
            linear-gradient(180deg, #0b141a 0%, #0f1b24 100%);
        background-size: 24px 24px, 100% 100%, 100% 100%;
        color: #e9edef;
    }

    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background: #111b21;
        border-right: 1px solid rgba(134, 150, 160, 0.18);
    }

    /* WhatsApp-style top chat bar */
    .wa-header {
        background: linear-gradient(135deg, #1f2c34 0%, #111b21 100%);
        border: 1px solid rgba(37, 211, 102, 0.28);
        border-radius: 16px;
        padding: 1rem 1.35rem;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
    }
    .wa-header-left {
        display: flex;
        align-items: center;
        gap: 0.85rem;
    }
    .wa-avatar {
        width: 44px;
        height: 44px;
        border-radius: 50%;
        background: linear-gradient(135deg, #25d366 0%, #128c7e 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.3rem;
        color: #0b141a;
        font-weight: 800;
        box-shadow: 0 0 16px rgba(37, 211, 102, 0.35);
    }
    .wa-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: #e9edef;
        margin: 0;
    }
    .wa-status {
        font-size: 0.8rem;
        color: #25d366;
        margin: 0.1rem 0 0 0;
        font-weight: 500;
    }
    .wa-badge {
        font-size: 0.74rem;
        font-weight: 600;
        color: #25d366;
        background: rgba(37, 211, 102, 0.12);
        border: 1px solid rgba(37, 211, 102, 0.32);
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
    }

    /* Stat cards */
    .stat-card {
        background: #182229;
        border: 1px solid rgba(134, 150, 160, 0.18);
        border-radius: 12px;
        padding: 0.75rem 0.95rem;
    }
    .stat-label {
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #8696a0;
        font-weight: 600;
    }
    .stat-value {
        font-size: 1.2rem;
        font-weight: 700;
        color: #25d366;
        margin-top: 0.1rem;
        font-family: 'JetBrains Mono', monospace;
    }

    /* Hide default full-width Streamlit chat box chrome so custom WhatsApp bubbles shine */
    div[data-testid="stChatMessage"] {
        background: transparent !important;
        border: none !important;
        padding: 0.25rem 0 !important;
    }

    /* Right-aligned green WhatsApp user bubble */
    .wa-row-user {
        display: flex;
        justify-content: flex-end;
        width: 100%;
    }
    .wa-bubble-user {
        background: #005c4b;
        color: #e9edef;
        padding: 0.7rem 0.95rem 0.45rem 0.95rem;
        border-radius: 16px 4px 16px 16px;
        max-width: 76%;
        box-shadow: 0 3px 10px rgba(0, 0, 0, 0.28);
        border: 1px solid rgba(37, 211, 102, 0.22);
        font-size: 0.95rem;
        line-height: 1.45;
    }

    /* Left-aligned dark WhatsApp AI bubble */
    .wa-row-ai {
        display: flex;
        justify-content: flex-start;
        width: 100%;
    }
    .wa-bubble-ai {
        background: #202c33;
        color: #e9edef;
        padding: 0.75rem 1rem 0.5rem 1rem;
        border-radius: 4px 16px 16px 16px;
        max-width: 88%;
        box-shadow: 0 3px 10px rgba(0, 0, 0, 0.28);
        border: 1px solid rgba(134, 150, 160, 0.18);
        font-size: 0.95rem;
        line-height: 1.5;
    }
    .wa-sender {
        font-size: 0.74rem;
        font-weight: 700;
        color: #25d366;
        margin-bottom: 0.25rem;
    }
    .wa-meta {
        text-align: right;
        font-size: 0.68rem;
        color: #8696a0;
        margin-top: 0.25rem;
    }
    .wa-ticks {
        color: #53bdeb;
        font-weight: 700;
        margin-left: 3px;
    }

    /* Quick prompt pills */
    div.stButton > button {
        border-radius: 999px;
        border: 1px solid rgba(37, 211, 102, 0.35);
        background: #182229;
        color: #e9edef;
        font-size: 0.8rem;
        font-weight: 500;
        padding: 0.4rem 0.85rem;
        transition: all 0.15s ease;
    }
    div.stButton > button:hover {
        border-color: #25d366;
        background: rgba(37, 211, 102, 0.16);
        color: #ffffff;
    }

    /* WhatsApp-inspired bottom message input bar */
    div[data-testid="stChatInput"] {
        background: #111b21 !important;
        border-top: 1px solid rgba(134, 150, 160, 0.18);
        padding-top: 0.55rem;
        padding-bottom: 0.65rem;
    }
    div[data-testid="stChatInput"] > div {
        background: #2a3942 !important;
        border: 1px solid rgba(37, 211, 102, 0.35) !important;
        border-radius: 999px !important;
        padding: 0.2rem 0.55rem !important;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.32);
    }
    div[data-testid="stChatInput"] textarea {
        color: #e9edef !important;
        font-size: 0.95rem !important;
    }
    div[data-testid="stChatInput"] button {
        background: #25d366 !important;
        color: #0b141a !important;
        border-radius: 50% !important;
    }

    /* Tool badges */
    .tool-pill {
        display: inline-block;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        color: #25d366;
        background: rgba(37, 211, 102, 0.12);
        border: 1px solid rgba(37, 211, 102, 0.3);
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
    st.markdown("### 💬 MCP Chat Settings")
    st.caption("WhatsApp-Style AI Database Assistant")

    model_options = ["gemini-3.5-flash-lite", "gemini-2.5-pro", "gemini-2.5-flash"]
    default_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    if default_model not in model_options:
        model_options.insert(0, default_model)

    selected_model = st.selectbox("Gemini Model", model_options, index=0)
    chart_type = st.selectbox("Result Chart Type", ["Auto", "Bar", "Line", "Area", "None"], index=0)

    st.markdown("---")
    st.markdown("**Database Tables**")
    for tbl in tables:
        st.markdown(f"- `{tbl}` · **{table_counts.get(tbl, 0)}** rows")

    st.markdown("---")
    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.rerun()

# WhatsApp-Style Top Header
st.markdown(
    """
    <div class="wa-header">
        <div class="wa-header-left">
            <div class="wa-avatar">AI</div>
            <div>
                <p class="wa-title">MCP Database AI Assistant</p>
                <p class="wa-status">● online · read-only SQLite MCP tools ready</p>
            </div>
        </div>
        <div class="wa-badge">INR (₹) · Live SQL</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Live Table Metric Strip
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

st.markdown("<div style='height: 0.55rem;'></div>", unsafe_allow_html=True)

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


# Render chat history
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

typed_prompt = st.chat_input("Message MCP AI Database Assistant...")
user_prompt = typed_prompt or st.session_state.pending_prompt
if st.session_state.pending_prompt:
    st.session_state.pending_prompt = None

if user_prompt:
    now_str = datetime.now().strftime("%I:%M %p")
    st.session_state.messages.append({"role": "user", "content": user_prompt, "time": now_str})
    with st.chat_message("user", avatar="🧑"):
        render_user_bubble(user_prompt, now_str)

    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("Typing..."):
            result = ask_database_assistant(
                user_question=user_prompt,
                chat_history=st.session_state.messages[:-1],
                model_name=selected_model,
            )

        reply_time = datetime.now().strftime("%I:%M %p")
        if result.error:
            st.error(result.error)
            st.session_state.messages.append(
                {"role": "assistant", "content": f"⚠️ {result.error}", "time": reply_time}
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