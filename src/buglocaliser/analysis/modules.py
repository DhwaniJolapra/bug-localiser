"""Architecture map, performance observations and a README draft."""
import ast
import warnings

from buglocaliser.analysis.codemap import build_map

SLOW = {"execute", "query", "commit", "get", "post", "urlopen"}
OWNERS = ("db", "cur", "conn", "session", "requests", "httpx", "urllib")


def project_map(files: dict[str, str]) -> dict:
    codemap = build_map(files)
    functions = {n: {"name": f["short"], "path": f["path"], "line": f["line"]}
                 for n, f in codemap["functions"].items()}
    links = [[a, b] for a, b in codemap["edges"]]
    return {"files": sorted(files), "functions": functions, "links": links}


def slow_patterns(source: str) -> list[int]:
    """Lines where a database or network call sits inside a loop."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        tree = ast.parse(source)
    lines = set()
    for loop in ast.walk(tree):
        if isinstance(loop, (ast.For, ast.AsyncFor, ast.While)):
            for statement in loop.body:
                for node in ast.walk(statement):
                    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                            and node.func.attr in SLOW
                            and ast.unparse(node.func.value).split(".")[-1].startswith(OWNERS)):
                        lines.add(node.lineno)
    return sorted(lines)


def readme(name: str, dna: dict) -> str:
    def bullets(items, empty="TODO"):
        return "\n".join(f"- {i}" for i in items) or empty

    return "\n\n".join([
        f"# {name}", "TODO: say in one sentence what this project does and who it is for.",
        "## Built with", bullets([*dna["languages"], *dna["frameworks"]]),
        "## Setup", "```bash\npip install -r requirements.txt\n```\nTODO: check this and add the start command.",
        "## API endpoints", bullets([f"`{e['method']} {e['route']}` ({e['path']})" for e in dna["endpoints"]], "None detected."),
        "## Environment settings", bullets([f"`{v}`" for v in dna["env"]], "None detected."),
        "## Database tables", bullets(dna["tables"], "None detected."),
    ]) + "\n"
