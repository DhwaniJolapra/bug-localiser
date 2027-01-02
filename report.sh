set -e
cd "$(dirname "$0")"
source .venv/bin/activate
(cd frontend && npm install --no-audit --no-fund && npm run build)
python -m pytest
git add frontend src tests report.sh
git diff --cached --quiet || git commit -m "Add report tab: checklist, charts, report and API docs"
git push || echo "Push failed. Run 'git push' later."
(sleep 2; open http://127.0.0.1:8000/app/) &
uvicorn buglocaliser.web.server:app
