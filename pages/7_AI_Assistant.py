import streamlit as st

from src.ai_assistant import ask_business_question

st.set_page_config(page_title="AI Assistant", layout="wide")

st.title("AI Assistant")
st.write("Ask questions about your analysed business data.")

# Streamlit reruns this entire script on every interaction, so we need
# to store the chat history in st.session_state — a dictionary-like
# object that PERSISTS across reruns for the same browser session,
# unlike a normal Python variable which would reset every time.
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

SUGGESTED_QUESTIONS = [
    "Why did revenue decrease?",
    "Which products should we discontinue?",
    "Which customers generate the highest value?",
    "What should management prioritize next month?",
]

st.write("Suggested questions:")
suggestion_cols = st.columns(len(SUGGESTED_QUESTIONS))
clicked_suggestion = None
for col, question_text in zip(suggestion_cols, SUGGESTED_QUESTIONS):
    if col.button(question_text):
        clicked_suggestion = question_text

st.divider()

# --- Render existing chat history ---
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.write(message["content"])
        if message["role"] == "assistant" and message.get("source") == "fallback":
            st.caption(f"⚠️ Rule-based fallback answer ({message.get('error', 'AI unavailable')})")

# --- Handle new input: either typed, or a suggested-question button click ---
typed_question = st.chat_input("Ask a question about your business data...")
question = typed_question or clicked_suggestion

if question:
    st.session_state.chat_history.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
        with st.spinner("Analyzing..."):
            result = ask_business_question(question)
        st.write(result["answer"])
        if result["source"] == "fallback":
            st.caption(f"⚠️ Rule-based fallback answer ({result['error']})")

    st.session_state.chat_history.append({
        "role": "assistant",
        "content": result["answer"],
        "source": result["source"],
        "error": result["error"],
    })