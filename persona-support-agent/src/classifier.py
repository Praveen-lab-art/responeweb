"""
classifier.py
-------------
Persona detection for incoming customer messages.

Strategy
~~~~~~~~
We use Gemini with a constrained `response_schema` so the model is forced to
return strict JSON: {persona, confidence, reasoning}. This is more reliable
than asking the model to "decide and explain in prose" because:
  1. The output is directly machine-parsable (no regex/markdown stripping).
  2. The `enum` constraint on `persona` makes it impossible for the model to
     return a class outside our three supported personas.
  3. `confidence` gives the escalation layer a second signal (in addition to
     retrieval similarity) for routing decisions.

A lightweight keyword-based fallback classifier is included so the rest of
the system (RAG, generation, escalation) can be developed and unit-tested
without burning API quota, and so the app keeps functioning if the
classification call fails after retries.
"""

import json
import time
import random

from google import genai
from google.genai import types

from src import config

SYSTEM_INSTRUCTION = (
    "You are an advanced classification engine for a customer support platform. "
    "Analyze the sentiment, vocabulary, and tone of an incoming support message and "
    "classify it into exactly one of three customer personas:\n"
    "1. 'Technical Expert': Uses jargon, mentions APIs, error codes, configs, logs, "
    "or asks for root-cause detail.\n"
    "2. 'Frustrated User': Uses emotional language, exclamation marks, repeated "
    "complaints, or expresses urgency/anger.\n"
    "3. 'Business Executive': Focuses on business impact, ROI, timelines, SLAs, or "
    "wants brief, outcome-oriented answers.\n\n"
    "If signals are mixed, choose the persona that dominates the message's tone. "
    "Provide your evaluation strictly in the requested JSON structure."
)

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "persona": {
            "type": "STRING",
            "enum": config.PERSONAS,
        },
        "confidence": {"type": "NUMBER"},
        "reasoning": {"type": "STRING"},
    },
    "required": ["persona", "confidence", "reasoning"],
}

# ---------------------------------------------------------------------------
# Retry wrapper (exponential backoff) — see README "Performance" notes.
# ---------------------------------------------------------------------------
def _call_with_backoff(func, *args, max_retries=5, **kwargs):
    last_err = None
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - we want to retry on any transient error
            last_err = exc
            if attempt == max_retries - 1:
                raise
            sleep_time = (2 ** attempt) + random.uniform(0, 1)
            time.sleep(sleep_time)
    raise last_err  # pragma: no cover


def _keyword_fallback_classifier(user_message: str) -> dict:
    """A deterministic, offline fallback used only if the LLM call fails.

    This is intentionally simple: it exists purely as a safety net, NOT as
    the primary classification strategy.
    """
    text = user_message.lower()

    frustration_signals = ["!", "nothing works", "still not", "again", "ridiculous",
                            "unacceptable", "hours", "fed up", "frustrat", "angry",
                            "demand", "immediately"]
    technical_signals = ["api", "endpoint", "401", "403", "500", "token", "config",
                          "log", "stack trace", "json", "header", "sdk", "database",
                          "webhook", "ssl", "oauth"]
    executive_signals = ["roi", "timeline", "business impact", "operations", "sla",
                          "stakeholder", "revenue", "downtime cost", "executive",
                          "uptime"]

    scores = {
        "Frustrated User": sum(s in text for s in frustration_signals),
        "Technical Expert": sum(s in text for s in technical_signals),
        "Business Executive": sum(s in text for s in executive_signals),
    }

    persona = max(scores, key=scores.get)
    if scores[persona] == 0:
        persona = "Business Executive"  # neutral/brief messages default here

    return {
        "persona": persona,
        "confidence": 0.4,  # deliberately low to signal this was a fallback
        "reasoning": "Fallback keyword-based classification (LLM call unavailable).",
    }


def classify_customer_persona(user_message: str) -> dict:
    """
    Analyzes the user's message and classifies it into one of the three
    target personas using Gemini structured JSON output.

    Returns
    -------
    dict with keys: persona, confidence, reasoning
    """
    try:
        client = genai.Client(api_key=config.GEMINI_API_KEY)

        def _do_call():
            return client.models.generate_content(
                model=config.GENERATION_MODEL,
                contents=user_message,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    response_schema=RESPONSE_SCHEMA,
                    temperature=0.1,
                ),
            )

        response = _call_with_backoff(_do_call)
        result = json.loads(response.text)

        # Defensive normalization in case the model returns a confidence > 1
        result["confidence"] = max(0.0, min(1.0, float(result.get("confidence", 0.5))))
        return result

    except Exception:
        # Network / API key / quota issues should never crash the whole app —
        # degrade gracefully to the keyword fallback instead.
        return _keyword_fallback_classifier(user_message)


if __name__ == "__main__":
    test_msg = (
        "Our production API key stopped working with a 401 Unauthorized error. "
        "Check our logs immediately."
    )
    print(json.dumps(classify_customer_persona(test_msg), indent=2))
