"""
config.py
---------
Centralized configuration for the Persona-Adaptive Customer Support Agent.
Keeping these values in one place makes it easy to tune behavior (e.g. the
escalation confidence threshold) without hunting through application code.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CHROMA_DB_DIR = str(BASE_DIR / "chroma_db")
COLLECTION_NAME = "support_kb"

# ---------------------------------------------------------------------------
# API / Model configuration
# ---------------------------------------------------------------------------
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Generation model used for classification and the final adaptive response.
GENERATION_MODEL = "gemini-2.5-flash-preview-09-2025"

# Embedding model used for both document chunks and incoming queries.
# Using the SAME model for both sides of the similarity search is required —
# embeddings from different models are not comparable.
EMBEDDING_MODEL = "text-embedding-004"

# ---------------------------------------------------------------------------
# Chunking configuration
# ---------------------------------------------------------------------------
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

# ---------------------------------------------------------------------------
# Retrieval configuration
# ---------------------------------------------------------------------------
TOP_K = 3

# ---------------------------------------------------------------------------
# Escalation thresholds (all configurable per the assignment spec)
# ---------------------------------------------------------------------------
# Cosine similarity below this value on the BEST retrieved chunk means we
# don't trust the knowledge base to answer accurately.
RETRIEVAL_CONFIDENCE_THRESHOLD = 0.45

# Persona-classifier confidence below this value is treated as "uncertain".
PERSONA_CONFIDENCE_THRESHOLD = 0.5

# Number of consecutive "Frustrated User" turns from the same customer
# before we escalate regardless of retrieval confidence.
MAX_CONSECUTIVE_FRUSTRATED_TURNS = 3

# Keyword triggers for sensitive topics that should always be routed to a
# human (billing disputes, legal threats, account/security changes).
SENSITIVE_KEYWORDS = [
    "refund", "chargeback", "dispute", "lawsuit", "legal", "sue",
    "cancel my account", "delete my account", "unauthorized charge",
    "fraud", "duplicate charge", "billing error", "compliance",
    "gdpr", "data breach", "lawyer", "attorney", "subpoena",
]

# ---------------------------------------------------------------------------
# Persona definitions
# ---------------------------------------------------------------------------
PERSONAS = ["Technical Expert", "Frustrated User", "Business Executive"]
