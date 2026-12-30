from pathlib import Path

from buglocaliser.parsing.functions import extract_functions


def is_test(path: Path) -> bool:
    return bool({"test", "tests"} & set(path.parts)) or path.name.startswith("test_")


def load_corpus(folder: Path):
    """Every non-test function: its key and its searchable text."""
    keys, texts = [], []
    for file in folder.rglob("*.py"):
        name = file.relative_to(folder)
        if is_test(name):
            continue
        try:
            source = file.read_text(errors="replace")
            found = extract_functions(source)
        except (OSError, SyntaxError, ValueError):
            continue
        lines = source.splitlines()
        for f in found:
            keys.append((str(name), f["start"]))
            texts.append(f"{name} " + "\n".join(lines[f["start"] - 1 : f["end"]]))
    return keys, texts