"""The search itself: word search, then the trained model."""
from functools import lru_cache
from pathlib import Path
from threading import Lock

import lightgbm as lgb
import numpy as np

from buglocaliser.data.corpus import load_corpus
from buglocaliser.data.snapshots import get_snapshot
from buglocaliser.ranking.features import bm25, clues, memory

# One search at a time: searches rewind the same folders.
lock = Lock()


@lru_cache(maxsize=2)
def load_project(folder: Path, commit: str):
    get_snapshot("", commit, folder)  # already downloaded, so no URL is needed
    memory.clear()
    return load_corpus(folder)


def localise(folder: Path, commit: str, report: str, top: int) -> list[dict]:
    with lock:
        keys, texts = load_project(folder, commit)
        found = bm25(report, texts)[:100]
        if not found:
            return []
        model = lgb.Booster(model_file="results/ranker.txt")
        scores = model.predict(clues(report, found, keys, texts))

    results = []
    for row in np.argsort(-scores, kind="stable")[:top]:
        path, line = keys[found[row][1]]
        code = texts[found[row][1]].removeprefix(f"{path} ")
        name = code.split("(")[0].replace("async ", "").replace("def ", "").strip()
        results.append({"function": name, "file": path, "line": line,
                        "score": round(float(scores[row]), 3)})
    return results
