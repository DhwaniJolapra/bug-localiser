from buglocaliser.web.server import investigate

FILES = {"shop/cart.py": "def total(items):\n    return sum(items)\n\n\ndef checkout():\n    return total(None)\n"}
REPORT = 'Traceback:\n  File "/srv/shop/cart.py", line 6, in checkout\n  File "/srv/shop/cart.py", line 2, in total\nTypeError'


def test_traceback_leads_the_suspects():
    result = investigate(FILES, REPORT)

    assert [s["name"] for s in result["suspects"]] == ["total", "checkout"]
    assert result["suspects"][0]["line"] == 2
    assert result["traced"] == 2
    assert result["links"][0]["line"] == 6
