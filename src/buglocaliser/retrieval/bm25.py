import math
import re
from collections import Counter


def tokenise(text: str) -> list[str]:
    """Split text and code into words: getUserName -> get, user, name."""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    return [w.lower() for w in re.findall(r"[A-Za-z]+", text) if len(w) > 1]


def bm25_rank(query: str, documents: list[str], k1=1.5, b=0.75) -> list[tuple]:
    """Return (score, document number, top matched words), best first."""
    docs = [Counter(tokenise(d)) for d in documents]
    lengths = [sum(d.values()) for d in docs]
    average = sum(lengths) / max(len(docs), 1) or 1
    seen_in = Counter(word for d in docs for word in d)
    words = set(tokenise(query))
    results = []
    for number, (doc, length) in enumerate(zip(docs, lengths)):
        parts = []
        for word in words:
            count = doc[word]
            if count:
                rarity = math.log(1 + (len(docs) - seen_in[word] + 0.5) / (seen_in[word] + 0.5))
                part = rarity * count * (k1 + 1) / (count + k1 * (1 - b + b * length / average))
                parts.append((part, word))
        if parts:
            top = [word for _, word in sorted(parts, reverse=True)[:5]]
            results.append((sum(p for p, _ in parts), number, top))
    return sorted(results, reverse=True)