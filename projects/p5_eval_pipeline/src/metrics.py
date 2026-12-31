"""
Project 5: AI Evaluation Pipeline
Reference implementation of evaluation metrics — CPU-only, no LLM API required.

Implements RAGAS-inspired metrics using token overlap instead of LLM-as-judge.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Union


# ---------------------------------------------------------------------------
# Token utilities
# ---------------------------------------------------------------------------

def tokenize(text: str) -> set[str]:
    """Simple word tokenizer — lowercase, alphanumeric tokens only."""
    return set(re.findall(r'\b\w+\b', text.lower()))


def token_overlap(a: str, b: str) -> float:
    """
    Jaccard similarity between token sets of two strings.
    Returns 0.0–1.0 (1.0 = identical token sets).
    """
    tokens_a = tokenize(a)
    tokens_b = tokenize(b)
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = len(tokens_a & tokens_b)
    union = len(tokens_a | tokens_b)
    return intersection / union if union > 0 else 0.0


def f1_token_score(prediction: str, ground_truth: str) -> float:
    """
    Token-level F1 score between prediction and ground truth.
    Used in SQuAD-style evaluation.
    """
    pred_tokens = tokenize(prediction)
    gt_tokens = tokenize(ground_truth)

    if not pred_tokens or not gt_tokens:
        return 0.0

    true_positives = len(pred_tokens & gt_tokens)
    precision = true_positives / len(pred_tokens) if pred_tokens else 0.0
    recall = true_positives / len(gt_tokens) if gt_tokens else 0.0

    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


# ---------------------------------------------------------------------------
# Retrieval Metrics
# ---------------------------------------------------------------------------

def precision_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """
    Precision@k: fraction of top-k retrieved docs that are relevant.

    Args:
        retrieved_ids: Ranked list of retrieved document IDs
        relevant_ids: Set of relevant document IDs (ground truth)
        k: Cutoff rank

    Returns:
        P@k in [0, 1]

    Example:
        retrieved = ["a", "b", "c", "d"]  # rank 1, 2, 3, 4
        relevant = {"a", "c", "e"}
        P@2 = 1/2 = 0.5  (a is relevant, b is not)
        P@4 = 2/4 = 0.5  (a and c are relevant)
    """
    if k <= 0 or not retrieved_ids:
        return 0.0
    top_k = retrieved_ids[:k]
    hits = sum(1 for doc_id in top_k if doc_id in relevant_ids)
    return hits / k


def recall_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """
    Recall@k: fraction of relevant docs found in top-k retrieved.

    Args:
        retrieved_ids: Ranked list of retrieved document IDs
        relevant_ids: Set of relevant document IDs
        k: Cutoff rank

    Returns:
        R@k in [0, 1]

    Example:
        retrieved = ["a", "b", "c", "d"]
        relevant = {"a", "c", "e"}
        R@4 = 2/3 = 0.67  (found a and c out of 3 relevant)
    """
    if k <= 0 or not retrieved_ids or not relevant_ids:
        return 0.0
    top_k = set(retrieved_ids[:k])
    hits = len(top_k & relevant_ids)
    return hits / len(relevant_ids)


def average_precision(retrieved_ids: list[str], relevant_ids: set[str]) -> float:
    """
    Average Precision (AP): area under the precision-recall curve.
    Used to compute MAP (Mean Average Precision) across queries.

    Returns:
        AP in [0, 1]
    """
    if not retrieved_ids or not relevant_ids:
        return 0.0

    hits = 0
    precision_sum = 0.0
    for rank, doc_id in enumerate(retrieved_ids, 1):
        if doc_id in relevant_ids:
            hits += 1
            precision_sum += hits / rank

    return precision_sum / len(relevant_ids) if relevant_ids else 0.0


def ndcg_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """
    Normalized Discounted Cumulative Gain @ k (nDCG@k).

    Rewards relevant results appearing earlier in the ranking.
    Binary relevance: 1 if doc is relevant, 0 otherwise.

    Returns:
        nDCG@k in [0, 1], higher is better
    """
    if k <= 0 or not retrieved_ids or not relevant_ids:
        return 0.0

    top_k = retrieved_ids[:k]

    # DCG: sum(rel_i / log2(rank_i + 1))
    dcg = sum(
        1.0 / math.log2(rank + 2)  # rank is 0-indexed, +2 for log base
        for rank, doc_id in enumerate(top_k)
        if doc_id in relevant_ids
    )

    # IDCG: ideal DCG (all relevant docs in top-k positions)
    num_relevant_in_k = min(len(relevant_ids), k)
    idcg = sum(1.0 / math.log2(rank + 2) for rank in range(num_relevant_in_k))

    return dcg / idcg if idcg > 0 else 0.0


# ---------------------------------------------------------------------------
# Generation Metrics
# ---------------------------------------------------------------------------

def context_faithfulness(answer: str, contexts: list[str]) -> float:
    """
    Token-overlap-based faithfulness metric.

    Checks what fraction of answer tokens appear in the provided contexts.
    Higher = answer is more grounded in context (less hallucination).

    This is a simplified version of RAGAS faithfulness that works without
    an LLM API. In production, use an NLI model or LLM-as-judge.

    Args:
        answer: Generated answer string
        contexts: List of retrieved context strings

    Returns:
        Faithfulness score in [0, 1]
    """
    if not answer.strip():
        return 0.0

    combined_context = " ".join(contexts)
    answer_tokens = tokenize(answer)
    context_tokens = tokenize(combined_context)

    if not answer_tokens:
        return 0.0

    # Count answer tokens that appear in context
    supported = len(answer_tokens & context_tokens)
    return supported / len(answer_tokens)


def answer_relevancy(question: str, answer: str) -> float:
    """
    Token-overlap-based answer relevancy.

    Checks how much the answer content relates to the question.
    This is a simplified proxy — RAGAS uses reverse question generation.

    Args:
        question: Original question
        answer: Generated answer

    Returns:
        Relevancy score in [0, 1]
    """
    return token_overlap(question, answer)


def context_recall(ground_truth: str, contexts: list[str]) -> float:
    """
    Checks whether the ground truth answer can be derived from contexts.
    Simplified: measures token overlap between ground truth and context.

    Args:
        ground_truth: Expected answer
        contexts: Retrieved context strings

    Returns:
        Context recall score in [0, 1]
    """
    if not ground_truth.strip() or not contexts:
        return 0.0

    combined = " ".join(contexts)
    gt_tokens = tokenize(ground_truth)
    ctx_tokens = tokenize(combined)

    if not gt_tokens:
        return 0.0

    found = len(gt_tokens & ctx_tokens)
    return found / len(gt_tokens)


def exact_match(prediction: str, ground_truth: str) -> float:
    """
    Exact match after normalization (case-insensitive, strip whitespace).
    Returns 1.0 if match, 0.0 otherwise.
    """
    pred_norm = " ".join(prediction.lower().split())
    gt_norm = " ".join(ground_truth.lower().split())
    return 1.0 if pred_norm == gt_norm else 0.0


# ---------------------------------------------------------------------------
# Composite Score
# ---------------------------------------------------------------------------

@dataclass
class EvalScores:
    """Container for all evaluation scores for a single example."""
    faithfulness: float = 0.0
    answer_relevancy: float = 0.0
    context_recall: float = 0.0
    exact_match: float = 0.0
    f1: float = 0.0
    # Retrieval metrics (optional)
    precision_at_5: float = 0.0
    recall_at_5: float = 0.0
    ndcg_at_5: float = 0.0

    @property
    def composite_score(self) -> float:
        """Weighted composite score for overall quality."""
        return (
            0.35 * self.faithfulness
            + 0.25 * self.answer_relevancy
            + 0.25 * self.context_recall
            + 0.15 * self.f1
        )


def evaluate_example(
    question: str,
    answer: str,
    contexts: list[str],
    ground_truth: str = "",
    retrieved_ids: list[str] = None,
    relevant_ids: set[str] = None,
    k: int = 5,
) -> EvalScores:
    """
    Compute all evaluation metrics for a single RAG example.

    Args:
        question: User's question
        answer: Generated answer
        contexts: Retrieved context strings
        ground_truth: Expected answer (optional)
        retrieved_ids: Retrieved document IDs (for retrieval metrics)
        relevant_ids: Set of relevant doc IDs (for retrieval metrics)
        k: Cutoff for retrieval metrics

    Returns:
        EvalScores dataclass with all metrics
    """
    retrieved_ids = retrieved_ids or []
    relevant_ids = relevant_ids or set()

    scores = EvalScores(
        faithfulness=context_faithfulness(answer, contexts),
        answer_relevancy=answer_relevancy(question, answer),
        context_recall=context_recall(ground_truth, contexts) if ground_truth else 0.0,
        exact_match=exact_match(answer, ground_truth) if ground_truth else 0.0,
        f1=f1_token_score(answer, ground_truth) if ground_truth else 0.0,
    )

    if retrieved_ids and relevant_ids:
        scores.precision_at_5 = precision_at_k(retrieved_ids, relevant_ids, k)
        scores.recall_at_5 = recall_at_k(retrieved_ids, relevant_ids, k)
        scores.ndcg_at_5 = ndcg_at_k(retrieved_ids, relevant_ids, k)

    return scores
