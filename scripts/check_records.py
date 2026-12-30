import json
import random
from pathlib import Path

lines = Path("data/processed/train.jsonl").read_text().splitlines()
rows = [json.loads(line) for line in lines]

for bug in random.Random(1).sample(rows, 5):
    print("\n=====", bug["id"], "=====")
    print(bug["report"][:400])
    print("CORRECT FILES:", bug["files"])
