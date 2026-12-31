from buglocaliser.ranking.features import NAMES, bm25, clues


def test_clues_describe_each_candidate():
    keys = [("forms.py", 1), ("mail.py", 1)]
    texts = ["forms.py def save_form(): date", "mail.py def send_mail(): pass"]
    report = "save_form crashes on an empty date"

    found = bm25(report, texts)
    rows = clues(report, found, keys, texts)

    assert found[0][1] == 0
    assert rows.shape == (len(found), len(NAMES))
    assert rows[0][NAMES.index("exact_name")] == 1
