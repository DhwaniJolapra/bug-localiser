from pathlib import PurePosixPath

from buglocaliser.data.corpus import add_file, is_test
from buglocaliser.search import rank


class FlatModel:
    def predict(self, rows):
        return rows[:, 0]


def test_decorators_are_searchable():
    keys, texts = [], []
    add_file("app.py", '@app.get("/users")\nasync def listing():\n    pass\n', keys, texts)

    _, ranked = rank(keys, texts, "the users endpoint fails", FlatModel())

    assert ranked[0]["name"] == "listing"
    assert ranked[0]["line"] == 2


def test_source_package_named_test_is_kept():
    assert not is_test(PurePosixPath("django/test/client.py"))
    assert is_test(PurePosixPath("tests/client.py"))
    assert is_test(PurePosixPath("test/client.py"))
