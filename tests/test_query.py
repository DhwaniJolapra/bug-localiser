from buglocaliser.retrieval.query import fuse, without_code


def test_removes_code_blocks():
    assert "secret" not in without_code("Crash\n```\nsecret\n```\nhelp")


def test_fuse_prefers_items_in_both():
    assert fuse(["a", "b"], ["b", "c"])[0] == "b"