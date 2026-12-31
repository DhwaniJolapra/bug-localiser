"""The search itself: word search, then the trained model."""
from functools import lru_cache
from pathlib import Path
from threading import Lock

import lightgbm as lgb

from buglocaliser.data.corpus import load_corpus
from buglocaliser.data.snapshots import get_snapshot
from buglocaliser.search import rank

# One search at a time: searches rewind the same folders.
lock = Lock()


@lru_cache(maxsize=2)
def load_project(folder: Path, commit: str):
    get_snapshot("", commit, folder)  # already downloaded, so no URL is needed
    return load_corpus(folder)


def localise(folder: Path, commit: str, report: str, top: int) -> list[dict]:
    with lock:
        keys, texts = load_project(folder, commit)
    model = lgb.Booster(model_file="results/ranker.txt")
    _, ranked = rank(keys, texts, report, model, top)
    return [{"function": r["name"], "file": r["path"], "line": r["line"],
             "score": round(r["score"], 3)} for r in ranked]
