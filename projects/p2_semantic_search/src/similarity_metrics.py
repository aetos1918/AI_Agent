"""
Chapter 7: Similarity Metrics from Scratch
Project 2 — Offline Semantic Search Engine

Implements cosine similarity, Euclidean distance, dot product, and
Manhattan distance without any external library dependencies.

Run: uv run python src/similarity_metrics.py
"""
import math
from typing import List


def dot_product(a: List[float], b: List[float]) -> float:
    """Sum of element-wise products: Σ(aᵢ × bᵢ)"""
    if len(a) != len(b):
        raise ValueError(f"Dimension mismatch: {len(a)} vs {len(b)}")
    return sum(ai * bi for ai, bi in zip(a, b))


def l2_norm(v: List[float]) -> float:
    """Euclidean length (magnitude) of a vector: √Σ(vᵢ²)"""
    return math.sqrt(sum(x * x for x in v))


def l2_normalize(v: List[float]) -> List[float]:
    """Return unit vector (L2 norm = 1.0)."""
    norm = l2_norm(v)
    if norm == 0:
        return v[:]
    return [x / norm for x in v]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    """
    Cosine similarity between two vectors.
    Range: [-1, 1]. 1.0 = identical direction, 0.0 = orthogonal, -1.0 = opposite.
    SCALE-INVARIANT: cosine_similarity([1,0], [100,0]) == 1.0

    For L2-normalized vectors (norm=1), this equals dot_product(a, b).
    """
    norm_a = l2_norm(a)
    norm_b = l2_norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot_product(a, b) / (norm_a * norm_b)


def cosine_distance(a: List[float], b: List[float]) -> float:
    """Converts similarity to distance. Range [0, 2]."""
    return 1.0 - cosine_similarity(a, b)


def euclidean_distance(a: List[float], b: List[float]) -> float:
    """
    Straight-line distance between two points.
    Range: [0, ∞). 0 = identical. SCALE-SENSITIVE.
    """
    if len(a) != len(b):
        raise ValueError(f"Dimension mismatch: {len(a)} vs {len(b)}")
    return math.sqrt(sum((ai - bi) ** 2 for ai, bi in zip(a, b)))


def manhattan_distance(a: List[float], b: List[float]) -> float:
    """L1 distance — sum of absolute differences."""
    if len(a) != len(b):
        raise ValueError(f"Dimension mismatch: {len(a)} vs {len(b)}")
    return sum(abs(ai - bi) for ai, bi in zip(a, b))


if __name__ == "__main__":
    # Demonstration
    apple   = [0.9, 0.1, 0.0]
    orange  = [0.8, 0.2, 0.0]
    quantum = [0.0, 0.0, 1.0]

    print("=== Cosine Similarity ===")
    print(f"apple vs orange  : {cosine_similarity(apple, orange):.4f}")
    print(f"apple vs quantum : {cosine_similarity(apple, quantum):.4f}")

    print("\n=== Euclidean Distance ===")
    print(f"apple vs orange  : {euclidean_distance(apple, orange):.4f}")
    print(f"apple vs quantum : {euclidean_distance(apple, quantum):.4f}")

    apple_long = [9.0, 1.0, 0.0]
    print("\n=== Scale Invariance Demo ===")
    print(f"apple vs 10×apple (cosine)    : {cosine_similarity(apple, apple_long):.4f}")
    print(f"apple vs 10×apple (euclidean) : {euclidean_distance(apple, apple_long):.4f}")

    a_norm = l2_normalize(apple)
    b_norm = l2_normalize(orange)
    print("\n=== Normalized dot product == cosine similarity ===")
    print(f"dot_product(norm_a, norm_b) : {dot_product(a_norm, b_norm):.4f}")
    print(f"cosine_similarity(a, b)     : {cosine_similarity(apple, orange):.4f}")
    print("These are identical — that's why vector DBs normalize first.")
