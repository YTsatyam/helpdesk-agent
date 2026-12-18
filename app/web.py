"""Streamlit UI: type or speak a question; hear the answer.
Run:  streamlit run app/web.py
"""
import streamlit as st

from app.agent import ask
from app.voice import speak, transcribe

st.title("HR / IT Helpdesk Agent")

text_q = st.text_input("Type your question")
audio = st.audio_input("...or speak it")

question = None
if audio is not None:
    question = transcribe(audio.getvalue())
    st.caption(f"Heard: {question}")
elif text_q:
    question = text_q

if question:
    with st.spinner("Thinking..."):
        reply = ask(question)  # same guardrails apply to typed and spoken input
    st.write(reply)
    st.audio(speak(reply))
