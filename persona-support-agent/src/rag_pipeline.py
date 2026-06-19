"""
rag_pipeline.py
---------------
Retrieval-Augmented Generation pipeline: ingestion, chunking, embedding,
vector storage (ChromaDB), and similarity-based retrieval.

Pipeline stages
~~~~~~~~~~~~~~~
1. Document Ingestion & Parsing  -> _load_txt_or_md / _load_pdf
2. Strategic Document Chunking   -> RecursiveCharacterTextSplitter
3. Vector Embedding Generation   -> Gemini `text-embedding-004`
4. Vector Database Storage       -> ChromaDB (PersistentClient)
5. Semantic Similarity Search    -> collection.query() (cosine distance)
"""

import os
import time
import random
from pathlib import Path

import chromadb
from google import genai
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src import config


def _call_with_backoff(func, *args, max_retries=5, **kwargs):
    """Exponential backoff wrapper, reused across all Gemini API calls."""
    last_err = None
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt == max_retries - 1:
                raise
            sleep_time = (2 ** attempt) + random.uniform(0, 1)
            time.sleep(sleep_time)
    raise last_err  # pragma: no cover


class LocalRAGPipeline:
    """Wraps ChromaDB + Gemini embeddings into a single retrieval interface."""

    def __init__(self, db_dir: str = config.CHROMA_DB_DIR):
        self.client = genai.Client(api_key=config.GEMINI_API_KEY)
        self.chroma_client = chromadb.PersistentClient(path=db_dir)
        self.collection = self.chroma_client.get_or_create_collection(
            name=config.COLLECTION_NAME
        )
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            separators=["\n\n", "\n", " ", ""],
        )

    # ------------------------------------------------------------------
    # Embedding helper
    # ------------------------------------------------------------------
    def get_embedding(self, text: str) -> list:
        """Calls Gemini's text-embedding-004 model for a single text block."""

        def _do_call():
            return self.client.models.embed_content(
                model=config.EMBEDDING_MODEL,
                contents=text,
            )

        response = _call_with_backoff(_do_call)
        return response.embeddings[0].values

    # ------------------------------------------------------------------
    # Document parsing
    # ------------------------------------------------------------------
    @staticmethod
    def _load_txt_or_md(path: Path) -> list:
        """Returns a list of (text, page_label) tuples — one entry for .txt/.md."""
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        return [(text, "full_document")]

    @staticmethod
    def _load_pdf(path: Path) -> list:
        """Returns a list of (text, page_label) tuples, one per PDF page.

        Keeping text per-page (rather than concatenating the whole PDF) lets
        us attach an accurate page-number to each chunk's metadata.
        """
        reader = PdfReader(str(path))
        pages = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages.append((page_text, f"page_{i + 1}"))
        return pages

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------
    def ingest_document(self, doc_path: Path):
        """Parses, chunks, embeds, and stores a single document."""
        suffix = doc_path.suffix.lower()
        if suffix in (".txt", ".md"):
            sections = self._load_txt_or_md(doc_path)
        elif suffix == ".pdf":
            sections = self._load_pdf(doc_path)
        else:
            print(f"Skipping unsupported file type: {doc_path.name}")
            return 0

        doc_name = doc_path.name
        total_chunks = 0

        for section_text, page_label in sections:
            chunks = self.splitter.split_text(section_text)
            for idx, chunk in enumerate(chunks):
                if not chunk.strip():
                    continue
                embedding = self.get_embedding(chunk)
                chunk_id = f"{doc_name}_{page_label}_chunk_{idx}"

                self.collection.upsert(
                    ids=[chunk_id],
                    embeddings=[embedding],
                    metadatas=[{
                        "source": doc_name,
                        "page_or_section": page_label,
                        "chunk_index": idx,
                    }],
                    documents=[chunk],
                )
                total_chunks += 1

        return total_chunks

    def ingest_directory(self, data_dir: Path = config.DATA_DIR):
        """Ingests every supported file inside the knowledge-base directory."""
        data_dir = Path(data_dir)
        summary = {}
        for path in sorted(data_dir.iterdir()):
            if path.is_file() and path.suffix.lower() in (".txt", ".md", ".pdf"):
                n_chunks = self.ingest_document(path)
                summary[path.name] = n_chunks
                print(f"Ingested {path.name}: {n_chunks} chunks")
        return summary

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------
    def retrieve_context(self, query: str, top_k: int = config.TOP_K) -> list:
        """Embeds the query and performs a cosine-similarity nearest-neighbor
        search against the indexed knowledge base.

        Returns a list of dicts: {text, source, page_or_section, score}
        where `score` is a similarity value in roughly [0, 1] — higher is
        more relevant (ChromaDB returns squared-L2 distance by default for
        normalized embeddings, which we convert into a similarity-like score
        so the rest of the system has a single, intuitive "confidence" axis).
        """
        if self.collection.count() == 0:
            return []

        query_vector = self.get_embedding(query)

        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=min(top_k, self.collection.count()),
        )

        retrieved_items = []
        if results and results.get("documents") and results["documents"][0]:
            for i in range(len(results["documents"][0])):
                distance = results["distances"][0][i] if results.get("distances") else 0.0
                # Convert distance -> a 0..1 "confidence" style similarity score.
                # (Chroma's default space is L2; for normalized vectors this is
                # a reasonable monotonic proxy for cosine similarity.)
                score = max(0.0, 1.0 - (distance / 2.0))
                retrieved_items.append({
                    "text": results["documents"][0][i],
                    "source": results["metadatas"][0][i]["source"],
                    "page_or_section": results["metadatas"][0][i]["page_or_section"],
                    "score": round(score, 4),
                })
        return retrieved_items
