"""
ingest.py
---------
Run this ONCE (and again only when /data changes) to build the persistent
ChromaDB index:

    python ingest.py

Per the project's performance guidance, embeddings should be generated and
saved locally ahead of time — the chat app (app.py / cli.py) only ever reads
from the persistent ./chroma_db folder at runtime, it never re-embeds the
whole knowledge base on every turn.
"""

from src.rag_pipeline import LocalRAGPipeline
from src import config


def main():
    print(f"Reading knowledge base from: {config.DATA_DIR}")
    print(f"Writing vector index to:     {config.CHROMA_DB_DIR}\n")

    pipeline = LocalRAGPipeline()
    summary = pipeline.ingest_directory()

    total = sum(summary.values())
    print(f"\nDone. Indexed {len(summary)} documents into {total} chunks.")


if __name__ == "__main__":
    main()
