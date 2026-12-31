"""Train the ranking model and compare it with plain word search."""
import json
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np

from buglocaliser.ranking.features import NAMES, bm25, clues, memory

warnings.filterwarnings("ignore", category=SyntaxWarning)


def read(name):
    lines = Path("data/processed", name).read_text().splitlines()
    return [json.loads(line) for line in lines]


# Labelled bugs: the training set teaches, the validation set tests.
train = read("train_labelled.jsonl")
valid = read("validation_labelled.jsonl")


# STEP 1: for each bug, search the old code and write down the clues.
from buglocaliser.data.corpus import is_test, load_corpus
from buglocaliser.data.snapshots import get_snapshot
from buglocaliser.evaluation.metrics import first_hit, summarise

Path("data/repos").mkdir(parents=True, exist_ok=True)
done = {}
last_repo = None

for n, bug in enumerate(sorted(train + valid, key=lambda b: b["repo"]), 1):
    if bug["id"] in done:
        continue
    correct = {(f["file"], f["start"]) for f in bug["functions"] if not is_test(Path(f["file"]))}
    if not correct:
        continue
    if bug["repo"] != last_repo:
        memory.clear(); last_repo = bug["repo"]
    print(n, "of", len(train) + len(valid), bug["id"], flush=True)
    try:
        folder = Path("data/repos") / bug["repo"].replace("/", "__")
        get_snapshot(f"https://github.com/{bug['repo']}.git", bug["base_commit"], folder)
        keys, texts = load_corpus(folder)
        ranked = bm25(bug["report"], texts)
        top = ranked[:100]
        if not top:
            continue
        done[bug["id"]] = {
            "X": clues(bug["report"], top, keys, texts),
            "y": np.array([int(keys[i] in correct) for _, i in top]),
            "baseline": first_hit([keys[i] for _, i in ranked], correct),
        }
    except Exception as error:
        print("  skipped:", error)
print("Prepared:", len(done))

# STEP 2: the model learns, from training bugs only, to put correct functions first.
learn = [done[b["id"]] for b in train if b["id"] in done and done[b["id"]]["y"].any()]
model = lgb.LGBMRanker(objective="lambdarank", n_estimators=100, num_leaves=15,
                       learning_rate=0.05, min_child_samples=50,
                       random_state=42, verbose=-1)
model.fit(np.vstack([d["X"] for d in learn]),
          np.concatenate([d["y"] for d in learn]),
          group=[len(d["y"]) for d in learn])
print("Trained on", len(learn), "bugs")

# STEP 3: the test, on projects the model never trained on.
scored = [done[b["id"]] for b in valid if b["id"] in done]
before, after = [], []
for d in scored:
    order = np.argsort(-model.predict(d["X"]), kind="stable")
    hit = first_hit(d["y"][order].tolist(), {1})
    after.append(hit if hit else d["baseline"])
    before.append(d["baseline"])

table = {"word search": summarise(before), "your model": summarise(after)}
for name, s in table.items():
    print(name.ljust(12), {k: round(v, 3) for k, v in s.items()})
print("reachable", round(np.mean([d["y"].any() for d in scored]), 3), "| bugs:", len(scored))

# STEP 4: could the difference be luck? If the range includes 0, it could.
gain = np.array([int(bool(a) and a <= 5) - int(bool(b) and b <= 5) for a, b in zip(after, before)])
samples = np.random.default_rng(0).choice(gain, size=(2000, len(gain))).mean(axis=1)
print("Change in top5:", round(gain.mean(), 3))
print("95% range:", np.percentile(samples, [2.5, 97.5]).round(3))

# STEP 5: which clues did the model rely on?
importance = model.booster_.feature_importance(importance_type="gain")
for value, name in sorted(zip(importance, NAMES), reverse=True):
    print(name.ljust(14), "#" * int(30 * value / max(importance.max(), 1)))

Path("results").mkdir(exist_ok=True)
model.booster_.save_model("results/ranker.txt")
Path("results/ranker.json").write_text(json.dumps(table, indent=2))
