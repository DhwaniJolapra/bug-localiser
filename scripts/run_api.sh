set -e
cd "$(dirname "$0")/.."
source .venv/bin/activate
sed -i '' 's/^dependencies = .*/dependencies = ["datasets", "streamlit", "sentence-transformers", "lightgbm", "scikit-learn", "fastapi", "uvicorn"]/' pyproject.toml
sed -i '' 's/^dev = .*/dev = ["pytest", "httpx"]/' pyproject.toml
pip install -q -e ".[dev]"
python -m pytest
git add pyproject.toml src tests scripts
git diff --cached --quiet || git commit -m "Add FastAPI backend"
git push || echo "Push failed. Run 'git push' again later."
uvicorn buglocaliser.api.app:app
