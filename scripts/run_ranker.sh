set -e
cd "$(dirname "$0")/.."
source .venv/bin/activate
brew list libomp >/dev/null 2>&1 || brew install libomp
sed -i '' 's/^dependencies = .*/dependencies = ["datasets", "streamlit", "sentence-transformers", "lightgbm", "scikit-learn"]/' pyproject.toml
pip install -q -e ".[dev]"
python -m pytest
python scripts/train_ranker.py
git add pyproject.toml src tests scripts results
git diff --cached --quiet || git commit -m "Train LightGBM ranking model"
git push
