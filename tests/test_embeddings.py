import numpy as np

from buglocaliser.retrieval.embeddings import EmbeddingCache


def test_same_text_is_encoded_once(tmp_path):
    seen = []

    def fake_encode(texts):
        seen.extend(texts)
        return [np.ones(3) for _ in texts]

    cache = EmbeddingCache(fake_encode, tmp_path / "v.npz")
    cache.get(["a", "a"])
    cache.save()
    EmbeddingCache(fake_encode, tmp_path / "v.npz").get(["a"])

    assert seen == ["a"]
