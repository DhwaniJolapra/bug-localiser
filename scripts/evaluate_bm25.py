import json
from pathlib import Path

from buglocaliser.data.snapshots import get_snapshot
from buglocaliser.evaluation.metrics import first_hit, summarise
from buglocaliser.parsing.functions import extract_functions
from buglocaliser.retrieval.bm25 import bm25_rank


def is_test(path: Path) -> bool:
    return bool({"test", "tests"} & set(path.parts)) or path.name.startswith("test_")


def load(folder: Path):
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


positions = []
rows = Path("data/processed/validation_labelled.jsonl").read_text().splitlines()
for number, row in enumerate(rows, 1):
    bug = json.loads(row)
    correct = {(f["file"], f["start"]) for f in bug["functions"] if not is_test(Path(f["file"]))}
    if not correct:
        continue
    folder = Path("data/repos") / bug["repo"].replace("/", "__")
    get_snapshot(f"https://github.com/{bug['repo']}.git", bug["base_commit"], folder)
    keys, texts = load(folder)
    ranked = [keys[i] for _, i, _ in bm25_rank(bug["report"], texts)]
    positions.append(first_hit(ranked, correct))
    print(number, "of", len(rows), "| position:", positions[-1], flush=True)

print("Bugs scored:", len(positions))
for name, value in summarise(positions).items():
    print(name, round(value, 3))