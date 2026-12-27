from datasets import load_dataset

data = load_dataset("princeton-nlp/SWE-bench", split="train", cache_dir="data/hf")
bug = data[0]

print("Total issues:", len(data))
print("Repository:", bug["repo"])
print("Commit before the fix:", bug["base_commit"])
print("\n--- BUG REPORT ---\n", bug["problem_statement"][:1500])
print("\n--- FIX PATCH ---\n", bug["patch"][:1500])
