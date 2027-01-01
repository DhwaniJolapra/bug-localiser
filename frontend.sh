set -e
cd "$(dirname "$0")"
source .venv/bin/activate
command -v node >/dev/null || brew install node
grep -q "frontend/node_modules" .gitignore || printf 'frontend/node_modules/\nfrontend/.next/\nfrontend/out/\n' >> .gitignore
(cd frontend && npm install --no-audit --no-fund && npm run build)
python -m pytest
git add .gitignore frontend src tests frontend.sh
git diff --cached --quiet || git commit -m "Add Next.js shell, dashboard and saved investigations"
git push || echo "Push failed. Run 'git push' later."
(sleep 2; open http://127.0.0.1:8000/app/) &
uvicorn buglocaliser.web.server:app
