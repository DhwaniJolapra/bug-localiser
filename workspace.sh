set -e
cd "$(dirname "$0")"
source .venv/bin/activate
python -m pytest
if [ -n "$(git status --porcelain src tests workspace.sh)" ]; then
  git add src tests workspace.sh
  git commit -m "Add investigation workspace"
  git push || echo "Push failed. Run 'git push' later."
fi
(sleep 2; open http://127.0.0.1:8000) &
uvicorn buglocaliser.web.server:app
