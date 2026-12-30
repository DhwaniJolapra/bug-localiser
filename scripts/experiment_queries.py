import json
from pathlib import Path

from buglocaliser.data.corpus import is_test, load_corpus
from buglocaliser.data.snapshots import get_snapshot
from buglocaliser.evaluation.metrics import first_hit, summarise
from buglocaliser.retrieval.bm25 import bm25_rank
from buglocaliser.retrieval.query import fuse, title, without_code

positions = {"full": [], "no_code": [], "title": [], "full+title": []}

for row in Path("data/processed/validation_labelled.jsonl").read_text().splitlines():
    bug = json.loads(row)
    correct = {(f["file"], f["start"]) for f in bug["functions"] if not is_test(Path(f["file"]))}
    if not correct:
        continue
    print(bug["id"], flush=True)
    folder = Path("data/repos") / bug["repo"].replace("/", "__")
    get_snapshot(f"https://github.com/{bug['repo']}.git", bug["base_commit"], folder)
    keys, texts = load_corpus(folder)

    def search(query):
        return [keys[i] for _, i, _ in bm25_rank(query, texts)]

    ranked = {
        "full": search(bug["report"]),
        "no_code": search(without_code(bug["report"])),
        "title": search(title(bug["report"])),
    }
    ranked["full+title"] = fuse(ranked["full"], ranked["title"])
    for name, result in ranked.items():
        positions[name].append(first_hit(result, correct))

table = {name: summarise(p) for name, p in positions.items()}
for name, scores in table.items():
    print(name.ljust(12), {k: round(v, 3) for k, v in scores.items()})
Path("results").mkdir(exist_ok=True)
Path("results/validation.json").write_text(json.dumps(table, indent=2))