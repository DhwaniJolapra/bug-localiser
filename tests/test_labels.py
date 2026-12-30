from buglocaliser.data.labels import changed_lines, faulty_functions
from buglocaliser.parsing.functions import extract_functions

SOURCE = "def a():\n    x = 1\n    return x\n\n\ndef b():\n    return 2\n"


def label(hunk):
    patch = "diff --git a/m.py b/m.py\n" + hunk
    return faulty_functions(extract_functions(SOURCE), changed_lines(patch, "m.py"))


def test_edited_line():
    assert label("@@ -1,3 +1,3 @@\n def a():\n-    x = 1\n+    x = 5\n     return x\n") == ["a"]


def test_added_line():
    assert label("@@ -6,2 +6,3 @@\n def b():\n+    y = 0\n     return 2\n") == ["b"]


def test_finds_both_functions():
    assert [f["name"] for f in extract_functions(SOURCE)] == ["a", "b"]
    