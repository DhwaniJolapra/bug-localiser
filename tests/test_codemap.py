import io
import zipfile

import pytest

from buglocaliser.analysis.codemap import affected, build_map, read_zip

FILES = {
    "shop/__init__.py": "",
    "shop/money.py": "def total(items):\n    return sum(items)\n",
    "shop/cart.py": (
        "from .money import total\n\n\nclass Cart:\n    def price(self):\n"
        "        return total([1])\n\n    def checkout(self):\n        return self.price()\n"
    ),
}


def test_finds_calls_across_files():
    codemap = build_map(FILES)

    assert codemap["edges"][("shop.cart.Cart.price", "shop.money.total")]["sure"]
    assert affected(codemap, "shop.money.total") == {
        "shop.cart.Cart.price": 1,
        "shop.cart.Cart.checkout": 2,
    }


def test_bad_file_is_reported_not_fatal():
    assert build_map({**FILES, "broken.py": "def ("})["skipped"] == ["broken.py"]


def test_rejects_non_zip():
    with pytest.raises(ValueError):
        read_zip(b"hello")


def test_reads_only_python_files():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("a.py", "x = 1")
        archive.writestr(".venv/b.py", "x = 2")
        archive.writestr("notes.txt", "hi")

    assert list(read_zip(data.getvalue())) == ["a.py"]
