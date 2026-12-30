import json
import runpy
from pathlib import Path

# Run the evaluation again and keep its results
ev = runpy.run_path("scripts/evaluate_bm25.py")

scored = []
for row in Path("data/processed/validation_labelled.jsonl").read_text().splitlines():
    bug = json.loads(row)
    if any(not ev["is_test"](Path(f["file"])) for f in bug["functions"]):
        scored.append(bug)

groups = {"found in top 5": [], "missed top 5": []}
for bug, position in zip(scored, ev["positions"]):
    name = "found in top 5" if position and position <= 5 else "missed top 5"
    groups[name].append((bug, position))

for name, items in groups.items():
    print(f"\n=== {name}: {len(items)} bugs ===")
    if not items:
        continue
    traces = sum("Traceback" in b["report"] for b, _ in items)
    named = sum(any(Path(f).name in b["report"] for f in b["files"]) for b, _ in items)
    length = sum(len(b["report"]) for b, _ in items) // len(items)
    print("with error trace:", traces, "| names the file:", named, "| average length:", length)

print("\n=== Five misses to read ===")
for bug, position in groups["missed top 5"][:5]:
    print("\n", bug["id"], "| position:", position)
    print("Title:", bug["report"].strip().splitlines()[0][:100])
    print("Should have found:", [f["name"] for f in bug["functions"]])
    