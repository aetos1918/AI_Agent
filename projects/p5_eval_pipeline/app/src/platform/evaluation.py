"""
Evaluation framework — RAGAS-inspired offline metrics.

Implements 4 core RAG evaluation metrics without requiring external APIs:

  FAITHFULNESS:
    Measures whether the answer is grounded in the retrieved context.
    Method: keyword overlap between answer and context (offline proxy).
    Real RAGAS: LLM-based NLI claim verification.

  ANSWER RELEVANCE:
    Measures whether the answer addresses the question.
    Method: keyword overlap between question and answer.
    Real RAGAS: LLM generates back-questions and measures cosine similarity.

  CONTEXT RECALL:
    Measures whether the retrieved context covers the ground truth.
    Method: keyword overlap between ground_truth and retrieved contexts.
    Real RAGAS: LLM-based sentence attribution.

  CONTEXT PRECISION:
    Measures whether retrieved chunks are relevant to the question.
    Method: relevance score from retrieval (rank-weighted precision).
    Real RAGAS: LLM-based relevance classification per chunk.

All metrics return [0.0, 1.0]. Higher is better.
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any

from platform.models import EvalMetrics, EvalSample

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Token utilities
# ---------------------------------------------------------------------------


_STOP = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "must", "can", "this", "that",
    "these", "those", "it", "its", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "as", "or", "and", "but", "not",
}


def _keywords(text: str, min_len: int = 3) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return {t for t in tokens if t not in _STOP and len(t) >= min_len}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _overlap_coefficient(a: set[str], b: set[str]) -> float:
    """Overlap coefficient: |A ∩ B| / min(|A|, |B|)"""
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


# ---------------------------------------------------------------------------
# Metric implementations
# ---------------------------------------------------------------------------


def compute_faithfulness(answer: str, contexts: list[str]) -> float:
    """Is the answer grounded in the retrieved context?

    Uses keyword overlap as an offline proxy.
    Real RAGAS: extracts claims from answer, verifies each against context via LLM NLI.
    """
    if not answer or not contexts:
        return 0.0
    answer_kw = _keywords(answer)
    if not answer_kw:
        return 0.0
    all_context = " ".join(contexts)
    ctx_kw = _keywords(all_context)
    if not ctx_kw:
        return 0.0
    # What fraction of answer keywords appear in context?
    return len(answer_kw & ctx_kw) / len(answer_kw)


def compute_answer_relevance(answer: str, question: str) -> float:
    """Is the answer relevant to the question?

    Uses keyword overlap between question and answer.
    Real RAGAS: LLM generates back-questions, measures cosine similarity to original.
    """
    if not answer or not question:
        return 0.0
    q_kw = _keywords(question)
    a_kw = _keywords(answer)
    if not q_kw:
        return 0.0
    # Also penalise MOCK answers slightly to signal offline mode
    if "[OFFLINE MOCK]" in answer or "[mock]" in answer.lower():
        return max(0.3, _overlap_coefficient(q_kw, a_kw) * 0.7)
    return _overlap_coefficient(q_kw, a_kw)


def compute_context_recall(contexts: list[str], ground_truth: str) -> float:
    """Do retrieved contexts cover the ground truth?

    Uses keyword overlap between ground_truth and all contexts.
    Real RAGAS: each sentence in ground_truth is attributed to context via LLM.
    """
    if not contexts or not ground_truth:
        return 1.0 if not ground_truth else 0.0
    gt_kw = _keywords(ground_truth)
    if not gt_kw:
        return 1.0
    all_context = " ".join(contexts)
    ctx_kw = _keywords(all_context)
    return len(gt_kw & ctx_kw) / len(gt_kw)


def compute_context_precision(contexts: list[str], question: str) -> float:
    """Are retrieved contexts relevant to the question?

    Uses rank-weighted precision: earlier chunks weighted more.
    Real RAGAS: LLM classifies each chunk as relevant/irrelevant.
    """
    if not contexts or not question:
        return 0.0
    q_kw = _keywords(question)
    if not q_kw:
        return 0.0

    scores = []
    for ctx in contexts:
        ctx_kw = _keywords(ctx)
        scores.append(_jaccard(q_kw, ctx_kw))

    if not scores:
        return 0.0

    # Rank-weighted precision (earlier = higher weight)
    weighted_sum = 0.0
    weight_total = 0.0
    for rank, score in enumerate(scores, start=1):
        weight = 1.0 / rank
        weighted_sum += score * weight
        weight_total += weight

    return weighted_sum / weight_total if weight_total > 0 else 0.0


# ---------------------------------------------------------------------------
# Evaluator
# ---------------------------------------------------------------------------


class RAGEvaluator:
    """RAGAS-inspired evaluation framework for offline use.

    Evaluates RAG pipelines on 4 metrics without requiring API calls.
    Uses deterministic keyword-based proxies for all metrics.

    Usage:
        evaluator = RAGEvaluator()
        metrics = evaluator.evaluate_sample(EvalSample(...))
        batch_result = evaluator.evaluate_batch([sample1, sample2, ...])
    """

    def evaluate_sample(self, sample: EvalSample) -> dict[str, float]:
        """Evaluate a single question-answer-context triplet."""
        faithfulness = compute_faithfulness(
            sample.generated_answer,
            sample.retrieved_contexts,
        )
        answer_relevance = compute_answer_relevance(
            sample.generated_answer,
            sample.question,
        )
        context_recall = compute_context_recall(
            sample.retrieved_contexts,
            sample.ground_truth,
        )
        context_precision = compute_context_precision(
            sample.retrieved_contexts,
            sample.question,
        )
        overall = (faithfulness + answer_relevance + context_recall + context_precision) / 4.0

        return {
            "faithfulness": round(faithfulness, 4),
            "answer_relevance": round(answer_relevance, 4),
            "context_recall": round(context_recall, 4),
            "context_precision": round(context_precision, 4),
            "overall_score": round(overall, 4),
        }

    def evaluate_batch(self, samples: list[EvalSample]) -> dict[str, Any]:
        """Evaluate a batch and return aggregated metrics."""
        t0 = time.monotonic()
        per_sample: list[dict[str, float]] = []
        for sample in samples:
            per_sample.append(self.evaluate_sample(sample))

        n = len(per_sample)
        if n == 0:
            return {
                "sample_count": 0,
                "metrics": EvalMetrics(
                    faithfulness=0.0, answer_relevance=0.0,
                    context_recall=0.0, context_precision=0.0, overall_score=0.0,
                ),
                "per_sample_scores": [],
                "evaluation_time_ms": 0.0,
            }

        agg = {
            "faithfulness": sum(s["faithfulness"] for s in per_sample) / n,
            "answer_relevance": sum(s["answer_relevance"] for s in per_sample) / n,
            "context_recall": sum(s["context_recall"] for s in per_sample) / n,
            "context_precision": sum(s["context_precision"] for s in per_sample) / n,
            "overall_score": sum(s["overall_score"] for s in per_sample) / n,
        }

        metrics = EvalMetrics(
            faithfulness=round(agg["faithfulness"], 4),
            answer_relevance=round(agg["answer_relevance"], 4),
            context_recall=round(agg["context_recall"], 4),
            context_precision=round(agg["context_precision"], 4),
            overall_score=round(agg["overall_score"], 4),
            latency_ms=round((time.monotonic() - t0) * 1000, 2),
        )

        logger.info(
            "Evaluated %d samples → overall=%.3f faithfulness=%.3f relevance=%.3f",
            n, metrics.overall_score, metrics.faithfulness, metrics.answer_relevance,
        )

        return {
            "sample_count": n,
            "metrics": metrics,
            "per_sample_scores": [
                {"sample_index": i, **s} for i, s in enumerate(per_sample)
            ],
            "evaluation_time_ms": round((time.monotonic() - t0) * 1000, 2),
        }
