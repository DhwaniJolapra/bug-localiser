import hashlib
from pathlib import Path

import numpy as np


class EmbeddingCache:
    """Turn texts into vectors, remembering the ones already done."""

    def __init__(self, encode, path: Path):
        self.encode, self.path, self.vectors = encode, path, {}
        if path.exists():
            with np.load(path) as saved:
                self.vectors = dict(zip(saved["keys"].tolist(), saved["vectors"]))

    def get(self, texts: list[str]) -> np.ndarray:
        keys = [hashlib.sha256(t.encode("utf-8", "replace")).hexdigest() for t in texts]
        new = {k: t for k, t in zip(keys, texts) if k not in self.vectors}
        if new:
            self.vectors.update(zip(new, self.encode(list(new.values()))))
        return np.stack([self.vectors[k] for k in keys])

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(
            self.path,
            keys=np.array(list(self.vectors)),
            vectors=np.stack(list(self.vectors.values())),
        )
