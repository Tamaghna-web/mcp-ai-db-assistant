import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from app.mcp_client_service import ask_database_assistant
from db.init_db import init_database

load_dotenv()
st.set_page_config(page_title="MCP AI Database Assistant", page_icon="🗄️", layout="wide")
init_database()
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.title("MCP DB Assistant")
    model_choice = st.selectbox("Gemini Model", ["gemini-3.5-flash-lite", "gemini-2.5-pro"], index=0)
    chart_type = st.selectbox("Result Chart Type", ["Auto", "Bar Chart", "Line Chart", "None"], index=0)
    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

st.header("MCP-Based AI Database Assistant")
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("error"):
            st.error(msg["error"])
        else:
            st.markdown(msg["content"])
            if msg.get("tools_used"):
                st.caption("MCP Tools used: " + ", ".join(dict.fromkeys(msg["tools_used"])))
            recs = msg.get("records") or []
            if recs:
                df = pd.DataFrame(recs)
                st.dataframe(df, use_container_width=True, hide_index=True)
                num_cols = df.select_dtypes(include="number").columns.tolist()
                lbl_cols = [c for c in df.columns if c not in num_cols]
                metrics = [c for c in num_cols if not c.endswith("_id") and c != "reorder_level"] or num_cols
                if metrics and lbl_cols and chart_type != "None":
                    cdf = df.set_index(lbl_cols[0])[[metrics[0]]]
                    if chart_type == "Line Chart" or (chart_type == "Auto" and "date" in lbl_cols[0].lower()):
                        st.line_chart(cdf)
                    else:
                        st.bar_chart(cdf)

prompt = st.chat_input("Example: Show all employees working in the IT department.")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1] if not m.get("error")]
    with st.chat_message("assistant"):
        with st.spinner("Querying MCP server and Gemini..."):
            res = ask_database_assistant(prompt, history, model_choice)
        if res.error:
            st.error(res.error)
            st.session_state.messages.append({"role": "assistant", "content": "", "error": res.error})
        else:
            st.markdown(res.explanation)
            if res.tools_used:
                st.caption("MCP Tools used: " + ", ".join(dict.fromkeys(res.tools_used)))
            if res.records:
                df = pd.DataFrame(res.records)
                st.dataframe(df, use_container_width=True, hide_index=True)
            st.session_state.messages.append({"role": "assistant", "content": res.explanation, "records": res.records, "tools_used": res.tools_used})
