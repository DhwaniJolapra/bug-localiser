set -e
cd "$(dirname "$0")"
source .venv/bin/activate
git rm -q -f --ignore-unmatch frontend/app/{findings,changes,docs,report,board}.tsx
(cd frontend && npm install --no-audit --no-fund && npm run build)
python -m pytest
git add frontend src tests merge.sh
git diff --cached --quiet || git commit -m "Merge five screens into one action centre; four top-level tabs"
git push || echo "Push failed. Run 'git push' later."
(sleep 2; open http://127.0.0.1:8000/app/) &
uvicorn buglocaliser.web.server:app
