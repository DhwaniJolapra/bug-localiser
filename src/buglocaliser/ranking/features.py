"""Word search plus the clues the ranking model learns from."""
import math
import re
from collections import Counter

import numpy as np

from buglocaliser.retrieval.bm25 import tokenise

# Remembers each function's words so repeated searches run faster.
memory = {}

def bm25(report, texts):
    for t in texts:
        if t not in memory:
            c = Counter(tokenise(t)); memory[t] = (c, sum(c.values()))
    docs = [memory[t] for t in texts]
    average = sum(n for _, n in docs) / max(len(docs), 1) or 1
    words = set(tokenise(report))
    seen = {w: sum(w in c for c, _ in docs) for w in words}
    found = []
    for i, (c, n) in enumerate(docs):
        score = sum(math.log(1 + (len(docs) - seen[w] + 0.5) / (seen[w] + 0.5))
                    * c[w] * 2.5 / (c[w] + 1.5 * (0.25 + 0.75 * n / average))
                    for w in words if w in c)
        if score:
            found.append((score, i))
    return sorted(found, reverse=True)


NAMES = ["score", "relative", "position", "name_match", "exact_name",
         "path_match", "file_in_trace", "length", "same_file"]

def clues(report, candidates, keys, texts):
    words = set(tokenise(report))
    traced = re.findall(r'File "([^"]+)"', report)
    per_file = Counter(keys[i][0] for _, i in candidates)
    top = candidates[0][0]
    rows = []
    for position, (score, i) in enumerate(candidates, 1):
        path = keys[i][0]
        match = re.search(r"def\s+(\w+)", texts[i])
        name = match.group(1) if match else ""
        parts = set(tokenise(name))
        path_parts = set(tokenise(path)) - {"py"}
        rows.append([
            score, score / top, position,
            len(parts & words) / max(len(parts), 1),
            int(bool(name) and re.search(rf"\b{name}\b", report) is not None),
            len(path_parts & words) / max(len(path_parts), 1),
            int(any(t.endswith(path) for t in traced)),
            math.log(len(texts[i])), per_file[path],
        ])
    return np.array(rows)
