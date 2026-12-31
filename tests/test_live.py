import io
import zipfile

import pytest

from buglocaliser.live import parse_repo, read_project


def test_accepts_links_and_short_names():
    assert parse_repo("https://github.com/psf/requests/tree/main") == "psf/requests"
    assert parse_repo("psf/requests.git") == "psf/requests"


def test_rejects_other_addresses():
    with pytest.raises(ValueError):
        parse_repo("https://example.com/a/b")


def test_reads_functions_and_skips_tests():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("p-1/app.py", "def save():\n    pass\n")
        archive.writestr("p-1/tests/test_app.py", "def test_save():\n    pass\n")

    keys, _ = read_project(data.getvalue())

    assert keys == [("app.py", 1)]
