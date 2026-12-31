set -e
cd "$(dirname "$0")/.."
docker info >/dev/null 2>&1 || { echo "Docker is not running. Open the Docker app, wait, then run this again."; exit 1; }
git add Dockerfile compose.yaml .dockerignore scripts
git diff --cached --quiet || git commit -m "Add Docker setup"
git push || echo "Push failed. Run 'git push' again later."
docker compose up --build
