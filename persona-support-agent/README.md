# Persona-Adaptive Customer Support Agent

An AI support agent that detects a customer's communication persona
(**Technical Expert**, **Frustrated User**, or **Business Executive**),
retrieves grounded answers from a local knowledge base using RAG, adapts its
tone to match the detected persona, and escalates to a human agent with a
structured handoff summary when it isn't confident enough to answer safely.

## 1. Project Overview

Customer support teams handle very different audiences with the same
knowledge base: an engineer debugging a 401 error, a stressed-out user who's
been locked out for an hour, and an executive who just wants a timeline.
This project demonstrates that a single retrieval-grounded LLM pipeline can
serve all three audiences appropriately — provided the persona is detected
explicitly, the answer is grounded in real documentation (not hallucinated),
and the system knows when to step aside for a human.

Core workflow:

```
User Message
     │
     ▼
Persona Classifier (Gemini, structured JSON output)
     │
     ▼
Vector DB (ChromaDB) — cosine similarity search over chunked KB
     │
     ▼
Retrieval Quality Check ──────────────┐
     │ sufficient confidence          │ low confidence / sensitive topic /
     ▼                                │ repeated frustration
Persona-Adaptive Generator            ▼
     │                          Escalate to Human
     ▼                                │
Response shown to user                ▼
                              Generate Handoff JSON
```

## 2. Tech Stack

| Component        | Choice                              | Version (pinned in requirements.txt) |
|-------------------|--------------------------------------|----------------------------------------|
| Language          | Python                              | 3.11+ |
| LLM               | Google Gemini (`gemini-2.5-flash-preview-09-2025`) | via `google-genai` >=0.1.0 |
| Embeddings        | Gemini `text-embedding-004`          | via `google-genai` >=0.1.0 |
| Vector DB         | ChromaDB (persistent, local)         | >=0.4.0 |
| Chunking          | LangChain `RecursiveCharacterTextSplitter` | `langchain-text-splitters` >=0.0.1 |
| PDF parsing       | `pypdf`                              | >=3.0.0 |
| Web UI            | Streamlit                            | >=1.30.0 |
| CLI               | stdlib                               | — |
| Secrets           | `python-dotenv`                      | >=1.0.0 |

## 3. Architecture

```
persona-support-agent/
├── data/                     # 17 knowledge-base docs (16 .md/.txt + 1 .pdf)
├── src/
│   ├── config.py             # models, paths, escalation thresholds
│   ├── classifier.py         # persona detection (Gemini structured JSON)
│   ├── rag_pipeline.py       # ingestion, chunking, embeddings, retrieval
│   ├── generator.py          # persona prompt compiler + LLM call
│   └── escalator.py          # escalation rules + handoff JSON builder
├── ingest.py                 # one-time / on-change script to build the index
├── app.py                    # Streamlit chat UI
├── cli.py                    # command-line chat UI
├── requirements.txt
├── .env.example
└── chroma_db/                # persistent vector index (generated, gitignored)
```

Each module has one job: `rag_pipeline` only retrieves, `escalator` only
decides whether a human should take over, and `generator` only writes the
final reply once `escalator` has cleared it. `app.py`/`cli.py` simply wire
the three together and render state (detected persona, retrieved sources,
escalation status) to the user, as required by the assignment.

## 4. Persona Detection Strategy

**Method:** Gemini is called with a `response_schema` that constrains the
output to `{persona: enum[...], confidence: number, reasoning: string}`.
Using a JSON schema instead of free-form prompting means the classifier
*cannot* return a persona outside the three supported classes, and the
result is directly parseable without brittle text parsing.

**Prompt design:** the system instruction gives the model one or two
concrete signals per persona (jargon/APIs → Technical Expert; emotional
language/urgency → Frustrated User; ROI/timeline/brevity → Business
Executive) and explicitly asks it to pick the persona that *dominates* the
message when signals are mixed.

**Rules / fallback:** a deterministic keyword-scoring fallback
(`classifier._keyword_fallback_classifier`) takes over automatically if the
Gemini call fails after retries (network issue, quota, bad key), so the rest
of the pipeline keeps working in a degraded mode rather than crashing. It is
intentionally not the primary strategy — it only exists as a safety net and
returns a low confidence score (0.4) so the rest of the system can flag that
classification was degraded.

## 5. RAG Pipeline Design

- **Ingestion:** `.txt`/`.md` files are read whole; `.pdf` files are parsed
  page-by-page with `pypdf` so each resulting chunk can be tagged with an
  accurate page number in its metadata (`{source, page_or_section,
  chunk_index}`).
- **Chunking:** `RecursiveCharacterTextSplitter`, chunk size **500**
  characters, overlap **50** characters, splitting on `\n\n` → `\n` → `" "`
  → `""` in that order — this keeps paragraphs/sentences intact wherever
  possible and prevents a step-by-step instruction or API parameter from
  being severed across a chunk boundary.
- **Embedding model:** Gemini `text-embedding-004`, used identically for
  both document chunks at ingestion time and the user's query at retrieval
  time (embeddings from different models are not comparable, so this
  symmetry matters).
- **Vector database:** ChromaDB `PersistentClient`, writing to `./chroma_db`
  so the index survives restarts and is **not** rebuilt on every chat turn
  — `ingest.py` is a standalone script run once (or after editing `/data`).
- **Retrieval:** top-`k=3` nearest neighbors per query, with each result's
  raw distance converted into an intuitive 0–1 similarity-style score that
  the escalation layer and the UI both use.

## 6. Persona-Adaptive Generation

Once retrieval clears the confidence check, `generator.py` builds one of
three system prompts (`PERSONA_INSTRUCTIONS` in that file) and injects the
retrieved chunks as `FACTUAL CONTEXT DOCUMENTS`, with an explicit instruction
to answer only from that context:

- **Technical Expert** — root-cause framing, exact parameter/config names,
  code blocks where the source material has them.
- **Frustrated User** — one short empathetic line, then plain-language
  numbered/bulleted steps, no jargon.
- **Business Executive** — direct answer first, business impact, an
  estimated timeline if the source supports one, otherwise minimal detail.

## 7. Escalation Logic

All thresholds live in `src/config.py` so they're easy to tune without
touching application logic:

| Trigger | Rule | Config value |
|---|---|---|
| Low retrieval confidence | best chunk similarity score below threshold | `RETRIEVAL_CONFIDENCE_THRESHOLD = 0.45` |
| No relevant documents | retrieval returns zero chunks | — |
| Sensitive topic | word-boundary keyword match (billing/refund/legal/GDPR/etc.) | `SENSITIVE_KEYWORDS` list |
| Repeated frustration | N consecutive "Frustrated User" turns in the same session | `MAX_CONSECUTIVE_FRUSTRATED_TURNS = 3` |

The first rule that fires "wins" and is recorded as `escalation_reason` so
the handoff JSON can explain *why* a human is being looped in, e.g.:

```json
{
  "timestamp": "2026-06-19T07:00:00+00:00",
  "persona": "Frustrated User",
  "escalation_reason": "sensitive_topic",
  "issue_summary": "My billing statement has unexpected duplicate charges...",
  "conversation_history": [...],
  "retrieved_sources": [
    {"source": "02_billing_policy.txt", "section": "full_document", "score": 0.71}
  ],
  "best_confidence_score": 0.71,
  "attempted_steps": [],
  "recommended_action": "Billing/legal/account-sensitive request detected — route to a specialist with authority to issue refunds or account changes."
}
```

Note the sensitive-keyword check uses **word-boundary regex matching**, not
plain substring containment — an earlier version of this matched "sue"
inside the word "issue," which would have caused false-positive escalations.
This was caught during testing (see Known Limitations) and fixed.

## 8. Setup Instructions

```bash
# 1. Clone and enter the repo
git clone <your-repo-url>
cd persona-support-agent

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure your API key
cp .env.example .env
# then edit .env and paste your real Gemini API key

# 5. Build the vector index (run once, and again whenever /data changes)
python ingest.py

# 6. Run the app
streamlit run app.py     # Web UI
# — or —
python cli.py            # Command-line UI
```

## 9. Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GEMINI_API_KEY` | Yes | Your Google Gemini API key, used for both the generation model and the embedding model. Get one at https://aistudio.google.com/apikey. Never commit this — `.env` is gitignored; only `.env.example` (a template with no real key) is committed. |

## 10. Example Queries

1. `"Where is the guide to clear cookies? It's been an hour and nothing is loading on your interface!"` → **Frustrated User** — empathetic opener + simple numbered steps.
2. `"What are the header parameter requirements for your bearer token auth implementation?"` → **Technical Expert** — exact header format and error-code breakdown from the API auth guide.
3. `"Our operational uptime is decreasing. We need a timeline of when billing disputes are resolved."` → **Business Executive** tone, but also matches the sensitive-topic keyword "dispute" → **escalates** with a handoff JSON.
4. `"I'm experiencing an issue with your database integration that's causing internal errors."` → **Technical Expert** — pulls the database connection-error troubleshooting steps.
5. `"My billing statement has unexpected duplicate charges. I demand an immediate refund!"` → **Frustrated User** + sensitive topic → **escalates** rather than promising a refund.

## 11. Known Limitations & Future Improvements

- **No automated evaluation harness.** Persona classification and retrieval
  quality were validated manually against the example queries above and a
  handful of escalation-rule unit tests; a proper eval set with labeled
  examples would catch regressions more rigorously.
- **Single-turn retrieval.** Each turn's retrieval is independent of prior
  turns — a true multi-turn system would condense recent conversation
  history into the retrieval query (e.g. resolving "it" to the specific
  product mentioned two messages earlier).
- **Sentiment is a single classifier confidence, not a dedicated sentiment
  model.** A more advanced version could run a separate sentiment/escalation
  score per turn and track its trend over the conversation, rather than only
  counting consecutive "Frustrated User" persona labels.
- **Distance → similarity conversion is an approximation.** ChromaDB's
  default distance space is squared L2; the `1 - distance/2` conversion used
  in `rag_pipeline.py` is a reasonable monotonic proxy for cosine similarity
  on normalized embeddings, but a production system should configure
  ChromaDB's collection explicitly with `space="cosine"` and use the native
  cosine distance for an exact score.
- **No conversation persistence across sessions.** History lives only in
  Streamlit `session_state` / the CLI's in-memory list for the current run;
  a production deployment would persist conversations (e.g. SQLite/Postgres)
  so a human agent picking up an escalation can see the full prior history.
- **Keyword-based sensitive-topic detection is rule-based, not semantic.** It
  will miss paraphrased sensitive requests that don't use any listed
  keyword. Combining it with the classifier's own reasoning field (or a
  dedicated sensitivity classifier) would catch more cases.

## 12. Bonus Features Implemented

- Exponential backoff with jitter on every Gemini API call (classification,
  embedding, and generation).
- Graceful degradation: persona classification falls back to a deterministic
  keyword classifier if the LLM call fails, rather than crashing the app.
- Multi-turn "repeated frustration" escalation trigger based on consecutive
  persona labels within a session.
- Configurable escalation thresholds centralized in a single `config.py`.
- Both a CLI (minimum requirement) and a Streamlit web UI (bonus) are
  included and share the exact same backend modules.
