set -e
cd "$(dirname "$0")/.."
source .venv/bin/activate
sed -i '' 's/^dependencies = .*/dependencies = ["datasets", "streamlit", "sentence-transformers"]/' pyproject.toml
pip install -q -e ".[dev]"
python -m pytest
python scripts/experiment_retrieval.py
git add pyproject.toml src tests scripts results
git diff --cached --quiet || git commit -m "Add embedding search and hybrid retrieval"
git push
