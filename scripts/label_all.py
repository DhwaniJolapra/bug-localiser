import json
import subprocess
from pathlib import Path

from datasets import load_dataset

from buglocaliser.data.history import ensure_clone, read_file_at
from buglocaliser.data.labels import changed_lines
from buglocaliser.parsing.functions import extract_functions

data = load_dataset("princeton-nlp/SWE-bench", split="train", cache_dir="data/hf")
patches = dict(zip(data["instance_id"], data["patch"]))


def label(bug):
    repo = Path("data/repos") / bug["repo"].replace("/", "__")
    ensure_clone(f"https://github.com/{bug['repo']}.git", repo)
    found = []
    for path in bug["files"]:
        if not path.endswith(".py"):
            continue
        functions = extract_functions(read_file_at(repo, bug["base_commit"], path))
        for line in changed_lines(patches[bug["id"]], path):
            inside = [f for f in functions if f["start"] <= line <= f["end"]]
            if inside:
                best = min(inside, key=lambda f: f["end"] - f["start"])
                item = {"file": path, "name": best["name"], "start": best["start"]}
                if item not in found:
                    found.append(item)
    return found


for split in ["train", "validation"]:
    rows = Path(f"data/processed/{split}.jsonl").read_text().splitlines()
    kept, skipped = [], 0
    for number, row in enumerate(rows, 1):
        bug = json.loads(row)
        print(split, number, "of", len(rows), bug["id"], flush=True)
        try:
            bug["functions"] = label(bug)
        except (subprocess.CalledProcessError, SyntaxError, ValueError) as error:
            print("  skipped:", type(error).__name__)
            bug["functions"] = []
        if bug["functions"]:
            kept.append(json.dumps(bug) + "\n")
        else:
            skipped += 1
    Path(f"data/processed/{split}_labelled.jsonl").write_text("".join(kept))
    print(split, "labelled:", len(kept), "| no function label:", skipped)