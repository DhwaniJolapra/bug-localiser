set -e
cd "$(dirname "$0")"
source .venv/bin/activate
(cd frontend && npm install --no-audit --no-fund && npm run build)
python -m pytest
git add README.md docs frontend src landing.sh
git diff --cached --quiet || git commit -m "Add landing page and README with screenshots"
git push || echo "Push failed. Run 'git push' later."
(sleep 2; open http://127.0.0.1:8000/) &
uvicorn buglocaliser.web.server:app
