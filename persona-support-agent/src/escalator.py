"""
escalator.py
------------
Centralizes every rule that decides whether a conversation should be handed
off to a human agent, and builds the structured handoff summary.

Escalation triggers (all thresholds live in config.py so they're easy to tune)
  1. Low retrieval confidence  -> best chunk score < RETRIEVAL_CONFIDENCE_THRESHOLD
  2. No relevant chunks found  -> empty retrieval result
  3. Sensitive topic detected  -> keyword match (billing/legal/account/security)
  4. Repeated frustration      -> N consecutive "Frustrated User" turns
"""

import json
import re
from datetime import datetime, timezone

from src import config


def contains_sensitive_topic(user_message: str) -> bool:
    """Checks the message against config.SENSITIVE_KEYWORDS using
    word-boundary regex matching (NOT plain substring containment).

    Plain `in` checks produce false positives — e.g. "sue" matching inside
    "issue", or "legal" not mattering but "ssue" nonsense matching anyway.
    Word-boundary matching avoids this while still handling multi-word
    phrases like "duplicate charge" correctly.
    """
    text = user_message.lower()
    for keyword in config.SENSITIVE_KEYWORDS:
        # \w* after the keyword lets stems match inflected forms (e.g.
        # "dispute" matching "disputes"/"disputed") while the leading \b
        # still prevents mid-word false positives (e.g. "sue" inside "issue").
        pattern = r"\b" + re.escape(keyword) + r"\w*\b"
        if re.search(pattern, text):
            return True
    return False


def check_escalation(
    user_message: str,
    persona: str,
    context_chunks: list,
    consecutive_frustrated_turns: int = 0,
) -> dict:
    """
    Runs every escalation rule and returns a dict describing the outcome:
        {
          "escalate": bool,
          "reason": str | None,        # which rule fired
          "best_score": float,
        }
    The first rule that fires wins, but `reason` is informative so the UI /
    handoff summary can explain *why* a human is being looped in.
    """
    best_score = max((c["score"] for c in context_chunks), default=0.0)

    if contains_sensitive_topic(user_message):
        return {"escalate": True, "reason": "sensitive_topic", "best_score": best_score}

    if not context_chunks:
        return {"escalate": True, "reason": "no_relevant_documents", "best_score": best_score}

    if best_score < config.RETRIEVAL_CONFIDENCE_THRESHOLD:
        return {"escalate": True, "reason": "low_retrieval_confidence", "best_score": best_score}

    if (
        persona == "Frustrated User"
        and consecutive_frustrated_turns >= config.MAX_CONSECUTIVE_FRUSTRATED_TURNS
    ):
        return {"escalate": True, "reason": "repeated_frustration", "best_score": best_score}

    return {"escalate": False, "reason": None, "best_score": best_score}


def generate_handoff_summary(
    user_message: str,
    persona: str,
    context_chunks: list,
    conversation_history: list | None = None,
    attempted_steps: list | None = None,
    escalation_reason: str | None = None,
) -> dict:
    """
    Builds the structured JSON handoff report described in the assignment:
    persona, issue summary, conversation history, documents retrieved,
    attempted troubleshooting steps, and a recommended next action for the
    human responder.
    """
    reason_to_recommendation = {
        "sensitive_topic": (
            "Billing/legal/account-sensitive request detected — route to a "
            "specialist with authority to issue refunds or account changes."
        ),
        "no_relevant_documents": (
            "No knowledge-base article matched this query — verify whether "
            "this is a new/undocumented issue and consider adding a KB article."
        ),
        "low_retrieval_confidence": (
            "Best matching article was a weak match — confirm the precise "
            "issue with the customer before applying any suggested fix."
        ),
        "repeated_frustration": (
            "Customer has expressed frustration across multiple turns without "
            "resolution — prioritize and acknowledge proactively."
        ),
        None: "Review conversation and follow up with the customer.",
    }

    handoff = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "persona": persona,
        "escalation_reason": escalation_reason,
        "issue_summary": user_message[:280],
        "conversation_history": conversation_history or [],
        "retrieved_sources": [
            {"source": c["source"], "section": c.get("page_or_section"), "score": c["score"]}
            for c in context_chunks
        ],
        "best_confidence_score": max((c["score"] for c in context_chunks), default=0.0),
        "attempted_steps": attempted_steps or [],
        "recommended_action": reason_to_recommendation.get(
            escalation_reason, reason_to_recommendation[None]
        ),
    }
    return handoff


def generate_handoff_json(*args, **kwargs) -> str:
    """Convenience wrapper that returns the handoff summary as a JSON string."""
    return json.dumps(generate_handoff_summary(*args, **kwargs), indent=2)
