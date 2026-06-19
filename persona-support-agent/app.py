"""
app.py
------
Streamlit web UI for the Persona-Adaptive Customer Support Agent.

Run with:
    streamlit run app.py

Displays, per the assignment spec: the user message, detected persona,
retrieved sources, generated response, and escalation status.
"""

import json
import streamlit as st

from src.classifier import classify_customer_persona
from src.rag_pipeline import LocalRAGPipeline
from src.escalator import check_escalation, generate_handoff_summary
from src.generator import generate_adaptive_response
from src import config

st.set_page_config(page_title="Persona-Adaptive Support Agent", page_icon="🎧", layout="wide")


@st.cache_resource(show_spinner=False)
def get_pipeline():
    return LocalRAGPipeline()


def init_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []  # list of {role, content, meta}
    if "consecutive_frustrated_turns" not in st.session_state:
        st.session_state.consecutive_frustrated_turns = 0


def render_persona_badge(persona: str):
    colors = {
        "Technical Expert": "#2563eb",
        "Frustrated User": "#dc2626",
        "Business Executive": "#15803d",
    }
    color = colors.get(persona, "#6b7280")
    st.markdown(
        f"<span style='background:{color}1a;color:{color};padding:3px 10px;"
        f"border-radius:12px;font-size:0.8rem;font-weight:600;'>{persona}</span>",
        unsafe_allow_html=True,
    )


def main():
    init_state()

    st.title("🎧 Persona-Adaptive Customer Support Agent")
    st.caption(
        "Detects customer persona → retrieves grounded knowledge-base context → "
        "adapts tone → escalates to a human when confidence is low or the topic is sensitive."
    )

    with st.sidebar:
        st.subheader("⚙️ Configuration")
        st.write(f"**Generation model:** `{config.GENERATION_MODEL}`")
        st.write(f"**Embedding model:** `{config.EMBEDDING_MODEL}`")
        st.write(f"**Retrieval confidence threshold:** `{config.RETRIEVAL_CONFIDENCE_THRESHOLD}`")
        st.write(f"**Max consecutive frustrated turns:** `{config.MAX_CONSECUTIVE_FRUSTRATED_TURNS}`")
        st.divider()
        if not config.GEMINI_API_KEY:
            st.error("GEMINI_API_KEY is not set. Add it to your .env file.")
        st.write("Run `python ingest.py` once before chatting to build the vector index.")
        if st.button("🔄 Reset conversation"):
            st.session_state.messages = []
            st.session_state.consecutive_frustrated_turns = 0
            st.rerun()

    pipeline = get_pipeline()

    # Render chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg["role"] == "user" and msg.get("persona"):
                render_persona_badge(msg["persona"])
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander("📚 Retrieved sources"):
                    for s in msg["sources"]:
                        st.write(f"- **{s['source']}** ({s.get('page_or_section')}) "
                                 f"— similarity: {s['score']:.2f}")
            if msg.get("handoff"):
                with st.expander("🧾 Human handoff summary (JSON)"):
                    st.code(json.dumps(msg["handoff"], indent=2), language="json")

    user_message = st.chat_input("Describe your issue...")
    if not user_message:
        return

    st.session_state.messages.append({"role": "user", "content": user_message})

    with st.chat_message("user"):
        st.markdown(user_message)

    with st.chat_message("assistant"):
        with st.spinner("Classifying persona..."):
            persona_result = classify_customer_persona(user_message)
        persona = persona_result["persona"]
        render_persona_badge(persona)
        st.caption(f"Confidence: {persona_result['confidence']:.2f} — {persona_result['reasoning']}")

        if persona == "Frustrated User":
            st.session_state.consecutive_frustrated_turns += 1
        else:
            st.session_state.consecutive_frustrated_turns = 0

        with st.spinner("Searching knowledge base..."):
            context_chunks = pipeline.retrieve_context(user_message)

        decision = check_escalation(
            user_message, persona, context_chunks,
            st.session_state.consecutive_frustrated_turns,
        )

        if decision["escalate"]:
            handoff = generate_handoff_summary(
                user_message, persona, context_chunks,
                conversation_history=[
                    {"role": m["role"], "message": m["content"]}
                    for m in st.session_state.messages
                ],
                escalation_reason=decision["reason"],
            )
            reply = (
                "🔴 **Escalated to a human specialist.** I want to make sure this is "
                "handled correctly, so I'm looping in a member of our support team "
                f"who will follow up shortly. *(Reason: {decision['reason'].replace('_', ' ')})*"
            )
            st.markdown(reply)
            with st.expander("🧾 Human handoff summary (JSON)"):
                st.code(json.dumps(handoff, indent=2), language="json")

            st.session_state.messages.append({
                "role": "assistant",
                "content": reply,
                "persona": persona,
                "sources": context_chunks,
                "handoff": handoff,
            })
        else:
            with st.spinner("Generating response..."):
                response_text = generate_adaptive_response(user_message, persona, context_chunks)
            st.markdown(response_text)
            with st.expander("📚 Retrieved sources"):
                for s in context_chunks:
                    st.write(f"- **{s['source']}** ({s.get('page_or_section')}) "
                             f"— similarity: {s['score']:.2f}")

            st.session_state.messages.append({
                "role": "assistant",
                "content": response_text,
                "persona": persona,
                "sources": context_chunks,
                "handoff": None,
            })


if __name__ == "__main__":
    main()
