"""
Answer generator — produces answers from retrieved context.

Design decisions:
  MOCK provider:
    - Extracts the best answer from the highest-scoring retrieved chunk.
    - Uses keyword matching and sentence extraction — zero external deps.
    - Clearly labels output as "[OFFLINE MOCK]" to avoid confusion.
    - Handles "unsupported" questions when no chunks score > threshold.
    - Suitable for unit tests, offline demos, and CI.

  GEMINI provider:
    - Uses google-generativeai >= 0.7.0
    - Model: gemini-1.5-flash (free tier, low cost)
    - Requires GEMINI_API_KEY environment variable.

  GROQ provider:
    - Uses groq >= 0.5.0
    - Model: llama-3.1-8b-instant (free tier)
    - Requires GROQ_API_KEY environment variable.

  OPENAI provider:
    - Uses openai >= 1.0.0
    - Model: gpt-4o-mini
    - Requires OPENAI_API_KEY.

All providers:
  - Format context as numbered passages before the prompt.
  - Include instructions to cite sources and admit ignorance.
  - Set temperature=0 for deterministic outputs.
  - Return a QAResult with source passages included.
"""

from __future__ import annotations

import logging
import os
import re
import time

from doc_qa.models import LLMProvider, QAResult, RetrievalDiagnostics, SearchResult, SourcePassage

logger = logging.getLogger(__name__)

# Score threshold below which we declare "not found in documents"
NO_ANSWER_THRESHOLD = 0.15


# ---------------------------------------------------------------------------
# Context formatting
# ---------------------------------------------------------------------------


def _format_context(results: list[SearchResult], max_chars: int = 4000) -> str:
    """Format retrieved chunks into a numbered context block."""
    parts: list[str] = []
    total_chars = 0

    for result in results:
        passage = result.chunk.text.strip()
        citation = result.chunk.citation()
        entry = f"[{result.rank}] Source: {citation}\n{passage}"

        if total_chars + len(entry) > max_chars:
            break

        parts.append(entry)
        total_chars += len(entry)

    return "\n\n---\n\n".join(parts)


def _build_rag_prompt(question: str, context: str) -> str:
    """Build the RAG system + user prompt."""
    return (
        "You are a precise document assistant. Answer the question using ONLY "
        "the provided source passages.\n\n"
        "Rules:\n"
        "1. Base your answer entirely on the provided passages.\n"
        "2. If the passages do not contain enough information, say: "
        "\"I cannot answer this from the provided documents.\"\n"
        "3. Cite your sources using [1], [2] etc. notation.\n"
        "4. Be concise and factual.\n\n"
        f"SOURCE PASSAGES:\n{context}\n\n"
        f"QUESTION: {question}\n\n"
        "ANSWER:"
    )


# ---------------------------------------------------------------------------
# MOCK provider — fully offline, deterministic
# ---------------------------------------------------------------------------


def _mock_generate(
    question: str,
    results: list[SearchResult],
    no_answer_threshold: float = NO_ANSWER_THRESHOLD,
) -> str:
    """Generate a rule-based answer from retrieved passages.

    Strategy:
      1. If top result score < threshold, return "not found" response.
      2. Find sentences in the best chunks that share keywords with the question.
      3. If matches found, compose from them; otherwise use the top chunk.
    """
    if not results or results[0].score < no_answer_threshold:
        return (
            "[OFFLINE MOCK] I cannot find relevant information in the indexed "
            "documents to answer this question. Please try rephrasing, or "
            "check that you have indexed the correct documents."
        )

    # Extract question keywords (stop words removed)
    stop = {
        "what", "is", "are", "how", "does", "do", "the", "a", "an",
        "in", "of", "to", "and", "or", "for", "with", "that", "this",
        "it", "its", "can", "could", "would", "should", "which", "where",
        "when", "who", "why", "be", "have", "has", "had",
    }
    keywords = {
        w.lower()
        for w in re.findall(r"[a-z]+", question.lower())
        if w not in stop and len(w) > 2
    }

    best_sentences: list[str] = []

    for result in results[:3]:  # check top 3 chunks
        text = result.chunk.text
        # Split into sentences
        sentences = re.split(r"(?<=[.!?])\s+", text)
        for sent in sentences:
            sent_words = set(re.findall(r"[a-z]+", sent.lower()))
            overlap = len(keywords & sent_words)
            if overlap >= min(2, len(keywords)):
                best_sentences.append(sent.strip())

    if best_sentences:
        # Use up to 3 best sentences
        answer_text = " ".join(best_sentences[:3])
        return f"[OFFLINE MOCK] Based on the indexed documents: {answer_text}"
    else:
        # Fall back to first N chars of the top chunk
        top_text = results[0].chunk.text[:400].strip()
        return f"[OFFLINE MOCK] From the most relevant passage: {top_text}"


# ---------------------------------------------------------------------------
# GEMINI provider
# ---------------------------------------------------------------------------


def _gemini_generate(question: str, context: str, model: str = "gemini-1.5-flash") -> str:
    """Generate an answer using Google Gemini."""
    try:
        import google.generativeai as genai  # type: ignore
    except ImportError:
        raise ImportError(
            "google-generativeai not installed. Run: pip install google-generativeai"
        )

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY not set. Get a free key at https://aistudio.google.com"
        )

    genai.configure(api_key=api_key)
    client = genai.GenerativeModel(
        model_name=model,
        generation_config=genai.GenerationConfig(temperature=0.0, max_output_tokens=1024),
    )
    prompt = _build_rag_prompt(question, context)
    response = client.generate_content(prompt)
    return response.text.strip()


# ---------------------------------------------------------------------------
# GROQ provider
# ---------------------------------------------------------------------------


def _groq_generate(
    question: str,
    context: str,
    model: str = "llama-3.1-8b-instant",
) -> str:
    """Generate an answer using Groq's ultra-fast LLM API."""
    try:
        from groq import Groq  # type: ignore
    except ImportError:
        raise ImportError("groq not installed. Run: pip install groq")

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY not set. Get a free key at https://console.groq.com"
        )

    client = Groq(api_key=api_key)
    prompt = _build_rag_prompt(question, context)

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=1024,
    )
    return response.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# OPENAI provider
# ---------------------------------------------------------------------------


def _openai_generate(question: str, context: str, model: str = "gpt-4o-mini") -> str:
    """Generate an answer using OpenAI."""
    try:
        from openai import OpenAI  # type: ignore
    except ImportError:
        raise ImportError("openai not installed. Run: pip install openai")

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY not set")

    client = OpenAI(api_key=api_key)
    prompt = _build_rag_prompt(question, context)

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=1024,
    )
    return response.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# Public Generator class
# ---------------------------------------------------------------------------


class Generator:
    """Generates answers from retrieved document chunks.

    Usage:
        gen = Generator(LLMProvider.MOCK)
        result = gen.generate("What is RAG?", search_results, diagnostics)
    """

    def __init__(
        self,
        provider: LLMProvider = LLMProvider.MOCK,
        model_name: str | None = None,
        no_answer_threshold: float = NO_ANSWER_THRESHOLD,
    ) -> None:
        self.provider = provider
        self.model_name = model_name
        self.no_answer_threshold = no_answer_threshold

    def generate(
        self,
        question: str,
        results: list[SearchResult],
        diagnostics: RetrievalDiagnostics | None = None,
        pipeline_start_time: float | None = None,
    ) -> QAResult:
        """Generate a QAResult for the given question and retrieved results.

        Args:
            question:            The user's question.
            results:             Retrieved search results (ranked).
            diagnostics:         Retrieval diagnostics from the search step.
            pipeline_start_time: monotonic() timestamp when the pipeline started.

        Returns:
            A fully populated QAResult.
        """
        t0 = time.monotonic()

        # Determine if we have any usable results
        has_results = bool(results) and results[0].score >= self.no_answer_threshold

        # Generate the answer text
        answer_text = self._generate_answer(question, results, has_results)

        gen_time_ms = (time.monotonic() - t0) * 1000
        total_time_ms = (
            (time.monotonic() - pipeline_start_time) * 1000
            if pipeline_start_time is not None
            else gen_time_ms
        )

        # Build source passages
        source_passages = [
            SourcePassage(
                citation=r.chunk.citation(),
                passage=r.chunk.text,
                score=r.score,
                chunk_id=r.chunk.chunk_id,
            )
            for r in results
        ]

        # Confidence = mean of top-3 retrieval scores
        confidence = 0.0
        if results:
            top_scores = [r.score for r in results[:3]]
            confidence = sum(top_scores) / len(top_scores)

        # Update diagnostics with query
        if diagnostics is not None:
            diagnostics = diagnostics.model_copy(update={"query": question})

        return QAResult(
            question=question,
            answer=answer_text,
            source_passages=source_passages,
            answer_found=has_results,
            confidence=confidence,
            llm_provider=self.provider.value,
            model_name=self.model_name or self._default_model(),
            generation_time_ms=gen_time_ms,
            total_pipeline_time_ms=total_time_ms,
            diagnostics=diagnostics,
        )

    def _generate_answer(
        self,
        question: str,
        results: list[SearchResult],
        has_results: bool,
    ) -> str:
        """Dispatch to the appropriate provider."""
        if self.provider == LLMProvider.MOCK:
            return _mock_generate(question, results, self.no_answer_threshold)

        if not has_results:
            return (
                "I cannot find relevant information in the indexed documents "
                "to answer this question."
            )

        context = _format_context(results)

        if self.provider == LLMProvider.GEMINI:
            return _gemini_generate(
                question, context, self.model_name or "gemini-1.5-flash"
            )
        elif self.provider == LLMProvider.GROQ:
            return _groq_generate(
                question, context, self.model_name or "llama-3.1-8b-instant"
            )
        elif self.provider == LLMProvider.OPENAI:
            return _openai_generate(
                question, context, self.model_name or "gpt-4o-mini"
            )
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

    def _default_model(self) -> str:
        defaults = {
            LLMProvider.MOCK: "mock-rule-based",
            LLMProvider.GEMINI: "gemini-1.5-flash",
            LLMProvider.GROQ: "llama-3.1-8b-instant",
            LLMProvider.OPENAI: "gpt-4o-mini",
        }
        return defaults.get(self.provider, "unknown")

    def __repr__(self) -> str:
        return f"Generator(provider={self.provider}, model={self.model_name!r})"
