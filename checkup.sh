set -e
cd "$(dirname "$0")"
source .venv/bin/activate
pip install -q -e ".[dev]"
(cd frontend && npm run build)
python -m pytest
git add pyproject.toml frontend src tests checkup.sh
git diff --cached --quiet || git commit -m "Add project checkup and stop irrelevant matches"
git push || echo "Push failed. Run 'git push' later."
(sleep 2; open http://127.0.0.1:8000/app/) &
uvicorn buglocaliser.web.server:app
