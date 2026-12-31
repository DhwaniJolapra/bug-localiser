set -e
cd "$(dirname "$0")/.."
source .venv/bin/activate
pip install -q -e ".[dev]"
python -m pytest
git add README.md ui scripts
git diff --cached --quiet || git commit -m "Add dashboard and results to README"
git push || echo "Push failed. Run 'git push' again later."
streamlit run ui/app.py
