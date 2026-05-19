import streamlit as st
import os
from dotenv import load_dotenv

load_dotenv()

import db
import agent

db.initialize_db()

st.title("Theater Seat Booking Agent")

if "agent_state" not in st.session_state:
    st.session_state.agent_state = {
        "messages": [],
        "movie": "NONE",
        "time": "NONE",
        "seat": "NONE",
        "user_name": "NONE"
    }
    st.session_state.chat_history = [
        {"role": "assistant", "content": "Hello! I can help you book theater seats. What movie would you like to watch?"}
    ]

for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_input = st.chat_input("Type your message here...")

if user_input:
    st.session_state.chat_history.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    try:
        response, st.session_state.agent_state = agent.process_message(user_input, st.session_state.agent_state)
        st.session_state.chat_history.append({"role": "assistant", "content": response})
        with st.chat_message("assistant"):
            st.markdown(response)
    except Exception as e:
        error_msg = f"System Error: {str(e)}"
        st.session_state.chat_history.append({"role": "assistant", "content": error_msg})
        with st.chat_message("assistant"):
            st.markdown(error_msg)
