from buglocaliser.data.patches import changed_files


def test_finds_changed_file():
    patch = "diff --git a/pkg/app.py b/pkg/app.py\n-old\n+new"
    assert changed_files(patch) == ["pkg/app.py"]


def test_skips_new_file():
    patch = "diff --git a/new.py b/new.py\nnew file mode 100644\n+x = 1"
    assert changed_files(patch) == []
