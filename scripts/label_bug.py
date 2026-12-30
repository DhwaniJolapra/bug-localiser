from pathlib import Path

from datasets import load_dataset

from buglocaliser.data.labels import changed_lines, faulty_functions
from buglocaliser.data.patches import changed_files
from buglocaliser.parsing.functions import extract_functions

data = load_dataset("princeton-nlp/SWE-bench", split="train", cache_dir="data/hf")
bug = data[0]
repo = Path("data/repos/DataDog__integrations-core")

for path in changed_files(bug["patch"]):
    if path.endswith(".py"):
        functions = extract_functions((repo / path).read_text())
        lines = changed_lines(bug["patch"], path)
        print(path, "->", faulty_functions(functions, lines))