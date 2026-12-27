from buglocaliser.data.splits import split_for_repo


def test_test_repo_is_kept_out():
    assert split_for_repo("Django/Django", {"django/django"}) == "test"


def test_same_repo_gets_same_split():
    assert split_for_repo("a/b", set()) == split_for_repo("A/B", set())
