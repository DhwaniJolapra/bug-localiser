from buglocaliser.retrieval.bm25 import bm25_rank


def test_matching_function_comes_first():
    docs = ["def save_form(): pass", "def parseDate(value): pass", "def send_mail(): pass"]

    assert bm25_rank("date parsing fails", docs)[0][1] == 1