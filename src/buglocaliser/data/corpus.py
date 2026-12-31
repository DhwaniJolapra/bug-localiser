from pathlib import Path, PurePath

from buglocaliser.parsing.functions import extract_functions, split_lines


def is_test(path: PurePath) -> bool:
    """Is this test code? A folder like django/test is real source, so it stays."""
    folders, name = path.parts[:-1], path.name
    return (
        "tests" in folders
        or folders[:1] == ("test",)
        or name.startswith("test_")
        or name.endswith("_test.py")
        or name == "conftest.py"
    )


def add_file(path: str, source: str, keys: list, texts: list) -> None:
    """Add one file's functions to the searchable collection."""
    found = extract_functions(source)
    lines = split_lines(source)
    for f in found:
        keys.append((path, f["start"]))
        texts.append(f"{path} " + "\n".join(lines[f["top"] - 1 : f["end"]]))


def load_corpus(folder: Path):
    """Every non-test function: its key and its searchable text."""
    keys, texts = [], []
    for file in folder.rglob("*.py"):
        name = file.relative_to(folder)
        if is_test(name):
            continue
        try:
            add_file(str(name), file.read_text(errors="replace"), keys, texts)
        except (OSError, SyntaxError, ValueError, RecursionError):
            continue
    return keys, texts
