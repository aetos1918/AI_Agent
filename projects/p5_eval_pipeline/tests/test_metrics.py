"""
Tests for Project 5: AI Evaluation Pipeline — Metrics
Run with: pytest tests/ -v
"""
import sys
import os
import math

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from metrics import (
    tokenize, token_overlap, f1_token_score,
    precision_at_k, recall_at_k, average_precision, ndcg_at_k,
    context_faithfulness, answer_relevancy, context_recall,
    exact_match, evaluate_example, EvalScores
)


# ---------------------------------------------------------------------------
# Tokenization
# ---------------------------------------------------------------------------

class TestTokenize:
    def test_basic_tokenization(self):
        tokens = tokenize("Hello World")
        assert "hello" in tokens
        assert "world" in tokens

    def test_lowercase(self):
        tokens = tokenize("BLUETOOTH Protocol")
        assert "bluetooth" in tokens
        assert "protocol" in tokens

    def test_removes_punctuation(self):
        tokens = tokenize("Hello, World!")
        assert "hello" in tokens
        assert "world" in tokens

    def test_empty_string(self):
        tokens = tokenize("")
        assert len(tokens) == 0

    def test_numbers_included(self):
        tokens = tokenize("version 3 protocol")
        assert "3" in tokens


# ---------------------------------------------------------------------------
# Token Overlap (Jaccard)
# ---------------------------------------------------------------------------

class TestTokenOverlap:
    def test_identical_strings(self):
        score = token_overlap("hello world", "hello world")
        assert score == 1.0

    def test_no_overlap(self):
        score = token_overlap("bluetooth", "quantum physics")
        assert score == 0.0

    def test_partial_overlap(self):
        score = token_overlap("bluetooth protocol", "wifi protocol")
        # Overlap: {protocol}, Union: {bluetooth, protocol, wifi}
        assert 0.0 < score < 1.0

    def test_empty_string(self):
        score = token_overlap("", "hello")
        assert score == 0.0

    def test_symmetry(self):
        a = "bluetooth wireless protocol"
        b = "wireless communication protocol"
        assert token_overlap(a, b) == token_overlap(b, a)


# ---------------------------------------------------------------------------
# F1 Token Score
# ---------------------------------------------------------------------------

class TestF1TokenScore:
    def test_perfect_match(self):
        score = f1_token_score("the answer is bluetooth", "the answer is bluetooth")
        assert score == 1.0

    def test_no_match(self):
        score = f1_token_score("quantum mechanics", "bluetooth protocol")
        assert score == 0.0

    def test_partial_match(self):
        score = f1_token_score("bluetooth is wireless", "bluetooth wireless protocol")
        assert 0.0 < score < 1.0

    def test_empty_prediction(self):
        score = f1_token_score("", "bluetooth protocol")
        assert score == 0.0

    def test_empty_ground_truth(self):
        score = f1_token_score("bluetooth protocol", "")
        assert score == 0.0

    def test_range(self):
        score = f1_token_score("some answer text", "some other answer")
        assert 0.0 <= score <= 1.0


# ---------------------------------------------------------------------------
# Precision@k
# ---------------------------------------------------------------------------

class TestPrecisionAtK:
    def test_perfect_precision(self):
        retrieved = ["a", "b", "c"]
        relevant = {"a", "b", "c", "d"}
        p = precision_at_k(retrieved, relevant, k=3)
        assert p == 1.0

    def test_zero_precision(self):
        retrieved = ["x", "y", "z"]
        relevant = {"a", "b", "c"}
        p = precision_at_k(retrieved, relevant, k=3)
        assert p == 0.0

    def test_partial_precision(self):
        retrieved = ["a", "x", "b", "y"]
        relevant = {"a", "b"}
        p = precision_at_k(retrieved, relevant, k=4)
        assert p == 0.5  # 2 out of 4

    def test_k_less_than_retrieved(self):
        retrieved = ["a", "x", "b"]
        relevant = {"a", "b"}
        p = precision_at_k(retrieved, relevant, k=1)
        assert p == 1.0  # a is in top 1 and is relevant

    def test_empty_retrieved(self):
        assert precision_at_k([], {"a"}, k=5) == 0.0

    def test_k_zero(self):
        assert precision_at_k(["a"], {"a"}, k=0) == 0.0

    def test_p_at_2_calculation(self):
        retrieved = ["a", "b", "c", "d"]
        relevant = {"a", "c", "e"}
        p = precision_at_k(retrieved, relevant, k=2)
        assert p == 0.5  # only "a" is relevant in top-2


# ---------------------------------------------------------------------------
# Recall@k
# ---------------------------------------------------------------------------

class TestRecallAtK:
    def test_perfect_recall(self):
        retrieved = ["a", "b", "c"]
        relevant = {"a", "b"}
        r = recall_at_k(retrieved, relevant, k=3)
        assert r == 1.0

    def test_zero_recall(self):
        retrieved = ["x", "y"]
        relevant = {"a", "b"}
        r = recall_at_k(retrieved, relevant, k=2)
        assert r == 0.0

    def test_partial_recall(self):
        retrieved = ["a", "b", "c", "d"]
        relevant = {"a", "c", "e"}
        r = recall_at_k(retrieved, relevant, k=4)
        assert abs(r - 2/3) < 0.001  # found 2 of 3 relevant

    def test_empty_retrieved(self):
        assert recall_at_k([], {"a"}, k=5) == 0.0

    def test_empty_relevant(self):
        assert recall_at_k(["a"], set(), k=5) == 0.0


# ---------------------------------------------------------------------------
# nDCG@k
# ---------------------------------------------------------------------------

class TestNdcgAtK:
    def test_perfect_ranking(self):
        retrieved = ["a", "b", "c"]
        relevant = {"a", "b"}
        ndcg = ndcg_at_k(retrieved, relevant, k=3)
        assert abs(ndcg - 1.0) < 0.001

    def test_zero_ndcg(self):
        retrieved = ["x", "y", "z"]
        relevant = {"a", "b"}
        ndcg = ndcg_at_k(retrieved, relevant, k=3)
        assert ndcg == 0.0

    def test_better_ranking_higher_ndcg(self):
        relevant = {"a", "b"}
        # Ranking 1: relevant items at top
        ndcg_good = ndcg_at_k(["a", "b", "x", "y"], relevant, k=4)
        # Ranking 2: relevant items at bottom
        ndcg_bad = ndcg_at_k(["x", "y", "a", "b"], relevant, k=4)
        assert ndcg_good > ndcg_bad

    def test_ndcg_range(self):
        retrieved = ["a", "x", "b", "y", "c"]
        relevant = {"a", "c"}
        ndcg = ndcg_at_k(retrieved, relevant, k=5)
        assert 0.0 <= ndcg <= 1.0

    def test_empty_inputs(self):
        assert ndcg_at_k([], {"a"}, k=5) == 0.0
        assert ndcg_at_k(["a"], set(), k=5) == 0.0


# ---------------------------------------------------------------------------
# Average Precision
# ---------------------------------------------------------------------------

class TestAveragePrecision:
    def test_perfect_ap(self):
        retrieved = ["a", "b", "c"]
        relevant = {"a", "b", "c"}
        ap = average_precision(retrieved, relevant)
        assert abs(ap - 1.0) < 0.001

    def test_zero_ap(self):
        retrieved = ["x", "y"]
        relevant = {"a", "b"}
        ap = average_precision(retrieved, relevant)
        assert ap == 0.0

    def test_ap_rewards_early_hits(self):
        relevant = {"a", "b"}
        # a first, then b
        ap_good = average_precision(["a", "b", "x"], relevant)
        # b first at rank 3, a at rank 4
        ap_bad = average_precision(["x", "x", "b", "a"], relevant)
        assert ap_good > ap_bad


# ---------------------------------------------------------------------------
# Context Faithfulness
# ---------------------------------------------------------------------------

class TestContextFaithfulness:
    def test_fully_faithful_answer(self):
        answer = "bluetooth protocol"
        contexts = ["bluetooth is a wireless protocol for short-range communication"]
        score = context_faithfulness(answer, contexts)
        assert score > 0.5

    def test_hallucinated_answer(self):
        answer = "quantum entanglement tunneling"
        contexts = ["bluetooth is a wireless protocol"]
        score = context_faithfulness(answer, contexts)
        assert score < 0.3

    def test_empty_answer(self):
        score = context_faithfulness("", ["some context"])
        assert score == 0.0

    def test_multiple_contexts(self):
        answer = "bluetooth and wifi are wireless protocols"
        contexts = ["bluetooth is wireless", "wifi networking standard"]
        score = context_faithfulness(answer, contexts)
        assert score > 0.0

    def test_range(self):
        answer = "some answer"
        contexts = ["some context here"]
        score = context_faithfulness(answer, contexts)
        assert 0.0 <= score <= 1.0


# ---------------------------------------------------------------------------
# Answer Relevancy
# ---------------------------------------------------------------------------

class TestAnswerRelevancy:
    def test_relevant_answer(self):
        q = "What is bluetooth protocol?"
        a = "Bluetooth is a wireless protocol for device communication"
        score = answer_relevancy(q, a)
        assert score > 0.1

    def test_irrelevant_answer(self):
        q = "What is bluetooth?"
        a = "quantum mechanics describes subatomic particle behavior"
        score = answer_relevancy(q, a)
        assert score < 0.1

    def test_range(self):
        score = answer_relevancy("some question", "some answer")
        assert 0.0 <= score <= 1.0


# ---------------------------------------------------------------------------
# Context Recall
# ---------------------------------------------------------------------------

class TestContextRecall:
    def test_perfect_recall(self):
        gt = "bluetooth is wireless"
        contexts = ["bluetooth is wireless technology"]
        score = context_recall(gt, contexts)
        assert score > 0.5

    def test_zero_recall(self):
        gt = "quantum physics"
        contexts = ["bluetooth protocol wireless"]
        score = context_recall(gt, contexts)
        assert score < 0.2

    def test_empty_ground_truth(self):
        score = context_recall("", ["some context"])
        assert score == 0.0

    def test_empty_contexts(self):
        score = context_recall("some answer", [])
        assert score == 0.0


# ---------------------------------------------------------------------------
# Exact Match
# ---------------------------------------------------------------------------

class TestExactMatch:
    def test_exact_match(self):
        assert exact_match("hello world", "hello world") == 1.0

    def test_case_insensitive(self):
        assert exact_match("HELLO WORLD", "hello world") == 1.0

    def test_whitespace_normalized(self):
        assert exact_match("hello  world", "hello world") == 1.0

    def test_no_match(self):
        assert exact_match("hello", "world") == 0.0


# ---------------------------------------------------------------------------
# EvalScores
# ---------------------------------------------------------------------------

class TestEvalScores:
    def test_composite_score_calculation(self):
        scores = EvalScores(
            faithfulness=0.8,
            answer_relevancy=0.7,
            context_recall=0.9,
            f1=0.6
        )
        composite = scores.composite_score
        expected = 0.35*0.8 + 0.25*0.7 + 0.25*0.9 + 0.15*0.6
        assert abs(composite - expected) < 0.001

    def test_default_scores_zero(self):
        scores = EvalScores()
        assert scores.faithfulness == 0.0
        assert scores.composite_score == 0.0

    def test_perfect_scores(self):
        scores = EvalScores(
            faithfulness=1.0, answer_relevancy=1.0,
            context_recall=1.0, f1=1.0
        )
        assert abs(scores.composite_score - 1.0) < 0.001


# ---------------------------------------------------------------------------
# evaluate_example Integration
# ---------------------------------------------------------------------------

class TestEvaluateExample:
    def test_returns_eval_scores(self):
        result = evaluate_example(
            question="What is bluetooth?",
            answer="Bluetooth is a wireless protocol",
            contexts=["Bluetooth is a short-range wireless protocol"],
            ground_truth="Bluetooth is a wireless protocol"
        )
        assert isinstance(result, EvalScores)

    def test_all_scores_in_range(self):
        result = evaluate_example(
            question="What is bluetooth?",
            answer="Bluetooth is a wireless protocol",
            contexts=["Bluetooth is a short-range wireless protocol"],
            ground_truth="Bluetooth is a wireless protocol"
        )
        for field in ["faithfulness", "answer_relevancy", "context_recall",
                      "exact_match", "f1"]:
            val = getattr(result, field)
            assert 0.0 <= val <= 1.0, f"{field} = {val} out of range"

    def test_with_retrieval_metrics(self):
        result = evaluate_example(
            question="What is bluetooth?",
            answer="Bluetooth is wireless",
            contexts=["bluetooth is wireless"],
            ground_truth="bluetooth is wireless",
            retrieved_ids=["doc1", "doc2", "doc3"],
            relevant_ids={"doc1", "doc3"},
            k=3
        )
        assert result.precision_at_5 > 0
        assert result.recall_at_5 > 0

    def test_hallucinated_answer_lower_faithfulness(self):
        result_faithful = evaluate_example(
            question="What is bluetooth?",
            answer="bluetooth wireless protocol",
            contexts=["bluetooth is a wireless communication protocol"]
        )
        result_hallucinated = evaluate_example(
            question="What is bluetooth?",
            answer="quantum entanglement phenomena",
            contexts=["bluetooth is a wireless communication protocol"]
        )
        assert result_faithful.faithfulness > result_hallucinated.faithfulness
