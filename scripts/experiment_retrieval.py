import json
import warnings
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from buglocaliser.data.corpus import is_test, load_corpus
from buglocaliser.data.snapshots import get_snapshot
from buglocaliser.evaluation.metrics import first_hit, summarise
from buglocaliser.retrieval.bm25 import bm25_rank
from buglocaliser.retrieval.embeddings import EmbeddingCache
from buglocaliser.retrieval.query import fuse

warnings.filterwarnings("ignore", category=SyntaxWarning)
model = SentenceTransformer("microsoft/unixcoder-base")
model.max_seq_length = 512


def encode(texts):
    return model.encode(texts, batch_size=16, normalize_embeddings=True, show_progress_bar=True)


cache = EmbeddingCache(encode, Path("data/cache/unixcoder.npz"))
positions = {"words": [], "meaning": [], "both": []}

for row in Path("data/processed/validation_labelled.jsonl").read_text().splitlines():
    bug = json.loads(row)
    correct = {(f["file"], f["start"]) for f in bug["functions"] if not is_test(Path(f["file"]))}
    if not correct:
        continue
    print(bug["id"], flush=True)
    folder = Path("data/repos") / bug["repo"].replace("/", "__")
    get_snapshot(f"https://github.com/{bug['repo']}.git", bug["base_commit"], folder)
    keys, texts = load_corpus(folder)

    words = [keys[i] for _, i, _ in bm25_rank(bug["report"], texts)]
    similarity = cache.get(texts) @ cache.get([bug["report"]])[0]
    meaning = [keys[i] for i in np.argsort(-similarity)]
    cache.save()

    for name, ranked in [("words", words), ("meaning", meaning), ("both", fuse(words, meaning))]:
        positions[name].append(first_hit(ranked, correct))

table = {name: summarise(p) for name, p in positions.items()}
for name, scores in table.items():
    print(name.ljust(8), {k: round(v, 3) for k, v in scores.items()})
Path("results").mkdir(exist_ok=True)
Path("results/retrieval.json").write_text(json.dumps(table, indent=2))
