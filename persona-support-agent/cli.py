"""
cli.py
------
Minimum-required interactive command-line chatbot. Run with:

    python cli.py

Type 'exit' or 'quit' to end the session.
"""

import json

from src.classifier import classify_customer_persona
from src.rag_pipeline import LocalRAGPipeline
from src.escalator import check_escalation, generate_handoff_summary
from src.generator import generate_adaptive_response


def main():
    print("=" * 70)
    print(" Persona-Adaptive Customer Support Agent (CLI)")
    print(" Type 'exit' to quit.")
    print("=" * 70)

    pipeline = LocalRAGPipeline()
    conversation_history = []
    consecutive_frustrated_turns = 0

    while True:
        user_message = input("\nYou: ").strip()
        if not user_message:
            continue
        if user_message.lower() in {"exit", "quit"}:
            print("Agent: Goodbye! 👋")
            break

        # 1. Persona classification
        persona_result = classify_customer_persona(user_message)
        persona = persona_result["persona"]
        print(f"\n[Detected Persona: {persona} | confidence={persona_result['confidence']:.2f}]")
        print(f"[Reasoning: {persona_result['reasoning']}]")

        if persona == "Frustrated User":
            consecutive_frustrated_turns += 1
        else:
            consecutive_frustrated_turns = 0

        # 2. Retrieval
        context_chunks = pipeline.retrieve_context(user_message)
        if context_chunks:
            print("[Retrieved sources: " +
                  ", ".join(f"{c['source']} ({c['score']:.2f})" for c in context_chunks) + "]")
        else:
            print("[Retrieved sources: none]")

        # 3. Escalation check
        decision = check_escalation(
            user_message, persona, context_chunks, consecutive_frustrated_turns
        )

        conversation_history.append({"role": "user", "message": user_message, "persona": persona})

        if decision["escalate"]:
            handoff = generate_handoff_summary(
                user_message, persona, context_chunks,
                conversation_history=conversation_history,
                escalation_reason=decision["reason"],
            )
            print(f"\n[ESCALATED -> reason: {decision['reason']}]")
            print("Agent: I'm connecting you with a human support specialist who can "
                  "best help with this. Here's the handoff summary they'll receive:\n")
            print(json.dumps(handoff, indent=2))
            conversation_history.append({"role": "agent", "message": "[ESCALATED]"})
            continue

        # 4. Generate adaptive response
        response_text = generate_adaptive_response(user_message, persona, context_chunks)
        print(f"\nAgent: {response_text}")
        conversation_history.append({"role": "agent", "message": response_text})


if __name__ == "__main__":
    main()
