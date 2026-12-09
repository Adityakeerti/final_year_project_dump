import math

from benchmark.metrics import average_precision, mrr, ndcg_at_k, precision_at_k


def test_ndcg_perfect_and_hand_computed():
    q = {"a": 3, "b": 2, "c": 0}
    assert ndcg_at_k(["a", "b", "c"], q, 3) == 1.0
    # ranking b, a: DCG = (2^2-1)/log2(2) + (2^3-1)/log2(3) = 3 + 7/1.58496
    dcg = 3 + 7 / math.log2(3)
    idcg = 7 + 3 / math.log2(3)
    assert math.isclose(ndcg_at_k(["b", "a", "c"], q, 3), dcg / idcg)


def test_unjudged_counts_as_zero():
    q = {"a": 4}
    assert ndcg_at_k(["x", "a"], q, 2) < 1.0
    assert precision_at_k(["x", "a"], q, 2) == 0.5


def test_ap_and_mrr():
    q = {"a": 3, "b": 4, "c": 1}
    # relevant (>=3): a, b. ranking: c, a, x, b -> hits at 2 and 4 -> AP = (1/2 + 2/4)/2
    assert math.isclose(average_precision(["c", "a", "x", "b"], q), 0.5)
    assert mrr(["c", "a"], q) == 0.5
    assert mrr(["c"], q) == 0.0
