"""Final test on SWE-bench Lite: bugs never used to make any choice."""
import json
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
from datasets import load_dataset

from buglocaliser.data.corpus import is_test, load_corpus
from buglocaliser.data.history import ensure_clone
from buglocaliser.data.labels import changed_lines
from buglocaliser.data.patches import changed_files
from buglocaliser.data.snapshots import get_snapshot
from buglocaliser.evaluation.metrics import first_hit, summarise
from buglocaliser.parsing.functions import extract_functions
from buglocaliser.ranking.features import bm25, clues, memory

warnings.filterwarnings("ignore", category=SyntaxWarning)


def answers(bug, folder):
    """The functions the real fix changed (the answer key)."""
    correct = set()
    for path in changed_files(bug["patch"]):
        if not path.endswith(".py") or is_test(Path(path)):
            continue
        functions = extract_functions((folder / path).read_text(errors="replace"))
        for line in changed_lines(bug["patch"], path):
            inside = [f for f in functions if f["start"] <= line <= f["end"]]
            if inside:
                best = min(inside, key=lambda f: f["end"] - f["start"])
                correct.add((path, best["start"]))
    return correct


def run_one(bug, model):
    folder = Path("data/repos") / bug["repo"].replace("/", "__")
    url = f"https://github.com/{bug['repo']}.git"
    ensure_clone(url, folder)
    get_snapshot(url, bug["base_commit"], folder)
    correct = answers(bug, folder)
    if not correct:
        return {"scored": False}

    keys, texts = load_corpus(folder)
    report = bug["problem_statement"]
    ranked = bm25(report, texts)
    words = first_hit([keys[i] for _, i in ranked], correct)

    ours = words
    if ranked:
        top = ranked[:100]
        order = np.argsort(-model.predict(clues(report, top, keys, texts)), kind="stable")
        ours = first_hit([keys[top[row][1]] for row in order], correct) or words
    return {"scored": True, "words": words, "model": ours}


# Finished bugs are saved, so running again carries on where it stopped.
saved = Path("data/cache/final_test.jsonl")
saved.parent.mkdir(parents=True, exist_ok=True)
done = {}
if saved.exists():
    done = {row["id"]: row for row in map(json.loads, saved.read_text().splitlines())}

data = load_dataset("princeton-nlp/SWE-bench_Lite", split="test", cache_dir="data/hf")
bugs = sorted(data, key=lambda b: b["repo"])
model = lgb.Booster(model_file="results/ranker.txt")
last_repo, failed = None, 0

for number, bug in enumerate(bugs, 1):
    if bug["instance_id"] in done:
        continue
    if bug["repo"] != last_repo:
        memory.clear()
        last_repo = bug["repo"]
    print(number, "of", len(bugs), bug["instance_id"], flush=True)
    try:
        row = {"id": bug["instance_id"], **run_one(bug, model)}
    except Exception as error:
        print("  failed:", type(error).__name__, str(error)[:150])
        failed += 1
        continue
    done[row["id"]] = row
    with saved.open("a") as file:
        file.write(json.dumps(row) + "\n")

scored = [row for row in done.values() if row["scored"]]
table = {
    "word search": summarise([row["words"] for row in scored]),
    "your model": summarise([row["model"] for row in scored]),
}
print("\nScored:", len(scored), "| no function answer:", len(done) - len(scored), "| failed:", failed)
for name, scores in table.items():
    print(name.ljust(12), {k: round(v, 3) for k, v in scores.items()})


def hit(position):
    return int(position is not None and position <= 5)


gain = np.array([hit(row["model"]) - hit(row["words"]) for row in scored])
samples = np.random.default_rng(0).choice(gain, size=(2000, len(gain))).mean(axis=1)
print("Change in top5:", round(gain.mean(), 3))
print("95% range:", np.percentile(samples, [2.5, 97.5]).round(3))

Path("results/final_test.json").write_text(
    json.dumps({"bugs": len(scored), "failed": failed, **table}, indent=2)
)
