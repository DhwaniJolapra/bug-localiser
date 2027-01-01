set -e
cd "$(dirname "$0")"
source .venv/bin/activate
(cd frontend && npm run build)
python -m pytest
git add frontend src tests features.sh
git diff --cached --quiet || git commit -m "Add architecture map, change impact, performance checks and README drafts"
git push || echo "Push failed. Run 'git push' later."
(sleep 2; open http://127.0.0.1:8000/app/) &
uvicorn buglocaliser.web.server:app
