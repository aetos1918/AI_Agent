"""
Embedding generation — converts text chunks to numerical vectors.

Design decisions:
  MOCK provider:
    - Produces deterministic 384-dim vectors from text hashes + word frequencies.
    - No network, no API key, no model download required.
    - Vectors are consistent: same text always produces the same vector.
    - Similarity is meaningful: related texts cluster together because we weight
      TF (term frequency) of significant tokens.
    - Suitable for unit tests, offline demos, and CI pipelines.

  GEMINI provider:
    - Uses google-generativeai >= 0.7.0
    - Model: models/text-embedding-004 (768 dim)
    - Requires GEMINI_API_KEY environment variable.

  OPENAI provider:
    - Uses openai >= 1.0.0
    - Model: text-embedding-3-small (1536 dim)
    - Requires OPENAI_API_KEY environment variable.

  SENTENCE_TRANSFORMERS provider:
    - Uses sentence-transformers (runs locally, no API key)
    - Model: all-MiniLM-L6-v2 (384 dim)
    - Install: pip install sentence-transformers

All providers return List[float] vectors normalised to unit length.
"""

from __future__ import annotations

import hashlib
import logging
import math
import os
import re
import time
from collections import Counter
from typing import Callable

from doc_qa.models import Chunk, EmbeddingProvider

logger = logging.getLogger(__name__)

# Type alias
Vector = list[float]
EmbedFn = Callable[[list[str]], list[Vector]]

# Default embedding dimension for mock provider
MOCK_DIM = 384


# ---------------------------------------------------------------------------
# Utility: vector normalisation
# ---------------------------------------------------------------------------


def _normalise(vec: list[float]) -> list[float]:
    """Return L2-normalised copy of vec.  Returns zero vector unchanged."""
    magnitude = math.sqrt(sum(x * x for x in vec))
    if magnitude < 1e-10:
        return vec
    return [x / magnitude for x in vec]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if len(a) != len(b):
        raise ValueError(f"Vector dimension mismatch: {len(a)} vs {len(b)}")
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a < 1e-10 or mag_b < 1e-10:
        return 0.0
    return max(-1.0, min(1.0, dot / (mag_a * mag_b)))


# ---------------------------------------------------------------------------
# MOCK embedding provider
# ---------------------------------------------------------------------------


def _tokenise(text: str) -> list[str]:
    """Simple word tokeniser for mock embeddings."""
    return re.findall(r"[a-z]+", text.lower())


def _mock_embed_one(text: str) -> Vector:
    """Produce a deterministic 384-dim pseudo-embedding for text.

    Algorithm:
      1. Hash the text to get a stable seed vector component.
      2. Compute TF of each word and scatter into the vector using
         a word-specific slot (hash mod MOCK_DIM).
      3. Normalise to unit length.

    This means two texts with similar vocabulary will have higher
    cosine similarity — which is what a real embedding should do.
    """
    vec = [0.0] * MOCK_DIM

    # Component 1: hash-based stable baseline (makes each text unique)
    h = hashlib.md5(text.encode("utf-8", errors="replace")).digest()
    for i in range(min(16, MOCK_DIM)):
        vec[i] = (h[i] - 128) / 256.0

    # Component 2: TF-weighted term scattering
    tokens = _tokenise(text)
    if tokens:
        counts = Counter(tokens)
        total = len(tokens)
        for word, freq in counts.items():
            tf = freq / total
            # Deterministic slot for each word
            slot = int(hashlib.md5(word.encode()).hexdigest(), 16) % MOCK_DIM
            vec[slot] += tf
            # Secondary slot for bigram context
            sec_slot = (slot + 97) % MOCK_DIM
            vec[sec_slot] += tf * 0.5

    return _normalise(vec)


def mock_embed_batch(texts: list[str]) -> list[Vector]:
    """Embed a batch of texts using the deterministic mock provider."""
    return [_mock_embed_one(t) for t in texts]


# ---------------------------------------------------------------------------
# GEMINI embedding provider
# ---------------------------------------------------------------------------


def _gemini_embed_batch(texts: list[str], model: str = "models/text-embedding-004") -> list[Vector]:
    """Embed texts using Google Gemini text embedding API."""
    try:
        import google.generativeai as genai  # type: ignore
    except ImportError:
        raise ImportError(
            "google-generativeai is not installed. "
            "Run: pip install google-generativeai"
        )

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY environment variable not set. "
            "Get a free key at https://aistudio.google.com"
        )

    genai.configure(api_key=api_key)

    vectors: list[Vector] = []
    # Gemini API supports batch embedding via embed_content
    for text in texts:
        result = genai.embed_content(
            model=model,
            content=text,
            task_type="retrieval_document",
        )
        vec = result["embedding"]
        vectors.append(_normalise(vec))

    return vectors


def _gemini_embed_query(text: str, model: str = "models/text-embedding-004") -> Vector:
    """Embed a single query using Gemini (uses retrieval_query task type)."""
    try:
        import google.generativeai as genai  # type: ignore
    except ImportError:
        raise ImportError("google-generativeai not installed")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY not set")

    genai.configure(api_key=api_key)
    result = genai.embed_content(
        model=model,
        content=text,
        task_type="retrieval_query",
    )
    return _normalise(result["embedding"])


# ---------------------------------------------------------------------------
# OPENAI embedding provider
# ---------------------------------------------------------------------------


def _openai_embed_batch(texts: list[str], model: str = "text-embedding-3-small") -> list[Vector]:
    """Embed texts using OpenAI embeddings API."""
    try:
        from openai import OpenAI  # type: ignore
    except ImportError:
        raise ImportError("openai is not installed. Run: pip install openai")

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY environment variable not set")

    client = OpenAI(api_key=api_key)
    response = client.embeddings.create(input=texts, model=model)
    return [_normalise(item.embedding) for item in response.data]


# ---------------------------------------------------------------------------
# SENTENCE_TRANSFORMERS provider
# ---------------------------------------------------------------------------


def _st_embed_batch(
    texts: list[str], model_name: str = "all-MiniLM-L6-v2"
) -> list[Vector]:
    """Embed texts using a local sentence-transformers model."""
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore
    except ImportError:
        raise ImportError(
            "sentence-transformers is not installed. "
            "Run: pip install sentence-transformers"
        )

    model = SentenceTransformer(model_name)
    embeddings = model.encode(texts, normalize_embeddings=True)
    return [emb.tolist() for emb in embeddings]


# ---------------------------------------------------------------------------
# Public Embedder class
# ---------------------------------------------------------------------------


class Embedder:
    """Wraps an embedding provider and exposes a consistent interface.

    Usage:
        embedder = Embedder(EmbeddingProvider.MOCK)
        vectors = embedder.embed_chunks(chunks)
        query_vec = embedder.embed_query("What is RAG?")
    """

    def __init__(
        self,
        provider: EmbeddingProvider = EmbeddingProvider.MOCK,
        model_name: str | None = None,
        batch_size: int = 32,
    ) -> None:
        self.provider = provider
        self.model_name = model_name
        self.batch_size = batch_size
        self._dim: int | None = None

    @property
    def dimension(self) -> int:
        """Return embedding dimension (determined after first call)."""
        if self._dim is None:
            # Probe with a dummy text
            vec = self.embed_query("probe")
            self._dim = len(vec)
        return self._dim

    def embed_texts(self, texts: list[str]) -> list[Vector]:
        """Embed a list of texts in batches, returning a list of vectors."""
        if not texts:
            return []

        all_vectors: list[Vector] = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i : i + self.batch_size]
            t0 = time.monotonic()
            vectors = self._embed_batch(batch)
            elapsed = (time.monotonic() - t0) * 1000
            logger.debug(
                "Embedded batch %d–%d via %s in %.0fms",
                i,
                i + len(batch),
                self.provider,
                elapsed,
            )
            all_vectors.extend(vectors)

        return all_vectors

    def embed_chunks(self, chunks: list[Chunk]) -> list[Vector]:
        """Embed the text of a list of Chunk objects."""
        texts = [c.text for c in chunks]
        return self.embed_texts(texts)

    def embed_query(self, query: str) -> Vector:
        """Embed a single query string.

        Some providers have separate query vs document embedding task types.
        MOCK uses the same function for both.
        """
        if self.provider == EmbeddingProvider.GEMINI:
            return _gemini_embed_query(
                query, self.model_name or "models/text-embedding-004"
            )
        # For all other providers: use the batch function with a single text
        results = self._embed_batch([query])
        return results[0]

    def _embed_batch(self, texts: list[str]) -> list[Vector]:
        """Dispatch to the appropriate provider."""
        if self.provider == EmbeddingProvider.MOCK:
            return mock_embed_batch(texts)
        elif self.provider == EmbeddingProvider.GEMINI:
            return _gemini_embed_batch(
                texts, self.model_name or "models/text-embedding-004"
            )
        elif self.provider == EmbeddingProvider.OPENAI:
            return _openai_embed_batch(
                texts, self.model_name or "text-embedding-3-small"
            )
        elif self.provider == EmbeddingProvider.SENTENCE_TRANSFORMERS:
            return _st_embed_batch(texts, self.model_name or "all-MiniLM-L6-v2")
        else:
            raise ValueError(f"Unknown embedding provider: {self.provider}")

    def __repr__(self) -> str:
        return f"Embedder(provider={self.provider}, model={self.model_name!r})"
