"""Save a few real test results so the online demo can show them."""
import json
import random
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
from datasets import load_dataset

from buglocaliser.data.corpus import is_test, load_corpus
from buglocaliser.data.labels import changed_lines
from buglocaliser.data.patches import changed_files
from buglocaliser.data.snapshots import get_snapshot
from buglocaliser.parsing.functions import extract_functions
from buglocaliser.ranking.features import bm25, clues, memory

warnings.filterwarnings("ignore", category=SyntaxWarning)


def top5(position):
    return position is not None and position <= 5


# Sort the finished test bugs into four honest groups.
groups = {
    "Model found it, word search missed": lambda w, m: top5(m) and not top5(w),
    "Word search found it, model missed": lambda w, m: top5(w) and not top5(m),
    "Both found it": lambda w, m: top5(w) and top5(m),
    "Both missed": lambda w, m: not top5(w) and not top5(m),
}
rows = map(json.loads, Path("data/cache/final_test.jsonl").read_text().splitlines())
rows = [r for r in rows if r["scored"]]
random.Random(1).shuffle(rows)
chosen = {}
for group, fits in groups.items():
    for row in [r for r in rows if fits(r["words"], r["model"])][:2]:
        chosen[row["id"]] = group

data = load_dataset("princeton-nlp/SWE-bench_Lite", split="test", cache_dir="data/hf")
model = lgb.Booster(model_file="results/ranker.txt")
examples = []

for bug in data:
    if bug["instance_id"] not in chosen:
        continue
    print("Saving", bug["instance_id"], flush=True)
    folder = Path("data/repos") / bug["repo"].replace("/", "__")
    get_snapshot(f"https://github.com/{bug['repo']}.git", bug["base_commit"], folder)

    correct = set()
    for path in changed_files(bug["patch"]):
        if path.endswith(".py") and not is_test(Path(path)):
            functions = extract_functions((folder / path).read_text(errors="replace"))
            for line in changed_lines(bug["patch"], path):
                inside = [f for f in functions if f["start"] <= line <= f["end"]]
                if inside:
                    best = min(inside, key=lambda f: f["end"] - f["start"])
                    correct.add((path, best["start"]))

    memory.clear()
    keys, texts = load_corpus(folder)
    top = bm25(bug["problem_statement"], texts)[:100]
    order = np.argsort(-model.predict(clues(bug["problem_statement"], top, keys, texts)), kind="stable")

    def describe(i):
        path, line = keys[i]
        code = texts[i].removeprefix(f"{path} ")
        name = code.split("(")[0].replace("async ", "").replace("def ", "").strip()
        link = f"https://github.com/{bug['repo']}/blob/{bug['base_commit']}/{path}#L{line}"
        return {"name": name, "path": path, "line": line, "link": link,
                "correct": keys[i] in correct}

    examples.append({
        "id": bug["instance_id"],
        "group": chosen[bug["instance_id"]],
        "report": bug["problem_statement"][:2000],
        "words": [describe(i) for _, i in top[:10]],
        "model": [describe(top[row][1]) for row in order[:10]],
    })

Path("demo").mkdir(exist_ok=True)
Path("demo/examples.json").write_text(json.dumps(examples, indent=2))
print("Saved", len(examples), "examples")
