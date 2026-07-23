"""
streamlit_app.py
------------------
Optional Streamlit chat UI for the AI Agent.
Talks to the FastAPI backend over HTTP.

Run with:
    streamlit run streamlit_app.py

Make sure the FastAPI backend is already running on http://localhost:8000
(uvicorn app.main:app --reload) before using this UI.
"""

import streamlit as st
import requests

API_URL = "http://localhost:8000/chat"

st.set_page_config(page_title="AI Agent", page_icon="🤖")
st.title("🤖 AI Agent with Tool Calling")
st.caption("Ask me about math, weather, date/time, or general facts.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

user_input = st.chat_input("Ask something, e.g. 'What is 45 * 78?'")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                resp = requests.post(API_URL, json={"query": user_input}, timeout=30)
                data = resp.json()
                answer = data.get("response", "Sorry, I couldn't process that.")
                tool = data.get("tool", "None")
                st.write(answer)
                st.caption(f"🔧 Tool used: {tool}")
                st.session_state.messages.append({"role": "assistant", "content": answer})
            except requests.RequestException:
                st.error("Could not reach the backend. Is it running on http://localhost:8000 ?")
