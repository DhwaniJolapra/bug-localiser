from pathlib import Path

from datasets import load_dataset

from buglocaliser.data.patches import changed_files
from buglocaliser.data.snapshots import get_snapshot

data = load_dataset("princeton-nlp/SWE-bench", split="train", cache_dir="data/hf")
bug = data[0]

folder = Path("data/repos") / bug["repo"].replace("/", "__")
folder.parent.mkdir(parents=True, exist_ok=True)
get_snapshot(f"https://github.com/{bug['repo']}.git", bug["base_commit"], folder)

print("Python files to search:", len(list(folder.rglob("*.py"))))
for path in changed_files(bug["patch"]):
    print("Answer:", path, "| exists:", (folder / path).exists())
