"""Streamlit chat interface for current weather and latest news."""

from __future__ import annotations

import asyncio

import streamlit as st

from agents.orchestrator import handle_query


st.set_page_config(page_title="Weather & News Agent", page_icon="🌦️", layout="centered")
st.title("🌦️ Weather & News Agent")
st.caption("Ask about current weather, tomorrow's forecast, or the latest news. No API keys required.")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "agent_context" not in st.session_state:
    st.session_state.agent_context = {}

with st.sidebar:
    st.subheader("Try asking")
    st.markdown(
        "- What's the weather in Almaty?\n"
        "- Will it rain tomorrow in Astana?\n"
        "- What are the latest headlines?\n"
        "- News about artificial intelligence\n"
        "- Weather in London and news about climate"
    )
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.agent_context = {}
        st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Ask about weather or news…")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Checking live sources…"):
            try:
                response = asyncio.run(handle_query(prompt, st.session_state.agent_context))
                answer = response["assistant_text"]
                st.session_state.agent_context = response.get("context", st.session_state.agent_context)
            except Exception as exc:
                answer = f"I couldn't complete that request. Please try again.\n\nDetails: {exc}"
            st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
