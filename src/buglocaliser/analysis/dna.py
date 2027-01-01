"""Project DNA: what a project contains. Files are read, never run."""
import io
import json
import re
import tomllib
import zipfile
from collections import Counter
from pathlib import PurePosixPath

LANGUAGES = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript",
             ".html": "HTML", ".css": "CSS", ".sql": "SQL", ".java": "Java", ".go": "Go"}
SKIP = {".git", ".venv", "venv", "node_modules", "site-packages", "__pycache__", "__MACOSX", ".next", "out"}
FRAMEWORKS = {"fastapi": "FastAPI", "flask": "Flask", "django": "Django", "streamlit": "Streamlit",
              "react": "React", "next": "Next.js", "sqlalchemy": "SQLAlchemy", "torch": "PyTorch"}
ROUTE = re.compile(r'^\s*@\w+\.(get|post|put|patch|delete)\(\s*["\'](/[^"\']*)', re.M)
TABLE = re.compile(r'__tablename__\s*=\s*["\'](\w+)|CREATE TABLE (?:IF NOT EXISTS )?(\w+)', re.I)
ENV = re.compile(r'(?:os\.getenv\(|os\.environ\.get\(|os\.environ\[)\s*["\'](\w+)')


def read_text_files(data: bytes):
    """Yield (path, text). Contents of .env files are never opened."""
    total = 0
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for info in archive.infolist():
            path = PurePosixPath(info.filename)
            if info.is_dir() or SKIP & set(path.parts) or path.name.startswith("._"):
                continue
            if path.name == ".env":
                yield path, None
                continue
            manifest = path.name in {"requirements.txt", "pyproject.toml", "package.json"}
            if path.suffix in LANGUAGES or manifest or path.name.lower().startswith("readme"):
                total += info.file_size
                if total > 20_000_000:
                    return
                yield path, archive.read(info).decode("utf-8", errors="replace")


def dependencies_in(name: str, text: str) -> list[str]:
    try:
        if name == "package.json":
            data = json.loads(text)
            return [*data.get("dependencies", {}), *data.get("devDependencies", {})]
        if name == "pyproject.toml":
            lines = tomllib.loads(text).get("project", {}).get("dependencies", [])
        else:
            lines = text.splitlines()
        found = (re.match(r"\s*([A-Za-z][\w.-]*)", line) for line in lines)
        return [m.group(1).lower() for m in found if m]
    except (ValueError, AttributeError, TypeError):
        return []


def project_dna(data: bytes) -> dict:
    languages, deps, envs, folders = Counter(), set(), set(), Counter()
    endpoints, tables, tests, readme, env_file = [], set(), 0, False, False
    for path, text in read_text_files(data):
        if text is None:
            env_file = True
            continue
        if path.name.lower().startswith("readme"):
            readme = True
        if path.name in {"requirements.txt", "pyproject.toml", "package.json"}:
            deps.update(dependencies_in(path.name, text))
        language = LANGUAGES.get(path.suffix)
        if not language:
            continue
        languages[language] += text.count("\n") + 1
        folders[str(path.parent)] += 1
        if "tests" in path.parts or path.name.startswith("test_") or ".test." in path.name:
            tests += 1
            continue
        if language == "Python":
            for m in ROUTE.finditer(text):
                line = text[: m.start(2)].count("\n") + 1
                endpoints.append({"method": m[1].upper(), "route": m[2], "path": str(path), "line": line})
            tables.update(a or b for a, b in TABLE.findall(text))
            envs.update(ENV.findall(text))
    return {
        "languages": dict(languages.most_common()), "dependencies": sorted(deps),
        "frameworks": sorted(v for k, v in FRAMEWORKS.items() if k in deps),
        "endpoints": endpoints, "tables": sorted(tables), "env": sorted(envs),
        "folders": dict(folders.most_common(8)), "test_files": tests, "readme": readme, "env_file": env_file,
    }


def suggestions(dna: dict) -> list[dict]:
    """Next steps that follow from what was actually found."""
    out = []

    def add(key, text, target):
        out.append({"id": key, "text": text, "target": target})

    if dna["env_file"]:
        add("env", "A .env file is inside this ZIP. Remove it and rotate any keys if you shared it.", "dna")
    if dna["endpoints"]:
        add("api", f"Review error handling for your {len(dna['endpoints'])} API endpoints.", "checkup")
    if not dna["test_files"]:
        add("tests", "No test files were found. Check which functions are risky to change.", "checkup")
    if not dna["readme"]:
        add("readme", "No README was found. The project overview can help you write one.", "dna")
    if not dna["dependencies"]:
        add("deps", "No dependency file was found. Include requirements.txt in the ZIP.", "dna")
    return out
