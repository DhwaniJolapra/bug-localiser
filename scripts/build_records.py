import json
from pathlib import Path

from datasets import load_dataset

from buglocaliser.data.patches import changed_files
from buglocaliser.data.splits import split_for_repo


def load(name, split):
    return load_dataset(name, split=split, cache_dir="data/hf")


test_repos = set()
for name in ["princeton-nlp/SWE-bench_Lite", "czlll/Loc-Bench_V1"]:
    test_repos |= {repo.lower() for repo in load(name, "test")["repo"]}

wanted = {"train": 160, "validation": 40}
records = {"train": [], "validation": []}
skipped = 0

for bug in load("princeton-nlp/SWE-bench", "train").shuffle(seed=42):
    split = split_for_repo(bug["repo"], test_repos)
    if split == "test" or len(records[split]) >= wanted[split]:
        continue
    files = changed_files(bug["patch"])
    if not files:
        skipped += 1
        continue
    records[split].append({
        "id": bug["instance_id"],
        "repo": bug["repo"],
        "base_commit": bug["base_commit"],
        "report": bug["problem_statement"],
        "files": files,
    })

out = Path("data/processed")
out.mkdir(parents=True, exist_ok=True)
for split, rows in records.items():
    text = "".join(json.dumps(row) + "\n" for row in rows)
    (out / f"{split}.jsonl").write_text(text)
    print(split, "bugs:", len(rows), "| projects:", len({r["repo"] for r in rows}))

shared = {r["repo"] for r in records["train"]} & {r["repo"] for r in records["validation"]}
print("Shared projects:", len(shared), "| skipped:", skipped)
