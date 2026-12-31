"""The one search used by the API, the local dashboard and the online app."""
import re
from threading import Lock

import numpy as np

from buglocaliser.ranking.features import bm25, clues, memory

lock = Lock()  # word search shares one memory


def rank(keys, texts, report: str, model, top: int = 10):
    """Return (word search results, model results), best first."""
    with lock:
        memory.clear()
        found = bm25(report, texts)[:100]
        memory.clear()
    if not found:
        return [], []
    scores = model.predict(clues(report, found, keys, texts))
    order = np.argsort(-scores, kind="stable")

    def describe(i, score):
        path, line = keys[i]
        code = texts[i].removeprefix(f"{path} ")
        name = re.search(r"^\s*(?:async\s+)?def\s+(\w+)", code, re.MULTILINE)
        return {"name": name.group(1) if name else "?", "path": path, "line": line,
                "code": code, "score": float(score)}

    words = [describe(i, score) for score, i in found[:top]]
    ranked = [describe(found[row][1], scores[row]) for row in order[:top]]
    return words, ranked
