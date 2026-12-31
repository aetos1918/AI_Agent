"""
Tests for similarity_metrics.py — Chapter 7
Run: uv run pytest tests/test_similarity_metrics.py -v
"""
import math
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
from similarity_metrics import (
    dot_product,
    l2_norm,
    l2_normalize,
    cosine_similarity,
    cosine_distance,
    euclidean_distance,
    manhattan_distance,
)


class TestDotProduct:
    def test_basic(self):
        assert dot_product([1.0, 2.0, 3.0], [4.0, 5.0, 6.0]) == pytest.approx(32.0)

    def test_zero_vector(self):
        assert dot_product([0.0, 0.0], [1.0, 1.0]) == pytest.approx(0.0)

    def test_dimension_mismatch(self):
        with pytest.raises(ValueError):
            dot_product([1.0, 2.0], [1.0, 2.0, 3.0])


class TestL2Norm:
    def test_unit_vector(self):
        assert l2_norm([1.0, 0.0, 0.0]) == pytest.approx(1.0)

    def test_3_4_5(self):
        assert l2_norm([3.0, 4.0]) == pytest.approx(5.0)

    def test_zero_vector(self):
        assert l2_norm([0.0, 0.0, 0.0]) == pytest.approx(0.0)


class TestL2Normalize:
    def test_result_has_unit_norm(self):
        v = [3.0, 4.0]
        norm = l2_norm(l2_normalize(v))
        assert norm == pytest.approx(1.0)

    def test_zero_vector_safe(self):
        v = [0.0, 0.0]
        result = l2_normalize(v)
        assert result == [0.0, 0.0]


class TestCosineSimilarity:
    def test_identical_vectors(self):
        v = [1.0, 2.0, 3.0]
        assert cosine_similarity(v, v) == pytest.approx(1.0)

    def test_orthogonal_vectors(self):
        a = [1.0, 0.0, 0.0]
        b = [0.0, 1.0, 0.0]
        assert cosine_similarity(a, b) == pytest.approx(0.0)

    def test_opposite_vectors(self):
        a = [1.0, 0.0]
        b = [-1.0, 0.0]
        assert cosine_similarity(a, b) == pytest.approx(-1.0)

    def test_scale_invariant(self):
        a = [1.0, 2.0]
        b = [100.0, 200.0]  # 100× longer, same direction
        assert cosine_similarity(a, b) == pytest.approx(1.0)

    def test_zero_vector_returns_zero(self):
        assert cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0

    def test_known_angle(self):
        # 45 degrees: cos(45°) = √2/2 ≈ 0.7071
        a = [1.0, 0.0]
        b = [1.0, 1.0]
        expected = 1.0 / math.sqrt(2)
        assert cosine_similarity(a, b) == pytest.approx(expected, abs=1e-6)

    def test_normalized_dot_product_equals_cosine(self):
        a = [3.0, 4.0]
        b = [1.0, 2.0]
        a_norm = l2_normalize(a)
        b_norm = l2_normalize(b)
        assert dot_product(a_norm, b_norm) == pytest.approx(cosine_similarity(a, b))


class TestCosineDistance:
    def test_identical_gives_zero_distance(self):
        v = [1.0, 2.0, 3.0]
        assert cosine_distance(v, v) == pytest.approx(0.0)

    def test_opposite_gives_max_distance(self):
        a = [1.0, 0.0]
        b = [-1.0, 0.0]
        assert cosine_distance(a, b) == pytest.approx(2.0)

    def test_range(self):
        import random
        rng = random.Random(42)
        for _ in range(50):
            a = [rng.gauss(0, 1) for _ in range(10)]
            b = [rng.gauss(0, 1) for _ in range(10)]
            d = cosine_distance(a, b)
            assert 0.0 <= d <= 2.0 + 1e-9


class TestEuclideanDistance:
    def test_identical_points(self):
        v = [1.0, 2.0, 3.0]
        assert euclidean_distance(v, v) == pytest.approx(0.0)

    def test_3_4_5_triangle(self):
        a = [0.0, 0.0]
        b = [3.0, 4.0]
        assert euclidean_distance(a, b) == pytest.approx(5.0)

    def test_scale_sensitive(self):
        a = [1.0, 0.0]
        b = [100.0, 0.0]
        assert euclidean_distance(a, b) == pytest.approx(99.0)

    def test_dimension_mismatch(self):
        with pytest.raises(ValueError):
            euclidean_distance([1.0], [1.0, 2.0])


class TestManhattanDistance:
    def test_identical(self):
        assert manhattan_distance([1.0, 2.0], [1.0, 2.0]) == pytest.approx(0.0)

    def test_known_value(self):
        a = [0.0, 0.0]
        b = [3.0, 4.0]
        assert manhattan_distance(a, b) == pytest.approx(7.0)

    def test_always_non_negative(self):
        import random
        rng = random.Random(42)
        for _ in range(20):
            a = [rng.gauss(0, 1) for _ in range(5)]
            b = [rng.gauss(0, 1) for _ in range(5)]
            assert manhattan_distance(a, b) >= 0
