from buglocaliser.evaluation.metrics import first_hit, summarise


def test_metrics():
    assert first_hit(["a", "b", "c"], {"b"}) == 2
    assert summarise([1, None])["top5"] == 0.5
    assert summarise([2, None])["mrr"] == 0.25