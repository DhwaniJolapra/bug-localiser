set -e
cd "$(dirname "$0")"
source .venv/bin/activate
grep -q "frontend/public/vs" .gitignore || echo "frontend/public/vs/" >> .gitignore
(cd frontend && npm install --no-audit --no-fund && npm run build)
python -m pytest
git add .gitignore frontend src tests studio.sh
git diff --cached --quiet || git commit -m "Add code studio with Monaco editor"
git push || echo "Push failed. Run 'git push' later."
(sleep 2; open http://127.0.0.1:8000/app/) &
uvicorn buglocaliser.web.server:app
