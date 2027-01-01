set -e
cd "$(dirname "$0")"
source .venv/bin/activate
(cd frontend && npm run build)
python -m pytest
rm -f intelligence.sh
git add -A frontend src tests findings.sh
git diff --cached --quiet || git commit -m "Add unified findings: secrets, security, libraries, quality"
git push || echo "Push failed. Run 'git push' later."
(sleep 2; open http://127.0.0.1:8000/app/) &
uvicorn buglocaliser.web.server:app
