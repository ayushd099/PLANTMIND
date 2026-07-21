"""
Retrieval service for the Expert Copilot.

WHY TF-IDF INSTEAD OF LANGCHAIN + FAISS + SENTENCE-TRANSFORMERS:
The original design used LangChain + FAISS + sentence-transformers, which pulls in
langchain-core with narrow, mutually-incompatible version pins across langchain,
langchain-community and langchain-google-genai, plus a full torch/transformers
runtime for embeddings. On Windows + Python 3.11 this reliably produced
`ResolutionImpossible` errors during `pip install`.

This module gets the same end-user behaviour (grounded, cited answers, "I don't
know" when nothing relevant exists) using only scikit-learn's TF-IDF vectorizer +
cosine similarity. For a hackathon-scale corpus (tens to a few hundred documents)
this retrieves just as reliably as dense embeddings for keyword-bearing industrial
text (equipment tags, SOP terms, regulation codes) and installs in seconds with
zero cross-package version conflicts.

Pipeline:
  TF-IDF vectorize corpus -> cosine similarity top-k -> strictly-grounded
  Gemini prompt (via google-generativeai directly) -> cited answer.
"""
import logging
import pickle
from pathlib import Path
from typing import List, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import settings
from app.services import gemini_client

logger = logging.getLogger(__name__)

INDEX_FILE_NAME = "tfidf_corpus.pkl"

# Cosine similarity on TF-IDF vectors runs lower than dense-embedding similarity,
# so the "trust this hit" threshold is correspondingly lower.
MIN_RELEVANCE_SCORE = 0.08


class _CorpusStore:
    """
    Holds every indexed chunk in memory plus a fitted TF-IDF vectorizer/matrix,
    and persists the raw chunk list to disk so it survives a server restart
    (the vectorizer/matrix are cheap to refit from the chunk list on load).
    """

    def __init__(self):
        self.chunks: List[dict] = []  # {document_id, filename, chunk_index, content}
        self.vectorizer: TfidfVectorizer | None = None
        self.matrix = None  # scipy sparse matrix, shape (n_chunks, n_features)

    # -- persistence --------------------------------------------------------
    def _index_path(self) -> Path:
        return settings.index_path / INDEX_FILE_NAME

    def load(self):
        path = self._index_path()
        if not path.exists():
            return
        try:
            with open(path, "rb") as f:
                data = pickle.load(f)
            self.chunks = data.get("chunks", [])
            self._refit()
            logger.info("Loaded %d indexed chunks from disk", len(self.chunks))
        except Exception as exc:
            logger.warning("Could not load existing index (%s) - starting fresh", exc)
            self.chunks = []

    def save(self):
        path = self._index_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump({"chunks": self.chunks}, f)

    # -- indexing -------------------------------------------------------------
    def _refit(self):
        """Rebuilds the TF-IDF matrix from the current chunk list."""
        if not self.chunks:
            self.vectorizer = None
            self.matrix = None
            return
        texts = [c["content"] for c in self.chunks]
        # min_df=1 so a brand-new small demo corpus still produces a usable vocabulary.
        self.vectorizer = TfidfVectorizer(
            max_features=30000, stop_words="english", ngram_range=(1, 2), min_df=1,
        )
        self.matrix = self.vectorizer.fit_transform(texts)

    def add(self, document_id: str, filename: str, chunks: List[str]) -> List[int]:
        start = len(self.chunks)
        ids = []
        for i, text in enumerate(chunks):
            self.chunks.append({
                "document_id": document_id,
                "filename": filename,
                "chunk_index": i,
                "content": text,
            })
            ids.append(start + i)
        self._refit()
        self.save()
        return ids

    def remove_document(self, document_id: str):
        before = len(self.chunks)
        self.chunks = [c for c in self.chunks if c["document_id"] != document_id]
        if len(self.chunks) != before:
            self._refit()
            self.save()

    # -- search -----------------------------------------------------------
    def search(self, query: str, k: int) -> List[Tuple[dict, float]]:
        if not self.chunks or self.vectorizer is None:
            return []
        q_vec = self.vectorizer.transform([query])
        sims = cosine_similarity(q_vec, self.matrix)[0]
        top_idx = np.argsort(sims)[::-1][:k]
        return [(self.chunks[i], float(sims[i])) for i in top_idx if sims[i] > 0]


_store: _CorpusStore | None = None


def _get_store() -> _CorpusStore:
    global _store
    if _store is None:
        _store = _CorpusStore()
        _store.load()
    return _store


def index_document_chunks(document_id: str, filename: str, chunks: List[str]) -> List[int]:
    """Adds a document's chunks to the corpus and rebuilds the TF-IDF index."""
    store = _get_store()
    ids = store.add(document_id, filename, chunks)
    logger.info("Indexed %d chunks for document %s (%s)", len(chunks), filename, document_id)
    return ids


def remove_document_chunks(document_id: str):
    """Removes a document's chunks from the corpus (used on document delete)."""
    _get_store().remove_document(document_id)


def retrieve(question: str, k: int = None) -> List[Tuple[dict, float]]:
    """Returns [(chunk_dict, similarity_score), ...] sorted best-first."""
    k = k or settings.TOP_K_RESULTS
    return _get_store().search(question, k)


GROUNDED_PROMPT_TEMPLATE = """You are the Expert Knowledge Copilot for an industrial plant's document intelligence platform.

STRICT RULES:
1. Answer ONLY using the CONTEXT below. Do not use outside knowledge.
2. If the context does not contain the answer, say clearly: "I couldn't find this in the uploaded documents."
3. Never invent equipment names, numbers, dates, or facts not present in the context.
4. Keep the answer concise (3-6 sentences), operational, and specific.
5. Where you use a fact, reference it using the tag shown in brackets, e.g. [Source 1].

CONTEXT:
{context}

QUESTION:
{question}

ANSWER:"""


def _build_context_block(hits: List[Tuple[dict, float]]) -> str:
    blocks = []
    for i, (chunk, score) in enumerate(hits, start=1):
        blocks.append(f"[Source {i}] (from {chunk['filename']})\n{chunk['content']}")
    return "\n\n".join(blocks)


def answer_question(question: str, k: int = None) -> dict:
    """
    Full retrieval + generation pipeline. Returns a dict matching the ChatResponse
    shape (see schemas.chat) minus session_id, which the API layer attaches.
    """
    hits = retrieve(question, k=k)
    relevant_hits = [(c, s) for c, s in hits if s >= MIN_RELEVANCE_SCORE]

    if not relevant_hits:
        return {
            "answer": (
                "I couldn't find this in the uploaded documents. Try rephrasing the question, "
                "or upload a document that covers this topic."
            ),
            "citations": [],
            "confidence": 0.0,
            "grounded": False,
        }

    context_block = _build_context_block(relevant_hits)
    prompt = GROUNDED_PROMPT_TEMPLATE.format(context=context_block, question=question)

    try:
        answer_text = gemini_client.generate_text(prompt, temperature=0.15, max_output_tokens=500)
    except RuntimeError:
        # No Gemini key configured -- degrade gracefully to an extractive answer
        # so the copilot still works end-to-end without any external API.
        answer_text = _extractive_fallback_answer(relevant_hits)

    citations = [
        {
            "document_id": chunk["document_id"],
            "filename": chunk["filename"],
            "chunk_index": chunk["chunk_index"],
            "snippet": chunk["content"][:280],
            "relevance_score": round(float(score), 3),
        }
        for chunk, score in relevant_hits
    ]
    avg_confidence = sum(s for _, s in relevant_hits) / len(relevant_hits)

    return {
        "answer": answer_text,
        "citations": citations,
        "confidence": round(float(avg_confidence), 3),
        "grounded": True,
    }


def _extractive_fallback_answer(hits: List[Tuple[dict, float]]) -> str:
    """
    Used only when GEMINI_API_KEY isn't configured. Returns the single most
    relevant chunk verbatim with a clear disclaimer, so the feature is still
    usable (and still never hallucinates) without any external API call.
    """
    best_chunk, _ = hits[0]
    return (
        "[No GEMINI_API_KEY configured -- showing the most relevant excerpt instead of an "
        "AI-generated answer]\n\n" + best_chunk["content"][:600]
    )


def index_stats() -> dict:
    store = _get_store()
    return {"total_vectors": len(store.chunks)}
